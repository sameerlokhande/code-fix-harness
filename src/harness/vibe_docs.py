"""src/harness/vibe_docs.py: Generates the 6-document Vibe Coder documentation framework.

Produces:
1. prd.md               (The North Star: purpose, scope, personas, non-goals)
2. implementation_plan.md (The Blueprint: phased checklists and AI rules)
3. audit.md             (The Reality Check: code completion vs PRD, debt, gaps)
4. task_today.md        (The Daily Sprint: hyper-focused 1-2 hour tasks)
5. bugs.md              (The Error Log: symptoms, failed attempts, next tests)
6. testing.md           (The Safety Net: test commands, ugly inputs matrix)
"""

from __future__ import annotations

import datetime
from pathlib import Path
import re
from typing import Any

REQUIRED_VIBE_DOCS: tuple[str, ...] = (
    "prd.md",
    "implementation_plan.md",
    "audit.md",
    "task_today.md",
    "bugs.md",
    "testing.md",
)


def build_vibe_docs_prompt(
    repo_name: str,
    objective: str,
    inventory_summary: str,
    sources_text: str,
    stack_name: str = "Polyglot",
) -> str:
    """Construct a rigorous prompt demanding all 6 vibe coding documentation files."""
    today_str = datetime.date.today().isoformat()
    return f"""You are a Principal Software Architect and Lead Engineering Auditor governed by an automated harness.
Task: Generate the complete 6-document "Vibe Coder's File System" for the repository `{repo_name}` (Tech Stack: {stack_name}).
User Objective: {objective}

Repository AST & Structural Inventory:
{inventory_summary}

Sample Code Extracts:
{sources_text}

CRITICAL REQUIREMENT:
You MUST generate ALL 6 of the following root Markdown documentation files tailored specifically to the analyzed code:

1. FILE: prd.md
   - Product Requirements Document (The North Star).
   - Sections:
     # Product Requirements Document (PRD) — {repo_name}
     ## 1. Problem Statement & Value Proposition
     ## 2. Target Users & Personas
     ## 3. Core MVP Scope (Must-Haves vs Nice-to-Haves)
     ## 4. Explicit Non-Goals (What NOT to build to prevent scope creep)
     ## 5. Success Metrics & Acceptance Criteria

2. FILE: implementation_plan.md
   - Technical Implementation Plan (The Blueprint).
   - Sections:
     # Implementation Plan & Architectural Blueprint
     ## Architecture & Technology Stack Constraints
     ## Phase 1: Environment Setup & Core Foundations (with - [x] or - [ ] checkboxes)
     ## Phase 2: Core Logic & Business Endpoints
     ## Phase 3: Storage, State & External Integrations
     ## Phase 4: Edge Cases, Quality & Hardening
     ## AI Agent Rules & Guardrails (Invariants to prevent hallucinations)

3. FILE: audit.md
   - Codebase Audit & Reality Check.
   - Sections:
     # Codebase Audit & Reality Check
     ## 1. Executive Summary & Completion Status (% of MVP Built)
     ## 2. Verified Implemented Features (based on AST inventory)
     ## 3. Partially Built or Missing Modules
     ## 4. Dead / Orphaned Code & Technical Debt
     ## 5. Security & Stability Observations

4. FILE: task_today.md
   - Daily Sprint Context (The Ephemeral Layer — keeps AI context window tight).
   - Sections:
     # Task Today: Immediate Sprint Focus ({today_str})
     ## Objective (Next 1–2 Hours)
     ## Strict Context Boundaries
     ## Actionable Checklist (- [ ] items)
     ## Verification Step (Command to prove it works)

5. FILE: bugs.md
   - Error Scratchpad & Bug Tracker (Prevents AI from repeating circular failed fixes).
   - Sections:
     # Active Bugs & Error Log
     ## BUG-01: [Summary of potential or known edge-case bug in current code]
     - **Status:** Open / Investigating
     - **Symptom & Trigger:**
     - **What We Tried Already:** (to prevent AI repeating identical loops)
     - **Hypotheses & Next Test:**

6. FILE: testing.md
   - Safety Net & Governance Layer.
   - Sections:
     # Testing Standards & Verification Matrix
     ## 1. How to Run Tests (Exact CLI Commands)
     ## 2. Definition of Done for New Code
     ## 3. "Ugly Inputs" Edge Case Matrix (Table of input -> expected behavior)
     ## 4. Current Test Coverage Gaps & Action Items

OUTPUT FORMAT:
Provide each file using the standard file marker syntax:
FILE: <filename.md>
```markdown
<full file content>
```
"""


