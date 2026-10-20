"""src/harness/visualizer.py: Analyzes repository AST and generates visual architecture diagrams & mind maps."""

from __future__ import annotations

import ast
from pathlib import Path
import re
from typing import Any

# Ignored directory patterns for visual analysis
_IGNORE_DIRS = {
    ".git", ".venv", "venv", ".sandbox_venv", "__pycache__", ".pytest_cache",
    ".idea", ".vscode", "node_modules", "target", "build", "dist"
}


def build_repository_inventory(repo_path: Path, max_files: int = 40) -> dict[str, Any]:
    """Scan directory tree, extract Python/JS/TS imports, classes, and function signatures."""
    repo_path = repo_path.resolve()
    modules: dict[str, dict[str, Any]] = {}
    entrypoints: list[str] = []
    tests: list[str] = []

    for file_path in sorted(repo_path.rglob("*")):
        if not file_path.is_file() or any(p in _IGNORE_DIRS for p in file_path.parts):
            continue

        rel_path = str(file_path.relative_to(repo_path)).replace("\\", "/")
        if len(modules) >= max_files:
            break

        suffix = file_path.suffix.lower()
        if suffix not in {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs"}:
            continue

        if "test" in rel_path or file_path.name.startswith("test_"):
            tests.append(rel_path)
            continue

        if file_path.name in {"main.py", "app.py", "autofix.py", "index.ts", "index.js", "server.js", "main.go"}:
            entrypoints.append(rel_path)

        # Parse AST for Python files
        imports: list[str] = []
        classes: list[str] = []
        functions: list[str] = []

        if suffix == ".py":
            try:
                tree = ast.parse(file_path.read_text(encoding="utf-8", errors="ignore"))
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for name in node.names:
                            imports.append(name.name)
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            imports.append(node.module)
                    elif isinstance(node, ast.ClassDef):
                        classes.append(node.name)
                    elif isinstance(node, ast.FunctionDef):
                        if not node.name.startswith("_"):
                            functions.append(node.name)
            except Exception:
                pass
        else:
            # Simple regex parser for JS/TS/Go imports
            try:
                text = file_path.read_text(encoding="utf-8", errors="ignore")
                js_imports = re.findall(r"(?:import|from)\s+['\"]([^'\"]+)['\"]", text)
                imports.extend(js_imports)
            except Exception:
                pass

        modules[rel_path] = {
            "classes": classes[:5],
            "functions": functions[:8],
            "imports": [imp for imp in imports if not imp.startswith("typing") and not imp.startswith("__")][:8],
        }

    return {
        "modules": modules,
        "entrypoints": entrypoints,
        "tests": tests,
    }


def format_inventory_for_prompt(inventory: dict[str, Any]) -> str:
    """Format inventory summary into structured text for model context."""
    lines = []
    lines.append("=== ENTRYPOINTS ===")
    lines.append(", ".join(inventory["entrypoints"]) or "(None detected)")
    lines.append("\n=== REPOSITORY MODULES & AST RELATIONSHIPS ===")
    for mod_path, info in inventory["modules"].items():
        classes_str = f"Classes: {', '.join(info['classes'])}" if info['classes'] else ""
        funcs_str = f"Functions: {', '.join(info['functions'])}" if info['functions'] else ""
        imports_str = f"Imports: {', '.join(info['imports'])}" if info['imports'] else ""
        details = " | ".join(filter(None, [classes_str, funcs_str, imports_str]))
        lines.append(f"• {mod_path} -> {details}")

    lines.append(f"\n=== TEST SUITES ({len(inventory['tests'])} files) ===")
    lines.append(", ".join(inventory["tests"][:10]) or "(None detected)")
    return "\n".join(lines)

