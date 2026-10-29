"""src/harness/intent.py: Lightweight intent classifier using a small local model."""

from __future__ import annotations

from enum import Enum
import logging
import ollama

log = logging.getLogger(__name__)

# Preferred classifier models from smallest to largest
_PREFERRED_CLASSIFIER_MODELS = [
    "qwen2.5:0.5b",
    "qwen2.5:1.5b",
    "qwen2.5:3b",
    "llama3.2:3b",
    "qwen2.5-coder:7b",
    "llama3.1:8b",
]


class RunnerMode(str, Enum):
    FIX = "fix"
    WRITE_CODE = "write-code"
    WRITE_TESTS = "write-tests"
    ADD_LOGGING = "add-logging"
    VISUALIZE = "visualize"
    VIBE_DOCS = "vibe-docs"


_CLASSIFICATION_PROMPT = """You are an intent classification assistant for an autonomous software engineering harness.
Given a user's objective or prompt, classify it into exactly one of these 6 modes:

- fix: Fixing bugs, troubleshooting broken code, resolving test failures, making existing features work correctly.
- write-code: Implementing a new module, creating new functions, building features from scratch.
- write-tests: Writing unit/integration tests for existing code, increasing test coverage, creating test suites.
- add-logging: Adding logging, telemetry, tracing, or logger statements to existing functions/classes.
- visualize: Generating architecture diagrams, code flow mind maps, system structure documentation, or dependency charts.
- vibe-docs: Generating the 6-document vibe coding documentation framework (prd.md, implementation_plan.md, audit.md, task_today.md, bugs.md, testing.md).

Objective:
{objective}

Reply with ONLY ONE word: 'fix', 'write-code', 'write-tests', 'add-logging', 'visualize', or 'vibe-docs'.
"""


def _resolve_available_model(preferred_model: str | None = None) -> str | None:
    """Find the best available local model for intent classification."""
    try:
        res = ollama.list()
        installed_models = []
        if hasattr(res, "models"):
            installed_models = [m.model for m in res.models]
        elif isinstance(res, dict) and "models" in res:
            installed_models = [m.get("name", "") for m in res["models"]]

        # Clean model names (strip :latest tag if needed for matching)
        installed_set = set(installed_models)
        installed_base = {m.split(":")[0]: m for m in installed_models}

        if preferred_model and (preferred_model in installed_set or preferred_model in installed_base):
            return preferred_model if preferred_model in installed_set else installed_base[preferred_model]

        # Search in preferred order
        for candidate in _PREFERRED_CLASSIFIER_MODELS:
            candidate_base = candidate.split(":")[0]
            if candidate in installed_set:
                return candidate
            if candidate_base in installed_base and not candidate_base.startswith("nomic"):
                return installed_base[candidate_base]

        # Fallback to any non-embedding model
        for m in installed_models:
            if not m.startswith("nomic") and "embed" not in m:
                return m
    except Exception as exc:
        log.warning("Could not list local Ollama models: %s", exc)

    return preferred_model or "qwen2.5:1.5b"


def classify_intent(objective: str, model_name: str | None = None, use_llm: bool = False) -> RunnerMode:
    """Classify user objective instantly using fast keyword heuristics, with optional LLM fallback."""
    if not objective or not objective.strip():
        return RunnerMode.FIX

    cleaned = objective.strip().lower()

    # Fast vibe-docs keywords
    vibe_keywords = [
        "vibe", "vibe coder", "vibe coding", "vibe docs", "vibe-docs", "prd", "prd.md",
        "implementation_plan", "audit.md", "task_today", "bugs.md", "testing.md",
        "6 docs", "six docs", "documentation system", "scaffold docs", "vibe files"
    ]
    # Fast visualization keywords
    visualize_keywords = [
        "architecture", "mind map", "mindmap", "code flow", "diagram",
        "visualize", "system design", "dependency graph", "flowchart"
    ]
    # Fast logging keywords
    logging_keywords = [
        "log", "logs", "logging", "logger", "telemetry", "tracing",
        "instrument", "add logs", "debug logs", "print logs", "structured logging"
    ]
    # Fast test-related keywords
    test_keywords = [
        "test", "tests", "testing", "pytest", "unit test", "integration test",
        "coverage", "assert", "mock", "reproduction"
    ]
    # Fast code creation keywords
    code_keywords = [
        "create", "implement", "build", "write code", "generate", "feature",
        "new function", "new class", "new module", "add endpoint", "develop"
    ]
    # Fast fix keywords
    fix_keywords = [
        "fix", "bug", "error", "exception", "crash", "traceback", "broken",
        "repair", "failing", "remediation", "resolve", "patch", "issue"
    ]

    # If prompt specifically asks for vibe coding documentation
    if any(k in cleaned for k in ["vibe coder", "vibe coding", "vibe docs", "vibe-docs", "prd.md", "audit.md", "task_today", "6 docs", "six docs"]):
        return RunnerMode.VIBE_DOCS

    # If prompt specifically asks to visualize / diagram architecture
    if any(k in cleaned for k in ["architecture", "mind map", "mindmap", "code flow", "diagram", "visualize", "dependency graph"]):
        return RunnerMode.VISUALIZE

    # If prompt specifically asks to add logs
    if any(k in cleaned for k in ["add log", "add logs", "add logging", "put log", "put logs", "insert log", "insert logs", "write log", "write logs", "enable logging"]):
        return RunnerMode.ADD_LOGGING

    # If prompt specifically asks to write tests
    if any(k in cleaned for k in ["write test", "write tests", "add test", "add tests", "create test", "test coverage"]):
        return RunnerMode.WRITE_TESTS

    # Check matches
    has_vibe = any(k in cleaned for k in vibe_keywords)
    has_vis = any(k in cleaned for k in visualize_keywords)
    has_log = any(k in cleaned for k in logging_keywords)
    has_test = any(k in cleaned for k in test_keywords)
    has_code = any(k in cleaned for k in code_keywords)
    has_fix = any(k in cleaned for k in fix_keywords)

    if has_vibe:
        return RunnerMode.VIBE_DOCS
    if has_vis and not has_fix:
        return RunnerMode.VISUALIZE
    if has_log and not has_fix:
        return RunnerMode.ADD_LOGGING
    if has_fix:
        return RunnerMode.FIX
    if has_test and not has_code:
        return RunnerMode.WRITE_TESTS
    if has_code and not has_fix:
        return RunnerMode.WRITE_CODE

    # If LLM classification wasn't explicitly requested, return FIX instantly without swapping models
    if not use_llm:
        return RunnerMode.FIX

    resolved_model = _resolve_available_model(model_name)
    if not resolved_model:
        return RunnerMode.FIX

    try:
        response = ollama.chat(
            model=resolved_model,
            messages=[{"role": "user", "content": _CLASSIFICATION_PROMPT.format(objective=objective)}],
            options={"temperature": 0.0},
        )
        content = response.get("message", {}).get("content", "").strip().lower()
        if "vibe" in content or "doc" in content:
            return RunnerMode.VIBE_DOCS
        elif "visual" in content or "architect" in content or "map" in content or "diagram" in content:
            return RunnerMode.VISUALIZE
        elif "log" in content:
            return RunnerMode.ADD_LOGGING
        elif "write-test" in content or "test" in content:
            return RunnerMode.WRITE_TESTS
        elif "write-code" in content or "code" in content:
            return RunnerMode.WRITE_CODE
        return RunnerMode.FIX
    except Exception:
        return RunnerMode.FIX
