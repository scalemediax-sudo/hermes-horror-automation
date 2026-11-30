# Adaptive Hermes production and browser operation

Status: approved by the user in chat on 2026-11-30. Implementation planning may proceed; live production remains subject to the bounded demonstration prerequisites below.

## Intent

Make the existing Telegram horror workflow reliable across different scripts, durations and website layouts. Codex demonstrates the original manual production method; observations become reusable browser routines and examples. This is operational teaching, not model weight training. Preserve creative judgment rather than replaying identical videos or fixed coordinates.

## Approaches

1. Improve instructions only: inexpensive, but the model still interprets and executes every low-level action and can repeat mistakes.
2. Demonstrated browser routines with an adaptive AI planner: AI writes and revises stories, while routines perform observed, verified browser operations. AI handles unfamiliar states through bounded recovery. Recommended by Codex; user delegated selection to Codex.
3. Fixed recordings or coordinates: quick for one screen, fragile after layout changes and unsuitable for different stories. Rejected.

## Creative planning

Use the original files under prompts/original, the current visual prompt compiler, and the established character -> empty background -> composed scene opening workflow. AI chooses cast size, locations, shot count and pacing from story needs and requested duration. Duration is a target, not a fixed word-count approval gate. A supplied script remains intact; infer estimated duration without asking the user to rewrite it to satisfy a count.

Each scene has narration/dialogue and speakers, reference IDs, an opening pose, subsequent visible action, camera direction, ending state and sound cues. Validate physical continuity, prop custody, reference coverage and agreement with the Hindi line. Repair directions without silently rewriting an approved script. A pickup starts with the object available to pick up. Do not add characters simply because duration increases. Reuse rooms, props and references when the story permits.

Example durations of 30, 60 and 120 seconds exercise different plans; they are not three hard-coded templates. Existing user choices remain: own script versus scratch; scratch asks duration and offers two scripts; scene-only gallery permits regeneration or Continue. No per-shot approvals or word-count reviews.

## Browser operation

Build on the existing Python runtime, selected browser/profile, Playwright MCP, visibility checks, submission queue and compiler. No replacement browser profile, cookie export, new media API or credential storage mechanism.

Each operation describes a goal, prerequisites, fresh target discovery, action, success evidence, timeout and recovery. Examples: create project, select a saved ingredient, submit generation, inspect output and download original. Identify controls from their current labels and context, not stored accessibility references or permanent coordinates. Reacquire references after page changes. Use screenshot-grounded mouse interaction when ordinary clicks fail, after verifying the window is visible and the target unobstructed. Do not disable security checks or equate a JavaScript click with success.

Classify failure as browser connection, hidden window, stale target, changed layout, rejected submission, pending generation or failed download. Recover within a bounded budget; never silently switch providers. Existing browser consent and sign-in steps still require the owner where unavoidable.

Website updates trigger inspection of current controls and observable results. AI may propose a new mapping, but reusable mappings must be verified before adoption. Never modify installed instructions automatically to bypass a failure. Version the installed skill and report source/runtime drift.

## Submission and state

Separate submitted jobs from completed images. After observable acceptance, allow the next eligible prompt with a minimum five-second spacing; do not wait for the previous image to finish unless it is a required reference dependency. Current queue limits are configurable local safeguards, not claimed provider limits. Respect actual throttling.

Before retrying an uncertain submission, reconcile the current project jobs/assets. Never blindly click again. If acceptance cannot be established, mark it unknown and stop duplicate submission of that asset. Resume by reconciling durable state with the provider UI. The job ledger owns status; checkpoints are derived summaries, not competing records.

Register actual downloaded source images, verifying decode, expected dimensions when available, and visual agreement with the requested asset. Browser screenshots are diagnostic evidence only, not silent substitutes for generated reference assets. Bind images to the exact prompt and dependency versions used.

## Demonstration and evidence

First run a bounded Codex walkthrough in the user's chosen existing Chrome profile. Before starting, establish the demonstration title, scope and generation-credit allowance; this design does not spend credits. Record sanitized preconditions, action choice, visible result and recovery outcome. Include normal submission, ingredients, original download and interrupted/resumed operation where safely available. Do not manufacture failures or results.

Successful demonstrations become versioned operating examples. Failed attempts become classified regression cases, not instructions to repeat. Examples supplement executable contracts; the model is not expected to memorize every click.

## Verification and rollout

Do not test against the user's active production project, restart their gateway, deploy, or push without the corresponding implementation scope. Historical instruction was to let the user test their installation; implementation planning must preserve that until the user explicitly authorizes a bounded live demonstration.

Use recorded browser fixtures for stale targets, hidden windows, layout changes, uncertain submissions, delayed jobs and authenticated downloads. Fixtures test control logic without generating media. Planning-only evaluation covers 30/60/120-second stories plus a supplied script; judge consistency and coverage, not exact wording across creative runs.

A later authorized live walkthrough verifies real provider behavior and measures action latency separately from model thinking and generation time. Report observed success rate, duplicate count and recovery outcomes; do not claim perfect reliability or infer provider success from HTTP 200 alone.

## Constraints, anti-goals and builder decisions

Keep secrets in environment variables and exclude private browser data from examples. Telegram remains quiet except required choices, completed-stage updates, delivery and actionable errors. Leave media generation providers, narration and editing behavior intact. No model training service, fixed cast/shot counts, rigid duration word gates, unattended consent bypass or promise of zero errors.

Builder chooses internal module boundaries, evidence schema and bounded retry defaults, documenting them. All external action adapters must expose accepted/unknown/failed separately and make state reconciliation possible. Implementation follows only after approval of this design and a written plan.
