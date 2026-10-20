"""src/harness/ui.py: Modern terminal UI and dashboard components using Rich."""

from __future__ import annotations

import sys
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.syntax import Syntax

# Shared Rich console with Windows safe terminal encoding
console = Console(force_terminal=True, legacy_windows=False)



def print_banner() -> None:
    """Render the high-impact AutoFixer CLI header banner."""
    content = Text()
    content.append("[*] AutoFixer ", style="bold cyan")
    content.append("— Autonomous Polyglot Code Engineering Harness\n", style="bold white")
    content.append("Governed AI Engineering • Deterministic Test Contracts • Physical Sandbox Isolation", style="dim italic")

    panel = Panel(
        content,
        border_style="bright_blue",
        padding=(0, 2),
    )
    console.print(panel)


def print_step(step: str, title: str, status: str = "RUNNING", detail: str = "") -> None:
    """Print a clean step execution pill."""
    status_styles = {
        "RUNNING": ("bold yellow", "[..]"),
        "PASS": ("bold green", "[OK]"),
        "FAIL": ("bold red", "[X]"),
        "INFO": ("bold cyan", "[i]"),
        "SKIP": ("dim", "[-]"),
    }
    style, icon = status_styles.get(status, ("bold white", "[*]"))

    text = Text()
    text.append(f"  [{step}] ", style="bold bright_blue")
    text.append(f"{icon} {title} ", style=style)
    if detail:
        text.append(f"({detail})", style="dim")
    console.print(text)


def print_pipeline_card(target: str, mode: str, interactive: bool) -> None:
    """Display the active job configuration card."""
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_row("[bold cyan]Target:[/]", f"[white]{target}[/]")
    table.add_row("[bold cyan]Active Mode:[/]", f"[bold yellow]{mode.upper()}[/]")
    table.add_row("[bold cyan]Verification Gate:[/]", f"[white]{'Interactive Approval' if interactive else 'Autonomous Execution'}[/]")

    panel = Panel(
        table,
        title="[bold green]Execution Context[/]",
        border_style="green",
        padding=(0, 1),
    )
    console.print(panel)


def print_diff_preview(diff_text: str, max_lines: int = 25) -> None:
    """Display colorized syntax-highlighted diff output."""
    if not diff_text or not diff_text.strip():
        console.print("    [dim italic](No changes in workspace diff)[/]")
        return

    lines = diff_text.splitlines()
    truncated = len(lines) > max_lines
    preview = "\n".join(lines[:max_lines])

    syntax = Syntax(preview, "diff", theme="monokai", line_numbers=False)
    panel = Panel(
        syntax,
        title="[bold yellow]Unified Patch Diff Preview[/]",
        border_style="yellow",
        subtitle=f"[dim]({len(lines)} lines total - {'showing first ' + str(max_lines) if truncated else 'full diff'})[/]",
        padding=(0, 1),
    )
    console.print(panel)


def print_summary_card(success: bool, mode: str, summary: str, patch_path: str | None = None) -> None:
    """Display execution result card."""
    if success:
        title = "[OK] GOAL ACHIEVED: Remediation Verified with Exit Code 0"
        border_style = "bold bright_green"
    else:
        title = "[X] VERIFICATION FAILED: Acceptance Criteria Not Satisfied"
        border_style = "bold red"


    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_row("[bold cyan]Status:[/]", f"[bold {'green' if success else 'red'}]{'SUCCESS' if success else 'FAILED'}[/]")
    table.add_row("[bold cyan]Mode:[/]", f"[white]{mode.upper()}[/]")
    if patch_path:
        table.add_row("[bold cyan]Patch Artifact:[/]", f"[bold green]{patch_path}[/]")

    panel = Panel(
        table,
        title=f"[{border_style}]{title}[/]",
        border_style=border_style,
        padding=(0, 1),
    )
    console.print(panel)
