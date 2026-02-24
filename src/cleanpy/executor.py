from __future__ import annotations

import os
from dataclasses import dataclass

from cleanpy.models import CleanupPlan


@dataclass
class ApplyResult:
    applied: list[str]
    skipped: list[str]


def apply_cleanup_plan(plan: CleanupPlan) -> ApplyResult:
    applied: list[str] = []
    skipped: list[str] = []

    for candidate in plan.removals:
        if not candidate.auto_apply:
            skipped.append(f"{candidate.path} (manual: {candidate.manual_command or 'review and remove manually'})")
            continue
        if not os.path.lexists(candidate.path):
            skipped.append(f"{candidate.path} (already absent)")
            continue
        if candidate.path.startswith("/usr/bin/"):
            skipped.append(f"{candidate.path} (system path blocked)")
            continue

        try:
            os.unlink(candidate.path)
            applied.append(candidate.path)
        except OSError as exc:
            skipped.append(f"{candidate.path} ({exc})")

    return ApplyResult(applied=applied, skipped=skipped)
