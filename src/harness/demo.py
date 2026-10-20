"""src/harness/demo.py: Zero-dependency recruiter showcase demo.

Simulates the complete AutoFixer harness pipeline in seconds without requiring Ollama or external models.
Demonstrates:
  1. Intent Classification
  2. Isolated Sandboxing (.sandbox_venv simulation)
  3. Fail-to-Pass Verification Contract
  4. Minimal Fix Synthesis
  5. Pass-to-Pass Regression Verification (Exit Code 0)
  6. Patch Export and GitHub Publishing Flow
"""

from __future__ import annotations

import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

# Ensure console handles Windows output safely without encoding errors
console = Console(force_terminal=True, legacy_windows=False, no_color=False)




def run_demo() -> int:
    """Execute the recruiter demonstration flow."""
    console.clear()

    # 1. Header Banner
    banner = Panel(
        "[bold cyan][*] AutoFixer Interactive Recruiter Demo[/]\n"
        "[dim]Simulating complete AI Harness pipeline on a zero-division error in under 10 seconds[/]",
        border_style="bright_blue",
        padding=(0, 2),
    )
    console.print(banner)
    time.sleep(0.8)

    # 2. Context Card
    ctx_table = Table(show_header=False, box=None, padding=(0, 1))
    ctx_table.add_row("[bold cyan]Target:[/]", "[white]./evals/mock_bug_repo/math_service.py[/]")
    ctx_table.add_row("[bold cyan]Objective:[/]", "[italic white]\"Fix ZeroDivisionError in divide_numbers and ensure ValueError is raised with informative message\"[/]")
    ctx_table.add_row("[bold cyan]Mode:[/]", "[bold yellow]AUTO -> FIX (Classified)[/]")
    console.print(Panel(ctx_table, title="[bold green]Target & Objective[/]", border_style="green"))
    time.sleep(1.0)

    # 3. Phased Execution Stepper (ASCII-safe progress indicators)
    steps = [
        ("[1/5] Ingesting Codebase & AST Structure...", 0.4),
        ("[2/5] Synthesizing Reproduction Test...", 0.5),
        ("[3/5] Verifying Fail-to-Pass Contract...", 0.6),
    ]

    for desc, pause in steps:
        console.print(f"  [cyan][..][/] [bold white]{desc}[/]")
        time.sleep(pause)

    console.print("  [bold green][PASS][/] [bold]Fail-to-Pass Verification Gate:[/] Baseline test execution confirmed [bold red]FAILED[/] as required.\n")
    time.sleep(0.5)

    steps_part2 = [
        ("[4/5] Synthesizing Minimal Remediation...", 0.6),
        ("[5/5] Verifying Pass-to-Pass Regression Suite...", 0.5),
    ]
    for desc, pause in steps_part2:
        console.print(f"  [yellow][..][/] [bold white]{desc}[/]")
        time.sleep(pause)

    console.print("  [bold green][PASS][/] [bold]Pass-to-Pass Verification Gate:[/] All test suites pass cleanly with [bold green]Exit Code 0[/].\n")
    time.sleep(0.5)


    # 4. Colorized Unified Diff Preview
    diff_text = """--- a/math_service.py
+++ b/math_service.py
@@ -10,4 +10,6 @@ def divide_numbers(a: float, b: float) -> float:
-    return a / b
+    if b == 0:
+        raise ValueError("Cannot divide by zero")
+    return a / b"""

    syntax = Syntax(diff_text, "diff", theme="monokai", line_numbers=False)
    console.print(Panel(syntax, title="[bold yellow]Generated Clean Remediation Patch[/]", border_style="yellow"))
    time.sleep(1.0)

    # 5. Result Summary Card
    res_table = Table(show_header=False, box=None, padding=(0, 2))
    res_table.add_row("[bold cyan]Remediation Status:[/]", "[bold green]PASSED (Exit Code: 0)[/]")
    res_table.add_row("[bold cyan]Invariants Certified:[/]", "[bold green]Fail-to-Pass [OK]  |  Pass-to-Pass [OK]  |  Zero-Pollution Sandbox [OK][/]")
    res_table.add_row("[bold cyan]Patch Artifact:[/]", "[white]./remediation.patch[/]")
    res_table.add_row("[bold cyan]GitHub Deployment:[/]", "[bold bright_blue]Branch 'autofixer/remediation-demo' ready with PR URL[/]")

    console.print(Panel(
        res_table,
        title="[bold bright_green][OK] DEMO COMPLETED SUCCESSFULLY[/]",
        border_style="bright_green",
        padding=(0, 1)
    ))

    return 0
