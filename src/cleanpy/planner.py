from __future__ import annotations

from collections import defaultdict

from cleanpy.models import (
    CleanupPlan,
    HostArchitecture,
    InstallRecommendation,
    PythonInstallation,
    RemovalCandidate,
)


def build_cleanup_plan(
    host: HostArchitecture, installations: list[PythonInstallation], required_versions: list[str]
) -> CleanupPlan:
    removals = _plan_removals(host, installations)
    installs = _plan_installs(host, installations, removals, required_versions)
    return CleanupPlan(
        host=host,
        required_versions=required_versions,
        installations=sorted(installations, key=_install_sort_key),
        removals=sorted(removals, key=lambda item: item.path),
        installs=sorted(installs, key=lambda item: item.version),
    )


def _plan_removals(host: HostArchitecture, installations: list[PythonInstallation]) -> list[RemovalCandidate]:
    removals: list[RemovalCandidate] = []
    seen_paths: set[str] = set()

    for item in installations:
        if item.path.startswith("/usr/bin/"):
            continue

        if item.is_broken_symlink:
            _push_removal(
                removals,
                seen_paths,
                RemovalCandidate(
                    path=item.path,
                    reason="Broken symlink.",
                    action="unlink",
                    source=item.source,
                    architecture=item.architecture,
                    version=item.version,
                    auto_apply=True,
                    manual_command=f"rm {item.path}",
                ),
            )
            continue

        if host.machine == "arm64" and item.source == "homebrew" and item.architecture == "x86_64":
            _push_removal(
                removals,
                seen_paths,
                RemovalCandidate(
                    path=item.path,
                    reason="Intel Homebrew Python on Apple Silicon.",
                    action="unlink_or_uninstall",
                    source=item.source,
                    architecture=item.architecture,
                    version=item.version,
                    auto_apply=item.is_symlink,
                    manual_command=f"brew uninstall {guess_brew_formula(item.version)}",
                ),
            )

    by_version: dict[str, list[PythonInstallation]] = defaultdict(list)
    for item in installations:
        if not item.version or item.path.startswith("/usr/bin/"):
            continue
        if item.is_broken_symlink:
            continue
        by_version[item.version_key()].append(item)

    for version_key, items in by_version.items():
        if len(items) < 2:
            continue

        unique_targets = {entry.real_path or entry.path for entry in items}
        if len(unique_targets) < 2:
            continue

        keep = _pick_primary(installations=items, host=host)
        for candidate in items:
            if candidate.path == keep.path:
                continue
            _push_removal(
                removals,
                seen_paths,
                RemovalCandidate(
                    path=candidate.path,
                    reason=f"Duplicate Python {version_key}; keep {keep.path}.",
                    action="unlink_or_remove",
                    source=candidate.source,
                    architecture=candidate.architecture,
                    version=candidate.version,
                    auto_apply=candidate.is_symlink and not candidate.path.startswith("/Library/Frameworks/"),
                    manual_command=None,
                ),
            )

    return removals


def _plan_installs(
    host: HostArchitecture,
    installations: list[PythonInstallation],
    removals: list[RemovalCandidate],
    required_versions: list[str],
) -> list[InstallRecommendation]:
    removal_paths = {item.path for item in removals}
    remaining = [item for item in installations if item.path not in removal_paths]

    existing_versions = {item.version_key() for item in remaining if item.version}
    preferred_manager = _pick_manager(installations)

    recommendations: list[InstallRecommendation] = []
    for version in required_versions:
        normalized = _to_major_minor(version)
        if normalized in existing_versions:
            continue

        recommendations.append(
            InstallRecommendation(
                version=version,
                reason="Referenced by project files but missing after cleanup.",
                command=_install_command(manager=preferred_manager, version=version, host=host),
            )
        )

    for item in removals:
        if not item.version:
            continue
        normalized = _to_major_minor(item.version)
        if normalized in existing_versions:
            continue
        if normalized not in {_to_major_minor(value) for value in required_versions}:
            continue

        if any(_to_major_minor(entry.version) == normalized for entry in recommendations):
            continue

        recommendations.append(
            InstallRecommendation(
                version=item.version,
                reason="Version is required and planned for removal.",
                command=_install_command(manager=preferred_manager, version=item.version, host=host),
            )
        )

    return recommendations


def _pick_primary(installations: list[PythonInstallation], host: HostArchitecture) -> PythonInstallation:
    source_rank = {
        "pyenv": 0,
        "homebrew": 1,
        "asdf": 2,
        "python.org": 3,
        "conda": 4,
        "unknown": 5,
        "system": 6,
    }

    def sort_key(item: PythonInstallation) -> tuple[int, int, int, str]:
        arch_rank = 0 if item.architecture == host.preferred_arch else 1
        path_rank = item.path_index if item.path_index is not None else 9999
        return (arch_rank, source_rank.get(item.source, 50), path_rank, item.path)

    return sorted(installations, key=sort_key)[0]


def _pick_manager(installations: list[PythonInstallation]) -> str:
    sources = {item.source for item in installations}
    if "pyenv" in sources:
        return "pyenv"
    if "homebrew" in sources:
        return "homebrew"
    return "pyenv"


def _install_command(manager: str, version: str, host: HostArchitecture) -> str:
    if manager == "homebrew":
        major_minor = _to_major_minor(version)
        return f"brew install python@{major_minor}"
    if manager == "pyenv":
        arch_prefix = "arch -arm64 " if host.machine == "arm64" else ""
        return f"{arch_prefix}pyenv install {version}".strip()
    return f"pyenv install {version}"


def _to_major_minor(version: str) -> str:
    parts = version.split(".")
    if len(parts) >= 2:
        return ".".join(parts[:2])
    return version


def _install_sort_key(item: PythonInstallation) -> tuple[int, int, str]:
    in_path_rank = 0 if item.in_path else 1
    path_index = item.path_index if item.path_index is not None else 9999
    return (in_path_rank, path_index, item.path)


def _push_removal(removals: list[RemovalCandidate], seen_paths: set[str], candidate: RemovalCandidate) -> None:
    if candidate.path in seen_paths:
        return
    removals.append(candidate)
    seen_paths.add(candidate.path)


def guess_brew_formula(version: str | None) -> str:
    if not version:
        return "python"
    parts = version.split(".")
    if len(parts) >= 2:
        return f"python@{parts[0]}.{parts[1]}"
    return "python"
