from __future__ import annotations

import re
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - py3.10 fallback
    import tomli as tomllib


EXCLUDED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache"}


def discover_required_versions(root: Path, max_depth: int = 4) -> list[str]:
    root = root.resolve()
    found: set[str] = set()

    for file_path in _iter_supported_files(root, max_depth=max_depth):
        if file_path.name == ".python-version":
            found.update(_parse_python_version_file(file_path))
        elif file_path.name == ".tool-versions":
            found.update(_parse_tool_versions_file(file_path))
        elif file_path.name == "runtime.txt":
            found.update(_parse_runtime_file(file_path))
        elif file_path.name == "Pipfile":
            found.update(_parse_pipfile(file_path))
        elif file_path.name == "pyproject.toml":
            found.update(_parse_pyproject(file_path))

    return sorted(found, key=_version_sort_key)


def _iter_supported_files(root: Path, max_depth: int) -> list[Path]:
    supported_names = {".python-version", ".tool-versions", "runtime.txt", "Pipfile", "pyproject.toml"}
    results: list[Path] = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name not in supported_names:
            continue
        if _path_depth(root, path) > max_depth:
            continue
        if any(part in EXCLUDED_DIRS for part in path.parts):
            continue
        results.append(path)
    return results


def _path_depth(root: Path, path: Path) -> int:
    return len(path.relative_to(root).parts)


def _parse_python_version_file(path: Path) -> set[str]:
    versions = set()
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        value = _normalize_version(line.split()[0])
        if value:
            versions.add(value)
    return versions


def _parse_tool_versions_file(path: Path) -> set[str]:
    versions = set()
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("python "):
            continue
        for token in line.split()[1:]:
            value = _normalize_version(token)
            if value:
                versions.add(value)
    return versions


def _parse_runtime_file(path: Path) -> set[str]:
    versions = set()
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip().replace("python-", "")
        value = _normalize_version(line)
        if value:
            versions.add(value)
    return versions


def _parse_pipfile(path: Path) -> set[str]:
    versions = set()
    text = path.read_text(encoding="utf-8", errors="ignore")
    for pattern in [r'python_full_version\s*=\s*"([^"]+)"', r'python_version\s*=\s*"([^"]+)"']:
        for match in re.findall(pattern, text):
            value = _normalize_version(match)
            if value:
                versions.add(value)
    return versions


def _parse_pyproject(path: Path) -> set[str]:
    versions = set()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8", errors="ignore"))
    except (ValueError, OSError):
        return versions

    requires_python = _safe_get(data, ["project", "requires-python"])
    if isinstance(requires_python, str):
        value = _extract_exact_version(requires_python)
        if value:
            versions.add(value)

    poetry_python = _safe_get(data, ["tool", "poetry", "dependencies", "python"])
    if isinstance(poetry_python, str):
        value = _extract_exact_version(poetry_python)
        if value:
            versions.add(value)

    return versions


def _safe_get(data: dict, path: list[str]) -> object:
    value: object = data
    for key in path:
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


def _extract_exact_version(value: str) -> str | None:
    # Range constraints such as ">=3.10" are intentionally ignored to avoid
    # false install prompts when a newer version already satisfies the range.
    if any(op in value for op in [">=", "<=", ">", "<", "^", "~"]):
        exact_match = re.search(r"==\s*(\d+\.\d+(\.\d+)?)", value)
        return _normalize_version(exact_match.group(1)) if exact_match else None

    match = re.search(r"(\d+\.\d+(\.\d+)?)", value)
    if not match:
        return None
    return _normalize_version(match.group(1))


def _normalize_version(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    match = re.search(r"(\d+\.\d+(\.\d+)?)", value)
    if not match:
        return None
    return match.group(1)


def _version_sort_key(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError:
        return (0,)
