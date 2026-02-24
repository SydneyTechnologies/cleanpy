# cleanpy MVP checklist

This checklist is optimized for one-command clarity:
`cleanpy` should show `Installed now`, `Remove`, and `Install after cleanup`.

## 1. Product behavior
- [x] Dry-run default.
- [x] `--apply` mode with confirmation.
- [x] `--yes` for non-interactive apply.
- [x] `--json` for machine-readable output.
- [x] System Python protection (`/usr/bin` blocked from removal).

## 2. Architecture awareness
- [x] Detect host architecture (`arm64`/`x86_64`).
- [x] Detect Rosetta shell translation.
- [x] Mark Python binary architecture (`arm64`, `x86_64`, `universal2`).
- [x] Flag Intel Homebrew installs on Apple Silicon for cleanup.

## 3. Scanner
- [x] Discover Python binaries from PATH.
- [x] Discover known locations (Homebrew, python.org, pyenv, asdf, conda).
- [x] Capture path, source, version, architecture, symlink health.

## 4. Planner
- [x] Build `Remove` list with explicit reasons.
- [x] Detect duplicate version installs and keep one primary runtime.
- [x] Parse required versions from project files:
  - `.python-version`
  - `.tool-versions`
  - `runtime.txt`
  - `Pipfile`
  - `pyproject.toml`
- [x] Build `Install after cleanup` commands for missing required versions.

## 5. Executor safety
- [x] Auto-apply only symlink-safe removals.
- [x] Skip risky removals and show manual actions.
- [ ] Add rollback snapshots before/after apply.
- [ ] Add typed confirmation for destructive non-symlink actions.

## 6. Next implementation steps
- [ ] Add explicit strategy modes (`arm64-only`, `dual-arch-isolated`, `x86-only`, `minimal-cleanup`).
- [ ] Add stronger PATH shadowing diagnostics.
- [ ] Add unit tests for parser/scanner/planner.
- [ ] Add integration tests with fixture-based fake installations.
- [ ] Package for `pipx` and ship `v0.1.0`.
