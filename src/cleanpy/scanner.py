from __future__ import annotations

import os
import re
import subprocess
from glob import glob
from pathlib import Path

from cleanpy.models import HostArchitecture, PythonInstallation

PYTHON_NAME_PATTERN = re.compile(r"^python(\d+(\.\d+)*)?$")


def scan_python_installations(host: HostArchitecture) -> list[PythonInstallation]:
    candidates = _discover_candidate_paths()
    seen: set[str] = set()
    installations: list[PythonInstallation] = []

    for path, in_path, path_index in sorted(candidates, key=lambda item: (not item[1], item[2] if item[2] is not None else 9999, item[0])):
        normalized = str(Path(path).expanduser())
        if normalized in seen:
            continue
        seen.add(normalized)

        is_symlink = os.path.islink(normalized)
        is_broken_symlink = is_symlink and not os.path.exists(normalized)
        real_path = os.path.realpath(normalized) if not is_broken_symlink else ""

        version = _read_version(normalized) if not is_broken_symlink else None
        architecture = _read_architecture(real_path or normalized) if not is_broken_symlink else "unknown"
        source = _detect_source(normalized, real_path)
        needs_rosetta = host.machine == "arm64" and architecture == "x86_64"

        installations.append(
            PythonInstallation(
                path=normalized,
                real_path=real_path,
                version=version,
                architecture=architecture,
                source=source,
                in_path=in_path,
                path_index=path_index,
                is_symlink=is_symlink,
                is_broken_symlink=is_broken_symlink,
                needs_rosetta=needs_rosetta,
            )
        )

    return installations


def _discover_candidate_paths() -> set[tuple[str, bool, int | None]]:
    candidates: set[tuple[str, bool, int | None]] = set()
    path_entries = os.environ.get("PATH", "").split(os.pathsep)

    for index, entry in enumerate(path_entries):
        if not entry or not os.path.isdir(entry):
            continue
        try:
            names = os.listdir(entry)
        except OSError:
            continue

        for name in names:
            if not _is_python_binary_name(name):
                continue
            full = os.path.join(entry, name)
            if os.path.isfile(full) or os.path.islink(full):
                candidates.add((full, True, index))

    known_patterns = [
        "/opt/homebrew/bin/python*",
        "/usr/local/bin/python*",
        "/Library/Frameworks/Python.framework/Versions/*/bin/python*",
        str(Path("~/.pyenv/versions/*/bin/python*").expanduser()),
        str(Path("~/.asdf/installs/python/*/bin/python*").expanduser()),
        str(Path("~/miniconda*/bin/python*").expanduser()),
        str(Path("~/anaconda*/bin/python*").expanduser()),
        str(Path("~/opt/miniconda*/bin/python*").expanduser()),
    ]

    for pattern in known_patterns:
        for item in glob(pattern):
            if not _is_python_binary_name(Path(item).name):
                continue
            if os.path.isfile(item) or os.path.islink(item):
                candidates.add((item, False, None))

    return candidates


def _is_python_binary_name(name: str) -> bool:
    return bool(PYTHON_NAME_PATTERN.match(name))


def _read_version(path: str) -> str | None:
    try:
        result = subprocess.run(
            [path, "-c", "import sys;print('.'.join(map(str,sys.version_info[:3])))"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None

    version = result.stdout.strip()
    if result.returncode != 0 or not version:
        return None
    return version


def _read_architecture(path: str) -> str:
    try:
        result = subprocess.run(
            ["file", "-b", path],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"

    output = result.stdout.lower()
    has_arm = "arm64" in output
    has_x86 = "x86_64" in output

    if has_arm and has_x86:
        return "universal2"
    if has_arm:
        return "arm64"
    if has_x86:
        return "x86_64"
    return "unknown"


def _detect_source(path: str, real_path: str) -> str:
    check_values = f"{path} {real_path}".lower()

    if path.startswith("/usr/bin/"):
        return "system"
    if "cellar/python" in check_values or "homebrew" in check_values or path.startswith("/opt/homebrew/") or path.startswith("/usr/local/bin/python"):
        return "homebrew"
    if "/library/frameworks/python.framework" in check_values:
        return "python.org"
    if ".pyenv/" in check_values:
        return "pyenv"
    if ".asdf/" in check_values:
        return "asdf"
    if "conda" in check_values:
        return "conda"
    return "unknown"
