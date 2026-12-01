# Unified handoff implementation plan

> **For agentic workers:** Use executing-plans inline. One fresh whole-branch review at the end.

**Goal:** Repair confirmed project-reference and editor-formatting mismatches at their shared boundaries.
**Architecture:** Small pure `studio/handoff.py` contract, consumed by existing tools; retain existing lifecycle and submission ledgers.
**Tech Stack:** Python, unittest, existing Playwright MCP connection.
**Spec:** `docs/superpowers/specs/2026-12-01-handoff-design.md`

## Global Constraints
No paid generation or project-state mutation during live verification. No fallback profiles or replacement provider. Locked source prompts and hashes remain unchanged. Preserve lifecycle and unknown-job protections.

## Review Focus
- Windows project aliases, traversal/symlinks and inactive projects.
- Hindi characters, punctuation, word order and negative instructions must still fail if edited.
- Controller, raw guard and job correlation must use the same equivalence rule.
- Missing/ambiguous editor text must not be treated as an empty matching prompt.
- Safe precondition errors must stay distinct from unknown-after-input outcomes.

### Task 1: Shared project identity and actionable resolution errors

**Files:** create `studio/handoff.py`, `verification/adaptive/test_handoff_contract.py`; modify `studio/core.py`, `studio/cli.py`, `runtime/flow_controller.py`, `runtime/submission_queue.py`, `runtime/visual_prompts.py`, `runtime/notifications.py`, `runtime/mcp_controller_bridge.py`.
**Interfaces:** produces `resolve_project_path(project, *, root, projects) -> Path` and `HandoffError(code)`; all public project entry points consume `core.project(project)`.

- [ ] Write regression tests for bare slug, relative/absolute folder/plan aliases; missing and escaped paths; inactive project fencing; controller error code.
- [ ] Run `python -m unittest verification.adaptive.test_handoff_contract -v`. Expected: bare slug/path cases fail before implementation.
- [ ] Implement resolver and route entry points through it. Controlled HandoffError messages only; retain masking of unrelated exceptions.
- [ ] Run the focused tests and full offline suite. Expected: PASS.
- [ ] Commit Task 1 code and tests; ledger results.

### Task 2: Editor wording equivalence and idempotent preparation

**Files:** extend `studio/handoff.py`, `verification/adaptive/test_handoff_contract.py`; modify `runtime/flow_operations.py`, `runtime/production_guard.py`, `runtime/browser_operations.py`, skill/docs.
**Interfaces:** consumes Task 1 error type; produces `editor_text_matches(expected, observed) -> bool`. Raw gate, context validation and observed job correlation consume it, without changing stored prompt digests.

- [ ] Add tests reproducing 1 versus 5 paragraph breaks, NBSP/CRLF, text changes, missing text, exact digest mismatch, already-matching composer and one-fill verification through existing operations/guard.
- [ ] Run focused tests. Expected: current exact comparisons and repeated-fill cases FAIL.
- [ ] Implement one equivalence rule, skip redundant fill, and precise safe precondition errors. No fuzzy matching or source rewriting.
- [ ] Run focused and full suite with pinned handler integration and installed Hermes Python. Expected: PASS.
- [ ] Read current live Flow editor through the saved profile without typing/clicking Generate; compare with compiled prompt. Expected: formatting-only mismatch accepted, unchanged source hashes.
- [ ] Commit Task 2 changes; ledger results. Fresh final review, one RED/GREEN fix pass for Important findings if any. Publish and update only the idle test install under existing authorization, preserving user files.
