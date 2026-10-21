"""src/harness/visualizer.py: Analyzes repository AST and generates visual architecture diagrams & mind maps."""

from __future__ import annotations

import ast
import html
from pathlib import Path
import re
from typing import Any

# Ignored directory patterns for visual analysis
_IGNORE_DIRS = {
    ".git", ".venv", "venv", ".sandbox_venv", "__pycache__", ".pytest_cache",
    ".idea", ".vscode", "node_modules", "target", "build", "dist"
}


def sanitize_mermaid_diagram(code: str) -> str:
    """Sanitize raw LLM Mermaid diagram code so it compiles without Mermaid syntax errors."""
    if not code or not code.strip():
        return 'graph TD\n  Client["Client / User"] --> Core["Application Logic"]'

    lines = code.strip().splitlines()
    clean_lines = []

    # Check if first line has valid diagram directive
    first_line = lines[0].strip() if lines else ""
    valid_directives = ("graph", "flowchart", "mindmap", "sequenceDiagram", "classDiagram", "erDiagram")
    if not any(first_line.startswith(vd) for vd in valid_directives):
        clean_lines.append("graph TD")

    for line in lines:
        # Normalize common syntax errors in graph diagrams (e.g. unquoted spaces or slashes in node names)
        # Fix unquoted nodes like `Data/IO Layers` or `Core Services` when used with arrows
        fixed_line = line
        if "-->" in line or "---" in line or "-.->" in line:
            # Replace `Data/IO Layers` or multi-word targets that lack quotes/brackets
            fixed_line = re.sub(r"-->\s*([a-zA-Z0-9_\s/]+)\s*$", lambda m: f'--> id_{re.sub(r"[^a-zA-Z0-9]", "_", m.group(1).strip())}["{m.group(1).strip()}"]' if "[" not in m.group(1) and " " in m.group(1) else m.group(0), fixed_line)
        clean_lines.append(fixed_line)

    return "\n".join(clean_lines)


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


def _format_table_cell(raw_text: str) -> str:
    """Safely escape HTML and convert inline markdown formatting (bold, backticks)."""
    escaped = html.escape(raw_text.strip())
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def extract_markdown_table(markdown_content: str) -> str:
    """Extract standard markdown table while safely ignoring code blocks and Mermaid diagrams."""
    # 1. Strip all code blocks (Mermaid diagrams, python code, etc.)
    text_without_code = re.sub(r"```[\s\S]*?```", "", markdown_content)

    # 2. Iterate line by line to locate a contiguous Markdown table block
    lines = [line.strip() for line in text_without_code.splitlines()]
    table_blocks: list[list[str]] = []
    current_block: list[str] = []

    for line in lines:
        if line.startswith("|") and line.endswith("|") and line.count("|") >= 2:
            current_block.append(line)
        else:
            if current_block:
                table_blocks.append(list(current_block))
                current_block.clear()
    if current_block:
        table_blocks.append(list(current_block))

    # Look for a block with at least header, delimiter row (| --- |), and one data row
    for block in table_blocks:
        if len(block) >= 3 and re.match(r"^\|(?:\s*:?-+:?\s*\|)+$", block[1]):
            header_cells = [c.strip() for c in block[0].strip("|").split("|")]
            header_html = "".join(f"<th>{_format_table_cell(c)}</th>" for c in header_cells)
            body_rows = []
            for row_line in block[2:]:
                cells = [c.strip() for c in row_line.strip("|").split("|")]
                # Align cell count to header
                if len(cells) < len(header_cells):
                    cells += [""] * (len(header_cells) - len(cells))
                elif len(cells) > len(header_cells):
                    cells = cells[: len(header_cells)]
                cells_html = "".join(f"<td>{_format_table_cell(c)}</td>" for c in cells)
                body_rows.append(f"<tr>{cells_html}</tr>")

            if body_rows:
                return (
                    f"<table class='data-table'>"
                    f"<thead><tr>{header_html}</tr></thead>"
                    f"<tbody>{''.join(body_rows)}</tbody>"
                    f"</table>"
                )

    return "<p class='dim'>No component table detected.</p>"


