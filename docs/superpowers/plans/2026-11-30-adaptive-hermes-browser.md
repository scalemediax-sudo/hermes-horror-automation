# Adaptive Hermes Browser Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Native execution is recommended here because the controller, queue and MCP interfaces are tightly coupled.

**Goal:** Give Hermes flexible story planning and verified, reusable browser operations without duplicate submissions, rigid duration templates or per-shot permission loops.

**Architecture:** Keep AI responsible for creative planning and interpretation of unfamiliar screens. A Python controller owns routine browser operations, evidence-backed outcomes, bounded recovery and queue reconciliation through the existing selected-profile Playwright MCP connection. Demonstrations become sanitized, versioned operating examples rather than model weight training.

**Tech Stack:** Existing Python 3.11–3.13 runtime, standard-library unittest/asyncio/dataclasses, pinned Hermes and Playwright MCP, existing visual compiler and submission queue. No new media APIs or model downloads.

**Spec:** `docs/superpowers/specs/2026-11-30-adaptive-hermes-browser-design.md` (approved).

## Global Constraints

- Preserve creative judgment rather than replaying identical videos or fixed coordinates.
- Duration is a target, not a fixed word-count approval gate.
- No per-shot approvals or word-count reviews.
- No replacement browser profile, cookie export, new media API or credential storage mechanism.
- Never blindly click again.
- Browser screenshots are diagnostic evidence only, not silent substitutes for generated reference assets.
- Keep secrets in environment variables and exclude private browser data from examples.
- Telegram remains quiet except required choices, completed-stage updates, delivery and actionable errors.
- No live generation, gateway restart, deployment or push during implementation verification. Existing user instruction reserves installation testing to the user. Obtain separate bounded walkthrough scope/credit allowance later.
- Preserve unrelated dirty `studio/core.py`, `studio/editor.py` and existing untracked `tests/`. Use a clean isolated worktree for execution; copy only these approved design/plan documents there. New offline checks live in `verification/adaptive/`.

## Review Focus

1. A tool times out after actually submitting: reconcile before any second activation (Tasks 2–3).
2. Same label exists in two dialogs or an update changes the layout: return ambiguous rather than click the first match (Task 2).
3. Two controller invocations or a restart overlap: serialize reservations and retain unknown outcomes (Task 3).
4. A body-part reference or offscreen speaker is mistaken for an additional visible person: preserve explicit visibility and reference type (Task 1).
5. Download returns valid PNG of the wrong asset, or installed instructions drift: block registration/adoption until evidence agrees (Tasks 4–5).

## Files and responsibilities

- `prompts/writer.md`, `prompts/shots.md`: adaptive creative instructions, supplied-script preservation and physical continuity.
- `runtime/plan_checks.py`: deterministic structural checks plus a structured semantic-review report; never invent semantic observations.
- `runtime/browser_operations.py`: operation contracts, fresh observations, bounded activation and evidence verification.
- `runtime/flow_operations.py`: Flow-specific targets and result interpretation; isolate changeable UI mappings.
- `runtime/operation_store.py`: atomic journal, interprocess lock and derived checkpoint.
- `runtime/flow_controller.py`: queue dispatch, reconciliation and tool-call loop.
- `runtime/mcp_controller_bridge.py`, `runtime/patches.py`, `runtime/gateway_runtime.py`: register the controller as one Hermes tool using the already configured MCP session.
- `runtime/asset_evidence.py`: original-download evidence tied to prompt, references and visual inspection.
- `runtime/operating_examples.py`: sanitized demonstrations and versioned example imports.
- `runtime/manage.py`, `runtime/apply_recovery.py`: installed/source instruction fingerprints without automatic restart or overwrite.
- `skills/horror-studio/SKILL.md`, relevant `docs/`: concise stage routing and truthful rollout instructions.
- `verification/adaptive/test_*.py`: offline contracts and sanitized fake MCP fixtures; no credentials, media or active project data.

All new runtime interfaces return JSON-serializable dictionaries. Use explicit schema version `adaptive.v1`. Existing plans and original prompt files remain compatible and byte-preserved.

### Task 1: Adaptive planning checks and revision instructions

**Files:** Create `runtime/plan_checks.py`, `verification/adaptive/test_plan_checks.py`; modify `prompts/writer.md`, `prompts/shots.md`.

**Interfaces:** `check_plan(plan: dict, semantic_review: dict | None = None) -> dict` returns `{schema, structural_errors, review_required, semantic_issues, ready}`. A semantic review binds to `studio.core.plan_hash(plan)` and records each scene's line/action agreement, pre-action opening, ending-to-next-opening continuity, visible reference coverage and prop custody. Missing review is pending, not passed. It is internal quality review, never an extra user approval.