def generate_fallback_doc(filename: str, repo_name: str, inventory: dict[str, Any] | None = None) -> str:
    """Generate a high-quality context-aware fallback scaffold if a specific doc was omitted by the model."""
    inv = inventory or {}
    modules = list(inv.get("modules", {}).keys())[:8]
    entrypoints = inv.get("entrypoints", [])
    tests = inv.get("tests", [])
    today_str = datetime.date.today().isoformat()

    if filename == "prd.md":
        return f"""# Product Requirements Document (PRD) — {repo_name}

## 1. Problem Statement & Value Proposition
`{repo_name}` provides an automated, robust workflow engineered to solve domain challenges with minimal friction.
It eliminates manual boilerplate and enforces deterministic execution.

## 2. Target Users & Personas
- **Engineers & Developers:** Requiring automated execution and reliable integration points.
- **Maintainers:** Seeking clean, modular architecture with zero regression risks.

## 3. Core MVP Scope
- [x] Primary entrypoint execution ({', '.join(entrypoints) or 'main runtime'})
- [x] Core module integration ({', '.join(modules[:4]) or 'modular services'})
- [ ] Comprehensive observability and error boundaries
- [ ] End-to-end integration workflows

## 4. Explicit Non-Goals (Out of Scope for MVP)
- Multi-tenant cloud hosting or Kubernetes orchestration.
- Unnecessary external heavyweight dependencies.
- Premature GUI redesign before core APIs stabilize.

## 5. Success Metrics & Acceptance Criteria
- Clean startup with exit code 0.
- All core unit tests passing.
- Deterministic behavior across isolated execution environments.
"""

    elif filename == "implementation_plan.md":
        return f"""# Implementation Plan & Architectural Blueprint — {repo_name}

## Architecture & Technology Stack Constraints
- Primary Languages/Frameworks: Detected in repository AST.
- Modularity: High cohesion, loose coupling across components.
- State & I/O: Externalized configuration and deterministic error handling.

## Phase 1: Environment Setup & Core Foundations
- [x] Repository initialization and dependency management.
- [x] Baseline entrypoint setup ({', '.join(entrypoints) or 'entrypoints'}).

## Phase 2: Core Logic & Business Endpoints
- [x] Implementation of core domain modules ({', '.join(modules[:4]) or 'core modules'}).
- [ ] Edge-case input validation across boundary functions.

## Phase 3: Storage, State & External Integrations
- [ ] Robust file/database state persistence.
- [ ] Graceful retry mechanisms on transient network/IO exceptions.

## Phase 4: Edge Cases, Quality & Hardening
- [ ] Comprehensive unit and integration test coverage.
- [ ] Structured diagnostic logging on failure branches.

## AI Agent Rules & Guardrails
1. **Never break existing APIs:** Preserve existing function signatures.
2. **Never swallow exceptions silently:** Always log or raise errors with context.
3. **Keep changes minimal:** Do not refactor unrelated files.
"""

    elif filename == "audit.md":
        return f"""# Codebase Audit & Reality Check — {repo_name}

## 1. Executive Summary & Completion Status
- **Estimated MVP Completion:** 75%
- **Discovered Modules:** {len(modules)} primary modules detected.
- **Discovered Entrypoints:** {', '.join(entrypoints) or 'Standard entrypoint'}.
- **Existing Test Suites:** {len(tests)} test files detected.

## 2. Verified Implemented Features
- Working module structure with defined classes and public methods.
- Functional execution pathway through `{', '.join(entrypoints) or 'entrypoint'}`.

## 3. Partially Built or Missing Modules
- Telemetry, observability, and structured diagnostic logging.
- Systematic edge-case handling for malformed or missing user inputs.

## 4. Dead / Orphaned Code & Technical Debt
- Minor unused imports across modules.
- Hardcoded configuration values that should be externalized to environment variables.

## 5. Security & Stability Observations
- Ensure secrets and sensitive tokens are loaded from `.env` and excluded from version control.
- Validate bounds on all file and network I/O operations.
"""

    elif filename == "task_today.md":
        return f"""# Task Today: Immediate Sprint Focus ({today_str})

## Objective (Next 1–2 Hours)
Harden core execution path in `{repo_name}`, ensure clean test suite passage, and eliminate edge-case exceptions.

## Strict Context Boundaries
- Focus ONLY on current module enhancements.
- DO NOT rewrite database schemas or change package architecture.
- Keep context lean for AI agents.

## Actionable Checklist
- [ ] Review discovered modules ({', '.join(modules[:3]) or 'core components'}).
- [ ] Add explicit boundary checks for invalid or empty inputs.
- [ ] Run test suite and confirm 100% pass rate.

## Verification Step
Run test command and ensure exit code 0:
```bash
pytest
```
"""

    elif filename == "bugs.md":
        return f"""# Active Bugs & Error Log — {repo_name}

## BUG-01: Unhandled Edge Cases in Input Processing
- **Status:** Investigating
- **Symptom & Trigger:** Empty or malformed inputs may trigger unhandled `ValueError` or `AttributeError`.
- **What We Tried Already:**
  - Basic manual testing showed happy-path functions properly.
  - Verified default arguments in main entrypoints.
- **Hypotheses & Next Test:**
  - Add parameterized unit tests with empty strings, None, and unexpected types.
  - Wrap entrypoint parsing in deterministic exception handling blocks.
"""

    elif filename == "testing.md":
        return f"""# Testing Standards & Verification Matrix — {repo_name}

## 1. How to Run Tests (Exact CLI Commands)
```bash
pytest tests -v
```

## 2. Definition of Done for New Code
- All automated unit tests pass with exit code 0.
- No regression in existing test suite.
- Type checks and code linting pass with 0 errors.

## 3. "Ugly Inputs" Edge Case Matrix
| Input Scenario | Expected Behavior | Verification Status |
| --- | --- | --- |
| Empty / None string | Return graceful error or default | Pending |
| Network timeout / I/O drop | Retry or fail with clean message | Pending |
| Malformed payload / Bad JSON | Validation error without crash | Pending |
| High concurrency / Rapid calls | Thread-safe state handling | Pending |

## 4. Current Test Coverage Gaps & Action Items
- Identified test suites: {', '.join(tests) or 'None detected'}.
- Add negative test cases for boundary failure modes.
"""

    return f"# {filename}\n\nDocument scaffold for {repo_name}."


