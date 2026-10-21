"""tests/test_visualize_pipeline.py: Unit tests for visual architecture & mind map generator."""

from pathlib import Path
from unittest.mock import patch

from src.harness.intent import RunnerMode, classify_intent
from src.harness.runner import HarnessRunner
from src.harness.visualizer import (
    build_repository_inventory,
    extract_markdown_table,
    format_inventory_for_prompt,
    generate_interactive_html,
)


def test_classify_intent_visualize():
    """Verify that architecture and diagram requests resolve to RunnerMode.VISUALIZE."""
    assert classify_intent("Show me the architecture of this repo") == RunnerMode.VISUALIZE
    assert classify_intent("Generate a code flow mind map for the project") == RunnerMode.VISUALIZE
    assert classify_intent("Create a visual dependency graph and diagram") == RunnerMode.VISUALIZE
    assert classify_intent("Document the system architecture and structure") == RunnerMode.VISUALIZE


def test_build_repository_inventory(tmp_path: Path):
    """Test AST inventory scanner correctly discovers modules, classes, and entrypoints."""
    # Create mock files
    main_py = tmp_path / "main.py"
    main_py.write_text("import utils\n\ndef run(): pass\n", encoding="utf-8")

    calc_py = tmp_path / "calc.py"
    calc_py.write_text("class Calculator:\n    def add(self, a, b): return a + b\n", encoding="utf-8")

    test_py = tmp_path / "test_calc.py"
    test_py.write_text("def test_add(): pass\n", encoding="utf-8")

    inv = build_repository_inventory(tmp_path)
    assert "main.py" in inv["entrypoints"]
    assert "test_calc.py" in inv["tests"]
    assert "calc.py" in inv["modules"]
    assert "Calculator" in inv["modules"]["calc.py"]["classes"]

    prompt_summary = format_inventory_for_prompt(inv)
    assert "Calculator" in prompt_summary
    assert "main.py" in prompt_summary


def test_visualize_diff_validation(tmp_path: Path):
    """Verify _is_valid_remediation_diff accepts valid Mermaid ARCHITECTURE.md and rejects invalid."""
    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.VISUALIZE,
    )

    valid_diff = """
diff --git a/ARCHITECTURE.md b/ARCHITECTURE.md
new file mode 100644
--- /dev/null
+++ b/ARCHITECTURE.md
@@ -0,0 +1,10 @@
+# Architecture
+```mermaid
+graph TD
+  A --> B
+```
+"""
    is_valid, msg = runner._is_valid_remediation_diff(valid_diff)
    assert is_valid is True
    assert "visual architecture" in msg.lower()

    # Invalid diff without Mermaid
    invalid_diff = """
diff --git a/ARCHITECTURE.md b/ARCHITECTURE.md
new file mode 100644
--- /dev/null
+++ b/ARCHITECTURE.md
@@ -0,0 +1,2 @@
+# Plain text without diagrams
+"""
    is_valid, msg = runner._is_valid_remediation_diff(invalid_diff)
    assert is_valid is False
    assert "missing mermaid" in msg.lower()


def test_visualize_pipeline_execution(tmp_path: Path):
    """Verify _run_visualize_pipeline writes ARCHITECTURE.md cleanly."""
    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.VISUALIZE,
    )

    mock_model_output = """
FILE: ARCHITECTURE.md
```markdown
# System Architecture

## Component Graph
```mermaid
graph TD
  Client --> API
  API --> DB
```
```
"""

    diff_mock = """
diff --git a/ARCHITECTURE.md b/ARCHITECTURE.md
new file mode 100644
--- /dev/null
+++ b/ARCHITECTURE.md
@@ -0,0 +1,8 @@
+# System Architecture
+```mermaid
+graph TD
+  Client --> API
+```
+"""

    with patch.object(runner, "_call_model", return_value=mock_model_output), \
         patch.object(runner.git_tools, "git_diff", return_value={"has_changes": True, "diff": diff_mock}):

        success, summary = runner.run("Generate architecture mind map")
        assert success is True
        assert "Visual Architecture Succeeded" in summary
        assert (tmp_path / "ARCHITECTURE.md").exists()
        assert (tmp_path / "ARCHITECTURE.html").exists()
        html_content = (tmp_path / "ARCHITECTURE.html").read_text(encoding="utf-8")
        assert "mermaid" in html_content
        assert "svgPanZoom" in html_content


def test_extract_markdown_table_safely_ignores_diagram_pipes():
    """Verify extract_markdown_table ignores Mermaid -->|labels| and extracts valid markdown tables."""
    raw_md = """# System Architecture

```mermaid
graph TD
    User -->|Message| Entrypoints["src/main.py"]
    Entrypoints --> CoreServices["Core Services"]
```

## Component Breakdown Table

| Component | Responsibility |
| --- | --- |
| **WhatsAppAdapter** | Manages `WhatsApp` interactions |
| **OllamaClient** | Interacts with Ollama |
"""
    table_html = extract_markdown_table(raw_md)
    assert "<table class='data-table'>" in table_html
    assert "<th>Component</th>" in table_html
    assert "<th>Responsibility</th>" in table_html
    assert "<strong>WhatsAppAdapter</strong>" in table_html
    assert "<code>WhatsApp</code>" in table_html
    assert "Message" not in table_html  # Must not contain Mermaid arrow text
    assert "mermaid" not in table_html


def test_generate_interactive_html_includes_repo_name():
    """Verify generate_interactive_html reflects the project name cleanly."""
    raw_md = """# System Architecture
```mermaid
graph TD
  A --> B
```
"""
    html_out = generate_interactive_html(raw_md, repo_name="whatsapp-agent")
    assert "AutoFixer Visual Architecture — whatsapp-agent" in html_out
    assert "Visual Architecture &bull; <span class=\"repo-badge\">whatsapp-agent</span>" in html_out



