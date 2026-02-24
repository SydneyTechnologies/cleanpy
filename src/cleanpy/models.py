from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class HostArchitecture:
    machine: str
    rosetta: bool
    preferred_arch: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PythonInstallation:
    path: str
    real_path: str
    version: str | None
    architecture: str
    source: str
    in_path: bool
    path_index: int | None
    is_symlink: bool
    is_broken_symlink: bool
    needs_rosetta: bool

    def version_key(self) -> str:
        if not self.version:
            return "unknown"
        parts = self.version.split(".")
        if len(parts) >= 2:
            return ".".join(parts[:2])
        return self.version

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RemovalCandidate:
    path: str
    reason: str
    action: str
    source: str
    architecture: str
    version: str | None
    auto_apply: bool
    manual_command: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class InstallRecommendation:
    version: str
    reason: str
    command: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CleanupPlan:
    host: HostArchitecture
    required_versions: list[str]
    installations: list[PythonInstallation]
    removals: list[RemovalCandidate]
    installs: list[InstallRecommendation]

    def to_dict(self) -> dict[str, Any]:
        return {
            "host": self.host.to_dict(),
            "required_versions": self.required_versions,
            "installations": [item.to_dict() for item in self.installations],
            "removals": [item.to_dict() for item in self.removals],
            "installs": [item.to_dict() for item in self.installs],
        }