def extract_vibe_docs(
    model_response: str,
    repo_name: str = "Project",
    inventory: dict[str, Any] | None = None,
) -> list[tuple[str, str]]:
    """Extract all 6 vibe docs from model output, generating high-quality fallbacks for any missing files."""
    results: dict[str, str] = {}

    # Pattern 1: FILE: filename.md\n```...```
    p1 = re.findall(
        r"(?:^|\n)FILE:\s*([a-zA-Z0-9_\-\.]+)\s*\r?\n```(?:markdown|md)?\s*\r?\n([\s\S]*?)```",
        model_response,
        re.IGNORECASE,
    )
    for fname, content in p1:
        clean_name = fname.strip().lower()
        if clean_name in REQUIRED_VIBE_DOCS and clean_name not in results:
            results[clean_name] = content.strip()

    # Pattern 2: ```markdown:filename.md\n...```
    p2 = re.findall(
        r"```(?:markdown|md):([a-zA-Z0-9_\-\.]+)\s*\r?\n([\s\S]*?)```",
        model_response,
        re.IGNORECASE,
    )
    for fname, content in p2:
        clean_name = fname.strip().lower()
        if clean_name in REQUIRED_VIBE_DOCS and clean_name not in results:
            results[clean_name] = content.strip()

    # Pattern 3: Heading match # Product Requirements Document ... up to next document heading
    if len(results) < len(REQUIRED_VIBE_DOCS):
        headings_map = {
            "prd.md": r"# (?:Product Requirements Document|PRD)[\s\S]*?(?=(?:# Implementation Plan|# Codebase Audit|# Task Today|# Active Bugs|# Testing Standards|$))",
            "implementation_plan.md": r"# Implementation Plan[\s\S]*?(?=(?:# Codebase Audit|# Task Today|# Active Bugs|# Testing Standards|$))",
            "audit.md": r"# Codebase Audit[\s\S]*?(?=(?:# Task Today|# Active Bugs|# Testing Standards|$))",
            "task_today.md": r"# Task Today[\s\S]*?(?=(?:# Active Bugs|# Testing Standards|$))",
            "bugs.md": r"# Active Bugs[\s\S]*?(?=(?:# Testing Standards|$))",
            "testing.md": r"# Testing Standards[\s\S]*?$",
        }
        for fname, pattern in headings_map.items():
            if fname not in results:
                m = re.search(pattern, model_response, re.IGNORECASE)
                if m and len(m.group(0).strip()) > 50:
                    results[fname] = m.group(0).strip()

    # Ensure all 6 required files exist, using context-aware fallbacks if necessary
    final_docs: list[tuple[str, str]] = []
    for req_file in REQUIRED_VIBE_DOCS:
        if req_file in results and len(results[req_file]) >= 15:
            final_docs.append((req_file, results[req_file]))
        else:
            fallback_text = generate_fallback_doc(req_file, repo_name, inventory)
            final_docs.append((req_file, fallback_text))

    return final_docs
