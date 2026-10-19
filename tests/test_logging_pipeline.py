"""tests/test_logging_pipeline.py: Unit tests for the automated logging instrumenter."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from src.harness.intent import RunnerMode, classify_intent
from src.harness.runner import HarnessRunner
from src.harness.verifier import PolyglotVerifier, VerificationResult


def test_classify_intent_add_logging():
    """Verify that logging-related requests resolve to RunnerMode.ADD_LOGGING."""
    assert classify_intent("Add logging to math_service.py") == RunnerMode.ADD_LOGGING
    assert classify_intent("Instrument logger inside user_controller.py") == RunnerMode.ADD_LOGGING
    assert classify_intent("Put logs in calculate_operations.py for debugging") == RunnerMode.ADD_LOGGING
    assert classify_intent("Add structured logging to all endpoints") == RunnerMode.ADD_LOGGING
    assert classify_intent("Enable logging in order service") == RunnerMode.ADD_LOGGING


def test_add_logging_diff_validation(tmp_path: Path):
    """Verify that _is_valid_remediation_diff accepts legitimate logging diffs and rejects diffs without logs."""
    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.ADD_LOGGING,
    )

    # Valid diff with logger.info
    valid_diff = """
diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,6 @@
+import logging
+logger = logging.getLogger(__name__)
+logger.info("Starting operation")
 def run():
     pass
"""
    is_valid, msg = runner._is_valid_remediation_diff(valid_diff)
    assert is_valid is True
    assert "logging instrumentation detected" in msg.lower()

    # Invalid diff without any logging statements
    invalid_diff = """
diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,3 +1,4 @@
 def run():
+    x = 10
     pass
"""
    is_valid, msg = runner._is_valid_remediation_diff(invalid_diff)
    assert is_valid is False
    assert "no logging statements" in msg.lower()


def test_add_logging_pipeline_pass_to_pass(tmp_path: Path):
    """Verify that _run_add_logging_pipeline instruments code and validates zero regressions."""
    app_file = tmp_path / "calc.py"
    app_file.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")

    test_file = tmp_path / "test_calc.py"
    test_file.write_text("from calc import add\ndef test_add():\n    assert add(2, 3) == 5\n", encoding="utf-8")

    runner = HarnessRunner(
        repo_path=tmp_path,
        mode=RunnerMode.ADD_LOGGING,
    )

    instrumented_code = (
        "FILE: calc.py\n"
        "```python\n"
        "import logging\n"
        "logger = logging.getLogger(__name__)\n\n"
        "def add(a, b):\n"
        "    logger.info(f'Adding {a} and {b}')\n"
        "    return a + b\n"
        "```\n"
    )

    diff_mock = (
        "diff --git a/calc.py b/calc.py\n"
        "--- a/calc.py\n"
        "+++ b/calc.py\n"
        "@@ -1,2 +1,6 @@\n"
        "+import logging\n"
        "+logger = logging.getLogger(__name__)\n"
        " def add(a, b):\n"
        "+    logger.info(f'Adding {a} and {b}')\n"
        "     return a + b\n"
    )

    with patch.object(runner, "_call_model", return_value=instrumented_code), \
         patch.object(PolyglotVerifier, "verify", return_value=VerificationResult(passed=True, exit_code=0, stdout="1 passed", stderr="", stack="python", command=["pytest"])), \
         patch.object(runner.git_tools, "git_diff", return_value={"has_changes": True, "diff": diff_mock}):
        
        success, summary = runner.run("Add logging to calc.py")

        assert success is True
        assert "Logging Instrumentation Succeeded" in summary
        assert "import logging" in app_file.read_text(encoding="utf-8")
