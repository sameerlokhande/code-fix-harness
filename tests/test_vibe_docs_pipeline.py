"""tests/test_vibe_docs_pipeline.py: Unit tests for Vibe Coder 6-doc framework."""

from pathlib import Path
from unittest.mock import patch

from src.harness.intent import RunnerMode, classify_intent
from src.harness.runner import HarnessRunner
from src.harness.vibe_docs import REQUIRED_VIBE_DOCS, extract_vibe_docs, generate_fallback_doc


def test_classify_intent_vibe_docs():
    """Verify that vibe coding and 6-doc requests resolve to RunnerMode.VIBE_DOCS."""
    assert classify_intent("Generate vibe coder documentation for this repo") == RunnerMode.VIBE_DOCS
    assert classify_intent("Scaffold prd.md, audit.md, and implementation plan") == RunnerMode.VIBE_DOCS
    assert classify_intent("I need the 6 docs for my vibe coding project") == RunnerMode.VIBE_DOCS
    assert classify_intent("A vibe coder using this solution needs 6 files prd.md, task_today.md") == RunnerMode.VIBE_DOCS


def test_generate_fallback_doc():
    """Verify fallback templates are generated with inventory awareness."""
    inv = {
        "modules": {"core.py": {}, "service.py": {}},
        "entrypoints": ["main.py"],
        "tests": ["test_core.py"],
    }
    for doc in REQUIRED_VIBE_DOCS:
        content = generate_fallback_doc(doc, "TestApp", inv)
        assert len(content) > 50
        assert "TestApp" in content
        if doc == "prd.md":
            assert "Product Requirements Document" in content
        elif doc == "audit.md":
            assert "Codebase Audit" in content
            assert "main.py" in content
        elif doc == "task_today.md":
            assert "Task Today" in content


def test_extract_vibe_docs_clean():
    """Verify multi-file extraction from model response."""
    sample_response = """
FILE: prd.md
```markdown
# Product Requirements Document
Core purpose and MVP features.
```

FILE: implementation_plan.md
```markdown
# Implementation Plan
Phase 1: Setup
```

FILE: audit.md
```markdown
# Codebase Audit
Code status: 80% complete.
```

FILE: task_today.md
```markdown
# Task Today
Immediate sprint checklist.
```

FILE: bugs.md
```markdown
# Active Bugs
BUG-01: Null input error.
```

FILE: testing.md
```markdown
# Testing Standards
Run pytest tests -v
```
"""
    extracted = extract_vibe_docs(sample_response, repo_name="DemoApp")
    extracted_dict = dict(extracted)
    assert len(extracted_dict) == 6
    for req in REQUIRED_VIBE_DOCS:
        assert req in extracted_dict
        assert len(extracted_dict[req]) > 10


def test_extract_vibe_docs_with_fallbacks():
    """Verify that omitted files are automatically supplemented with intelligent fallbacks."""
    partial_response = """
FILE: prd.md
```markdown
# Custom PRD
User specified PRD content.
```
"""
    extracted = extract_vibe_docs(partial_response, repo_name="DemoApp")
    extracted_dict = dict(extracted)
    assert len(extracted_dict) == 6
    assert "User specified PRD content" in extracted_dict["prd.md"]
    assert "Codebase Audit" in extracted_dict["audit.md"]
    assert "Task Today" in extracted_dict["task_today.md"]


def test_vibe_docs_diff_validation(tmp_path: Path):
    """Verify _is_valid_remediation_diff accepts valid 6-doc diffs and rejects invalid."""
    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.VIBE_DOCS,
    )

    valid_diff = """
diff --git a/prd.md b/prd.md
new file mode 100644
--- /dev/null
+++ b/prd.md
@@ -0,0 +1,5 @@
+# PRD
diff --git a/audit.md b/audit.md
new file mode 100644
--- /dev/null
+++ b/audit.md
@@ -0,0 +1,5 @@
+# Audit
diff --git a/task_today.md b/task_today.md
new file mode 100644
--- /dev/null
+++ b/task_today.md
@@ -0,0 +1,5 @@
+# Task Today
"""
    is_valid, msg = runner._is_valid_remediation_diff(valid_diff)
    assert is_valid is True
    assert "vibe coder documentation" in msg.lower()

    # Empty / unrelated diff
    invalid_diff = """
diff --git a/random.txt b/random.txt
new file mode 100644
--- /dev/null
+++ b/random.txt
@@ -0,0 +1,1 @@
+hello
"""
    is_valid, msg = runner._is_valid_remediation_diff(invalid_diff)
    assert is_valid is False


def test_vibe_docs_pipeline_execution(tmp_path: Path):
    """Verify _run_vibe_docs_pipeline generates all 6 files in workspace."""
    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.VIBE_DOCS,
    )

    mock_resp = """
FILE: prd.md
```markdown
# PRD Content
```
FILE: implementation_plan.md
```markdown
# Implementation Blueprint
```
FILE: audit.md
```markdown
# Reality Check Audit
```
FILE: task_today.md
```markdown
# Today Sprint
```
FILE: bugs.md
```markdown
# Bug Tracker
```
FILE: testing.md
```markdown
# Testing Guide
```
"""
    diff_mock = """
diff --git a/prd.md b/prd.md
new file mode 100644
--- /dev/null
+++ b/prd.md
@@ -0,0 +1,1 @@
+# PRD
diff --git a/audit.md b/audit.md
new file mode 100644
--- /dev/null
+++ b/audit.md
@@ -0,0 +1,1 @@
+# Audit
diff --git a/task_today.md b/task_today.md
new file mode 100644
--- /dev/null
+++ b/task_today.md
@@ -0,0 +1,1 @@
+# Task
"""

    with patch.object(runner, "_call_model", return_value=mock_resp), \
         patch.object(runner.git_tools, "git_diff", return_value={"has_changes": True, "diff": diff_mock}):

        success, summary = runner.run("Generate vibe coder docs")
        assert success is True
        assert "Vibe Coder Documentation Succeeded" in summary
        for req in REQUIRED_VIBE_DOCS:
            assert (tmp_path / req).exists()

