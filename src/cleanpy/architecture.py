from __future__ import annotations

import platform
import subprocess

from cleanpy.models import HostArchitecture


def detect_host_architecture() -> HostArchitecture:
    machine = platform.machine().strip().lower() or "unknown"
    rosetta = _is_rosetta_translated()

    preferred_arch = "arm64" if machine == "arm64" and not rosetta else "x86_64"
    if machine == "arm64" and rosetta:
        preferred_arch = "arm64"

    return HostArchitecture(machine=machine, rosetta=rosetta, preferred_arch=preferred_arch)


def _is_rosetta_translated() -> bool:
    try:
        result = subprocess.run(
            ["sysctl", "-in", "sysctl.proc_translated"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False

    return result.stdout.strip() == "1"
