# cleanpy

`cleanpy` is an architecture-aware CLI to simplify Python cleanup on macOS.

It answers three questions in one run:
- What Python installs exist right now?
- What should be removed?
- What should be installed after cleanup?

## Quick start

```bash
pip install -e .
cleanpy
```

## Commands

```bash
# Dry run (default)
cleanpy

# Apply auto-safe symlink removals (asks for confirmation)
cleanpy --apply

# Apply without prompt
cleanpy --apply --yes

# Machine-readable output
cleanpy --json
```

## Notes
- Architecture is auto-detected (`arm64` vs `x86_64`) and Rosetta state is shown.
- System Python under `/usr/bin` is never removed.
- `--apply` currently auto-removes only safe symlink candidates. Other removals are shown with manual commands.
