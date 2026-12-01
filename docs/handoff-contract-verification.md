# Planner/browser handoff verification

The observed failures were at two local boundaries: a bare project folder ID was interpreted as a workspace-root path by the controller, and Flow's rendered paragraph spacing failed an exact source-prompt comparison.

## Repair

`studio.handoff.resolve_project_path` is the single project resolver used through `studio.core.project`. CLI, queue, prompt compiler, notifications and controller helpers no longer prepend competing roots. It accepts a saved folder name, project-relative folder/plan, workspace-relative folder/plan and absolute folder/plan. A selection outside the configured projects root or without an existing plan is rejected. Lifecycle fencing still rejects inactive projects after resolution.

`studio.handoff.editor_text_matches` collapses ASCII whitespace and NBSP for comparison only. It does not change stored scripts, prompts, compiled packet hashes or provenance. Character changes, order, punctuation, case and Hindi differences remain mismatches. Controller preparation, raw Generate gating and observed job-text correlation use the same function. Job/packet digests remain exact.

Preparation skips filling an already equivalent composer with correct reference IDs. Otherwise it fills the original prompt once and verifies readback before activating anything. Missing editor, changed wording and changed references return controlled specific error codes; unknown outcomes after input still require reconciliation.

## Evidence

Regression tests first reproduced the bare-project resolution failure, spacing rejection, redundant fill, job-text disagreement and generic error reporting. The repair passed these through public controller/queue/compiler and raw guard entry points.

Read-only live verification captured the existing selected-profile Flow editor: compiled length 1,394; rendered length 1,402. Old exact comparison was false; the implemented shared comparison was true. The compiled file digest stayed unchanged. No editor fills, Generate clicks, paid requests, ledger resets or media downloads were performed for this live check.

The live check proves this formatting boundary only. It does not prove that provider job/ingredient DOM identity mappings work or that a new full production run completed. Existing failed/unknown provider work remains preserved for reconciliation.

Final offline verification: 145 checks pass, including Windows path casing, inactive compile/notification fences, resolved plan-file identity and safe invalid-selection errors. One independent whole-branch review was followed by a RED/GREEN fix pass for its findings.
