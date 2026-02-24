from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from cleanpy.architecture import detect_host_architecture
from cleanpy.executor import apply_cleanup_plan
from cleanpy.planner import build_cleanup_plan
from cleanpy.requirements import discover_required_versions
from cleanpy.scanner import scan_python_installations

app = typer.Typer(add_completion=False, no_args_is_help=False)
console = Console()


@app.command()
def run(
    apply: bool = typer.Option(False, "--apply", help="Apply auto-safe cleanup actions."),
    yes: bool = typer.Option(False, "--yes", help="Skip confirmation when --apply is used."),
    json_output: bool = typer.Option(False, "--json", help="Print JSON output."),
    root: Path = typer.Option(Path.cwd(), "--root", help="Project root for version requirement scan."),
) -> None:
    host = detect_host_architecture()
    installations = scan_python_installations(host)
    required_versions = discover_required_versions(root=root)
    plan = build_cleanup_plan(host=host, installations=installations, required_versions=required_versions)

    if json_output:
        console.print_json(json.dumps(plan.to_dict(), indent=2))
        return

    _render_header(host.machine, host.rosetta, host.preferred_arch)
    _render_required_versions(required_versions)
    _render_installations(plan.installations)
    _render_removals(plan.removals)
    _render_installs(plan.installs)

    if not apply:
        console.print("\nRun [bold]cleanpy --apply[/bold] to apply safe symlink removals.")
        return

    if not yes:
        confirmed = typer.confirm("Apply cleanup actions now?", default=False)
        if not confirmed:
            console.print("No changes applied.")
            return

    result = apply_cleanup_plan(plan)
    console.print(f"\nApplied removals: {len(result.applied)}")
    for path in result.applied:
        console.print(f"  - {path}")

    console.print(f"Skipped actions: {len(result.skipped)}")
    for reason in result.skipped:
        console.print(f"  - {reason}")

    if plan.installs:
        console.print("\nInstall after cleanup:")
        for recommendation in plan.installs:
            console.print(f"  - {recommendation.command}  # {recommendation.reason}")


def _render_header(machine: str, rosetta: bool, preferred_arch: str) -> None:
    console.print("[bold]cleanpy[/bold] architecture-aware Python cleanup")
    console.print(f"Host architecture: [bold]{machine}[/bold]")
    console.print(f"Rosetta translated shell: [bold]{'yes' if rosetta else 'no'}[/bold]")
    console.print(f"Preferred architecture target: [bold]{preferred_arch}[/bold]\n")


def _render_required_versions(required_versions: list[str]) -> None:
    if not required_versions:
        console.print("[bold]Required versions (from project files):[/bold] none detected\n")
        return
    listed = ", ".join(required_versions)
    console.print(f"[bold]Required versions (from project files):[/bold] {listed}\n")


def _render_installations(installations: list) -> None:
    table = Table(title="Installed now")
    table.add_column("Path", overflow="fold")
    table.add_column("Version")
    table.add_column("Arch")
    table.add_column("Source")
    table.add_column("PATH")

    for item in installations:
        path_note = item.path
        if item.is_broken_symlink:
            path_note = f"{item.path} (broken symlink)"
        path_value = str(item.path_index) if item.in_path and item.path_index is not None else "-"
        table.add_row(
            path_note,
            item.version or "unknown",
            item.architecture,
            item.source,
            path_value,
        )

    console.print(table)


def _render_removals(removals: list) -> None:
    table = Table(title="Remove")
    table.add_column("Path", overflow="fold")
    table.add_column("Reason", overflow="fold")
    table.add_column("Auto apply")
    table.add_column("Manual command", overflow="fold")

    if not removals:
        table.add_row("None", "-", "-", "-")
    else:
        for item in removals:
            table.add_row(
                item.path,
                item.reason,
                "yes" if item.auto_apply else "no",
                item.manual_command or "-",
            )

    console.print(table)


def _render_installs(installs: list) -> None:
    table = Table(title="Install after cleanup")
    table.add_column("Version")
    table.add_column("Command", overflow="fold")
    table.add_column("Reason", overflow="fold")

    if not installs:
        table.add_row("None", "-", "-")
    else:
        for item in installs:
            table.add_row(item.version, item.command, item.reason)

    console.print(table)