- [ ] Write failing `test_durations_do_not_impose_cast_or_word_counts`: valid 30/60/120-second fixtures with different shot/cast counts have no duration-count errors. Add `test_hand_reference_is_not_full_person`, `test_offscreen_speaker_need_not_be_visible`, `test_review_missing_or_wrong_hash_is_pending`, and `test_pickup_already_held_is_flagged_by_review` with explicit review fixtures. Assert a structural missing visible reference blocks readiness.
- [ ] Run `python -m unittest discover -s verification/adaptive -p test_plan_checks.py -v`; confirm the new import fails before implementation.
- [ ] Implement `check_plan`; reuse existing validation without changing its schema. Update writing instructions: natural Hindi pacing, minimal useful cast, reused locations, one physical beat per shot; AI supplies semantic observations and repairs directions before rechecking. Approved script changes invalidate approval rather than silently pass.
- [ ] Repeat the same command; all cases pass. Include a supplied-script fixture and assert the complete original `{scene,speaker,text}` rows survive unchanged.
- [ ] Commit only this task's files.

### Task 2: Verified browser operations and layout adaptation

**Files:** Create `runtime/browser_operations.py`, `runtime/flow_operations.py`, `verification/adaptive/test_browser_operations.py`.

**Interfaces:** `BrowserPort.call(name: str, arguments: dict) -> dict` is async. `execute_operation(port: BrowserPort, request: dict) -> dict` is async and returns `{schema, operation_id, status, evidence, blocker}`; status is `confirmed|unknown|blocked|failed`. Requests identify `create_project|select_ingredient|submit_image|inspect_job|download_original`, intended project/asset, exact compiled prompt/dependencies, and observed context. Flow adapters expose `observe(port, request) -> dict`, `prepare(port, request) -> dict`, `verify(port, request, before) -> dict`, all async; observations include fresh snapshot IDs, candidate controls, visibility, project identity and job/card identities.

- [ ] Write failing fake-port tests: fresh snapshot target used after rerender; two matching controls yield blocked/no click; hidden window yields blocked/no input; locator timeout followed by an accepted job yields confirmed/no fallback; timeout with no job and uncertain result yields unknown/no fallback; explicit evidence of non-submission permits one screenshot-grounded mouse activation. Screenshot-derived coordinates must match the current viewport/observation ID and pass read-only enabled/unobstructed hit testing.
- [ ] Run `python -m unittest discover -s verification/adaptive -p test_browser_operations.py -v`; confirm failure.
- [ ] Implement operation execution with one normal activation and at most one verified fallback; total recovery deadline 45 seconds, configurable with an upper bound of 120. Reuse visibility checks. Actual new project ID/job receipt/download completion is required for confirmation; HTTP 200 or click return alone is insufficient. Adapter unknown layouts return a sanitized observation for AI interpretation, not guessed selectors. Preparation may enter text/select references but cannot submit generation.
- [ ] Repeat tests; assert stale coordinates and native CSS containing `:has-text()` never reach input/evaluate calls. A proposed AI mapping is scoped to current observation and cannot become a reusable mapping until verified.
- [ ] Commit only this task's files.

### Task 3: Durable queue controller and Hermes tool integration

**Files:** Create `runtime/operation_store.py`, `runtime/flow_controller.py`, `runtime/mcp_controller_bridge.py`, `verification/adaptive/test_flow_controller.py`; modify `runtime/submission_queue.py`, `runtime/patches.py`, `runtime/gateway_runtime.py`.

**Interfaces:** `advance(project: str, port: BrowserPort, now: float | None = None) -> dict` is async and returns `{schema, state, next_wake_seconds, evidence, blocker}`; states `progress|waiting|needs_observation|blocked|complete`. `reconcile(project: str, observations: dict) -> dict` records only evidence-backed transitions. `operation_store.lock(project: Path)` is a context manager using an OS-held interprocess lock; no stale sentinel unlocking by timeout. Store atomic JSON replacements and append sanitized operation events. `mcp_controller_bridge.register(source_root: Path) -> dict` installs an idempotent pinned-Hermes tool registration for `horror_flow_advance(project: str)` whose handler wraps the existing MCP session as BrowserPort; never create a second transport/profile.

- [ ] Inspect pinned Hermes tool registration/discovery source before writing the bridge. Write failing tests around a fake registry and fake port: dispatch works through the registered handler, patching twice registers once, absent browser tools report a specific blocker. No actual gateway is launched.
- [ ] Write failing controller tests: accepted independent images submit after five-second spacing without completion waits; required references defer dependent scenes; missing attachment evidence blocks reservation; restart after a timed-out submission reconciles without duplicate; overlapping calls cannot reserve twice; unknown jobs block only safe submission paths; checkpoint is regenerated from the ledger. Existing three-job default remains a configurable local cap of 1–3, with observed lower provider capacity respected.
- [ ] Run `python -m unittest discover -s verification/adaptive -p test_flow_controller.py -v`; confirm failure.
- [ ] Implement the interfaces. Reuse `submission_queue.run` transitions and compiled packets, preserving older ledgers. Represent unknown submissions through existing `submitting` plus explicit outcome evidence rather than silently freeing the slot. Require UI-observed exact attachment IDs and prompt before reserve/submit. Controller owns short waits; return `waiting` for long generation polls so the agent can yield rather than spam tool calls. Distinguish server throttling and accepted generation.
- [ ] Run the task tests and Task 2 tests. Assert no production network activity, profile launch, shell execution or Telegram sends occur in fake tests. Verify bridge failure leaves existing raw browser tools available for diagnosis and does not claim controller availability in health.
- [ ] Commit only this task's files.