def generate_interactive_html(markdown_content: str, repo_name: str = "Repository") -> str:
    """Extract Mermaid diagrams and component tables from markdown and compile a standalone interactive HTML dashboard."""
    # Extract mermaid blocks
    mermaid_blocks = re.findall(r"```mermaid\s*\r?\n([\s\S]*?)```", markdown_content)
    raw_arch = mermaid_blocks[0].strip() if len(mermaid_blocks) > 0 else "graph TD\n  Client[\"Client / User\"] --> Core[\"Application Logic\"]"
    raw_mindmap = mermaid_blocks[1].strip() if len(mermaid_blocks) > 1 else "mindmap\n  root((System))\n    Core\n    Data"
    raw_seq = mermaid_blocks[2].strip() if len(mermaid_blocks) > 2 else ""

    arch_diagram = sanitize_mermaid_diagram(raw_arch)
    mindmap_diagram = sanitize_mermaid_diagram(raw_mindmap)
    seq_diagram = sanitize_mermaid_diagram(raw_seq) if raw_seq else ""

    # Extract markdown tables cleanly
    table_html = extract_markdown_table(markdown_content)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AutoFixer Visual Architecture — {html.escape(repo_name)}</title>
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.0/dist/mermaid.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/svg-pan-zoom@3.6.1/dist/svg-pan-zoom.min.js"></script>
  <style>
    :root {{
      --bg: #090D16;
      --card-bg: rgba(18, 24, 38, 0.7);
      --border: rgba(255, 255, 255, 0.08);
      --accent: #3B82F6;
      --accent-glow: rgba(59, 130, 246, 0.25);
      --text: #F3F4F6;
      --text-dim: #9CA3AF;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      overflow-x: hidden;
    }}
    header {{
      background: rgba(15, 23, 42, 0.85);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 1rem 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      position: sticky;
      top: 0;
      z-index: 50;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }}
    .logo-badge {{
      background: linear-gradient(135deg, #2563EB, #7C3AED);
      color: white;
      font-weight: 800;
      padding: 0.35rem 0.65rem;
      border-radius: 8px;
      font-size: 0.9rem;
      letter-spacing: 0.5px;
    }}
    .title {{ font-size: 1.15rem; font-weight: 700; color: #FFF; }}
    .status-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 0.35rem 0.85rem;
      background: rgba(16, 185, 129, 0.12);
      border: 1px solid rgba(16, 185, 129, 0.3);
      color: #34D399;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 600;
    }}
    .nav-tabs {{
      display: flex;
      gap: 0.5rem;
      padding: 1.25rem 2rem 0;
      border-bottom: 1px solid var(--border);
    }}
    .tab-btn {{
      background: transparent;
      border: none;
      color: var(--text-dim);
      padding: 0.65rem 1.25rem;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      border-bottom: 2px solid transparent;
      transition: all 0.2s ease;
    }}
    .tab-btn:hover {{ color: var(--text); }}
    .tab-btn.active {{
      color: #60A5FA;
      border-bottom-color: #3B82F6;
      background: rgba(59, 130, 246, 0.08);
      border-radius: 6px 6px 0 0;
    }}
    main {{ flex: 1; padding: 2rem; max-width: 1400px; margin: 0 auto; width: 100%; }}
    .tab-content {{ display: none; }}
    .tab-content.active {{ display: block; }}
    .viewer-card {{
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.5rem;
      box-shadow: 0 8px 32px rgba(0,0,0,0.4);
      position: relative;
    }}
    .diagram-controls {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 1rem;
      padding-bottom: 0.75rem;
      border-bottom: 1px solid var(--border);
    }}
    .diagram-controls h3 {{ font-size: 1.05rem; color: #E2E8F0; }}
    .btn-group {{ display: flex; gap: 0.5rem; }}
    .btn {{
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 0.35rem 0.75rem;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.8rem;
    }}
    .btn:hover {{ background: rgba(255, 255, 255, 0.16); }}
    .diagram-canvas {{
      min-height: 600px;
      width: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: auto;
      background: #0B1120;
      border-radius: 10px;
      border: 1px solid rgba(255, 255, 255, 0.08);
      padding: 1.5rem;
    }}
    .diagram-canvas svg {{
      width: 100% !important;
      height: 100% !important;
      min-height: 550px;
      overflow: visible;
    }}
    .data-table {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 1rem;
    }}
    .data-table th, .data-table td {{
      padding: 0.85rem 1rem;
      text-align: left;
      border-bottom: 1px solid var(--border);
      font-size: 0.9rem;
    }}
    .data-table th {{
      color: #93C5FD;
      font-weight: 600;
      background: rgba(30, 41, 59, 0.5);
    }}
    .data-table tr:hover td {{ background: rgba(255, 255, 255, 0.02); }}
    .data-table code {{
      background: rgba(59, 130, 246, 0.15);
      color: #93C5FD;
      padding: 0.15rem 0.4rem;
      border-radius: 4px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.85rem;
    }}
    .data-table strong {{
      color: #F3F4F6;
      font-weight: 600;
    }}
    .repo-badge {{
      color: #93C5FD;
      background: rgba(59, 130, 246, 0.15);
      border: 1px solid rgba(59, 130, 246, 0.3);
      padding: 0.15rem 0.5rem;
      border-radius: 6px;
      font-size: 0.95rem;
      font-weight: 600;
    }}
    .fallback-code {{
      background: rgba(0,0,0,0.4);
      padding: 1rem;
      border-radius: 8px;
      font-family: monospace;
      color: #F87171;
      font-size: 0.85rem;
      white-space: pre-wrap;
    }}
    footer {{
      text-align: center;
      padding: 1.5rem;
      color: var(--text-dim);
      font-size: 0.85rem;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <span class="logo-badge">AutoFixer</span>
      <span class="title">Visual Architecture &bull; <span class="repo-badge">{html.escape(repo_name)}</span></span>
    </div>
    <div class="status-pill">
      <span>●</span> Mode: VISUALIZE (Zero Regressions)
    </div>
  </header>

  <nav class="nav-tabs">
    <button class="tab-btn active" onclick="switchTab('arch')">🌐 System Architecture</button>
    <button class="tab-btn" onclick="switchTab('mindmap')">🧠 Component Mind Map</button>
    {"<button class='tab-btn' onclick=\"switchTab('sequence')\">⏱️ Runtime Sequence Flow</button>" if seq_diagram else ""}
    <button class="tab-btn" onclick="switchTab('table')">📦 Component Breakdown</button>
  </nav>

  <main>
    <!-- Tab 1: System Architecture -->
    <div id="tab-arch" class="tab-content active">
      <div class="viewer-card">
        <div class="diagram-controls">
          <h3>System Architecture Diagram</h3>
          <div class="btn-group">
            <button class="btn" onclick="zoomIn('canvas-arch')">➕ Zoom In</button>
            <button class="btn" onclick="zoomOut('canvas-arch')">➖ Zoom Out</button>
            <button class="btn" onclick="resetZoom('canvas-arch')">↺ Reset</button>
          </div>
        </div>
        <div class="diagram-canvas" id="canvas-arch">
          <div class="mermaid" id="svg-arch">
{html.escape(arch_diagram)}
          </div>
        </div>
      </div>
    </div>

    <!-- Tab 2: Mind Map -->
    <div id="tab-mindmap" class="tab-content">
      <div class="viewer-card">
        <div class="diagram-controls">
          <h3>Component & Layer Mind Map</h3>
          <div class="btn-group">
            <button class="btn" onclick="zoomIn('canvas-mindmap')">➕ Zoom In</button>
            <button class="btn" onclick="zoomOut('canvas-mindmap')">➖ Zoom Out</button>
            <button class="btn" onclick="resetZoom('canvas-mindmap')">↺ Reset</button>
          </div>
        </div>
        <div class="diagram-canvas" id="canvas-mindmap">
          <div class="mermaid" id="svg-mindmap">
{html.escape(mindmap_diagram)}
          </div>
        </div>
      </div>
    </div>

    <!-- Tab 3: Sequence Diagram -->
    {f'''<div id="tab-sequence" class="tab-content">
      <div class="viewer-card">
        <div class="diagram-controls">
          <h3>Runtime Execution Sequence Flow</h3>
          <div class="btn-group">
            <button class="btn" onclick="zoomIn('canvas-seq')">➕ Zoom In</button>
            <button class="btn" onclick="zoomOut('canvas-seq')">➖ Zoom Out</button>
            <button class="btn" onclick="resetZoom('canvas-seq')">↺ Reset</button>
          </div>
        </div>
        <div class="diagram-canvas" id="canvas-seq">
          <div class="mermaid" id="svg-seq">
{html.escape(seq_diagram)}
          </div>
        </div>
      </div>
    </div>''' if seq_diagram else ''}

    <!-- Tab 4: Component Table -->
    <div id="tab-table" class="tab-content">
      <div class="viewer-card">
        <div class="diagram-controls">
          <h3>Module Responsibilities</h3>
        </div>
        {table_html}
      </div>
    </div>
  </main>

  <footer>
    Generated autonomously by <strong>AutoFixer</strong> — AI Harness Engineering Paradigm
  </footer>

  <script>
    mermaid.initialize({{
      startOnLoad: false,
      securityLevel: 'loose',
      theme: 'dark',
      flowchart: {{ htmlLabels: true, curve: 'basis' }},
      themeVariables: {{
        primaryColor: '#2563EB',
        primaryTextColor: '#FFFFFF',
        primaryBorderColor: '#60A5FA',
        lineColor: '#93C5FD',
        secondaryColor: '#7C3AED',
        tertiaryColor: '#1E293B',
        background: '#0B1120'
      }}
    }});

    const panZoomInstances = {{}};

    function initPanZoom(canvasId) {{
      setTimeout(() => {{
        const svg = document.querySelector('#' + canvasId + ' svg');
        if (svg && !panZoomInstances[canvasId]) {{
          try {{
            // Remove hardcoded max-height / height overrides that crop sequence diagrams
            svg.style.maxHeight = 'none';
            svg.style.height = '100%';
            svg.style.width = '100%';
            panZoomInstances[canvasId] = svgPanZoom(svg, {{
              zoomEnabled: true,
              controlIconsEnabled: false,
              fit: false,
              center: true,
              minZoom: 0.2,
              maxZoom: 8.0,
              contain: false
            }});
          }} catch (e) {{
            console.warn('panZoom not applicable to this SVG:', e);
          }}
        }}
      }}, 300);
    }}

    async function renderAllMermaid() {{
      try {{
        await mermaid.run();
        initPanZoom('canvas-arch');
      }} catch (err) {{
        console.error('Mermaid render error:', err);
      }}
    }}

    function switchTab(tabKey) {{
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      if (event && event.target) event.target.classList.add('active');
      const target = document.getElementById('tab-' + tabKey);
      if (target) {{
        target.classList.add('active');
        if (tabKey === 'arch') initPanZoom('canvas-arch');
        if (tabKey === 'mindmap') initPanZoom('canvas-mindmap');
        if (tabKey === 'sequence') initPanZoom('canvas-seq');
      }}
    }}

    function zoomIn(id) {{ if (panZoomInstances[id]) panZoomInstances[id].zoomIn(); }}
    function zoomOut(id) {{ if (panZoomInstances[id]) panZoomInstances[id].zoomOut(); }}
    function resetZoom(id) {{ if (panZoomInstances[id]) {{ panZoomInstances[id].resetZoom(); panZoomInstances[id].center(); }} }}

    window.addEventListener('DOMContentLoaded', renderAllMermaid);
  </script>
</body>
</html>
"""