### Task 4: Original asset evidence and source/runtime drift

**Files:** Create `runtime/asset_evidence.py`, `verification/adaptive/test_asset_evidence.py`; modify `studio/cli.py`, `runtime/manage.py`, `runtime/apply_recovery.py`.

**Interfaces:** `verify_asset(file: Path, expected: dict, observed: dict) -> dict` returns `{ready, errors, sha256, provenance}`. Expected contains asset ID, prompt hash and dependency hashes. Observed binds provider project/media ID, original-download action result, decoded dimensions and an explicit visual-inspection result to the file digest. `instruction_status(source: Path, installed: Path) -> dict` returns digests and `matching|drifted|missing`. No semantic match is inferred from file type or dimensions alone.

- [ ] Write failing tests: HTML rejected; screenshot provenance rejected even with correct dimensions; valid wrong-character PNG rejected by mismatched inspection identity; changing downloaded bytes invalidates inspection; missing review remains pending; source/installed drift reported without overwriting either file. Use generated tiny fixture PNGs, not private media.
- [ ] Run `python -m unittest discover -s verification/adaptive -p test_asset_evidence.py -v`; confirm failure.
- [ ] Implement evidence checks, combining existing `runtime/media_files.py` and existing image probe. Controller imports require this evidence; legacy manual asset imports remain compatible but report provenance as unverified rather than becoming a demonstration reference. Installation writes a source-version manifest; drift detection warns locally and requires explicit apply/update through existing installation commands, not self-editing skills.
- [ ] Repeat tests; verify evidence omits authenticated URLs, tokens and browser account data. No downloaded original or screenshot is committed.
- [ ] Commit only this task's files.

### Task 5: Operating examples, skill routing and offline acceptance

**Files:** Create `runtime/operating_examples.py`, `docs/adaptive-browser.md`, `verification/adaptive/test_operating_examples.py`; modify `skills/horror-studio/SKILL.md`, `docs/failure-recovery.md`, `docs/batch-submission.md`, `docs/verification.md`.

**Interfaces:** `record_example(events: list[dict], metadata: dict) -> dict` exports an allowlisted `adaptive.v1` example with operation, sanitized precondition/action/result, browser-tool/runtime version, and outcome. `validate_example(example: dict) -> list[str]` checks completeness/privacy. Store future live examples in `prompts/operating-examples/` only after deliberate review; synthetic examples must be labeled synthetic and never count as demonstrated success.

- [ ] Write failing tests: allowlisted fields preserve recovery evidence; tokens, signed URLs, cookies, local username paths and arbitrary page bodies cannot leak; unsuccessful click cannot become successful example; UI mapping version mismatch forces fresh inspection. Run `python -m unittest discover -s verification/adaptive -p test_operating_examples.py -v` and confirm failure.
- [ ] Implement export/validation. Route the skill through internal plan checks then `horror_flow_advance`; AI supplies creative plan/semantic review, performs requested observation or proposes a bounded mapping on unfamiliar UI, and never fabricates accepted outcomes. Preserve current two creative checkpoints, quiet Telegram and provider order. Document differences between fixtures, user-tested installation and real observed production.
- [ ] Run `python -m unittest discover -s verification/adaptive -v` and `git diff --check`. Self-review against every spec section. Do not run unrelated untracked tests or broaden checks without a failure/new concern.
- [ ] Conduct planning-only assessment with fresh 30/60/120-second titles and a supplied script. Save output and honest findings under ignored `.local/adaptive-evaluation/`; mark model-reviewed versus deterministic checks. No media generation. If configured model access is unavailable, report that assessment pending rather than fake it or read secrets into chat.
- [ ] Commit only these changes. Present local code paths, verification results and limitations; do not deploy or push automatically.

### Deferred bounded demonstration (not part of offline execution)

- [ ] Ask for the title/scope and maximum generation spend only when ready to demonstrate. Keep the user's existing browser/profile, obtain required browser consent normally, and use a separate provider project.
- [ ] Demonstrate character reference, empty background, one composed opening with actual saved ingredients, accepted submission and original download. Reconcile a naturally occurring interrupted state if observed; label untested recovery paths untested.
- [ ] Compare action/tool latency separately from model and provider generation time. Export sanitized evidence with Task 5, review it, then deliberately adopt it as a versioned example. Do not claim all durations/layouts are verified from one demonstration.

## Execution handoff

Read the approved spec and this plan together. Recommend native execution in an isolated worktree; the controller tasks share interfaces and existing source patches. Start only after the user's plan review/execution choice. Offline verification does not override the separate live-demo prerequisites. Stage explicit file lists and never `git add .` around the user's unrelated work.
