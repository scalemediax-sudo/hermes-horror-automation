# Adaptive planning and browser controller

Normal browser-element input is background-capable at the application-routing level: it no longer brings the controlled tab forward or rejects an unfocused document. See `docs/background-browser-diagnosis.md` for the reproduced cause, regression results and pending live verification. Coordinate/global-keyboard recovery still needs foreground focus and never activates it automatically. The earlier blanket hidden-window block in this document applies only to that recovery, not normal page-scoped actions.

Current image policy: no agent visual-quality inspection/zoom after generation. Generate character references and empty backgrounds in dependency waves, submit independent eligible requests at least five seconds apart after acceptance, collect technical original-file/job evidence, then compose all scene openings. Send only the complete scene images in Telegram; the owner chooses Continue or Regenerate scene numbers. Appearance is decided there. This overrides historical visual-inspection requirements in this document; script planning checks and video-take reviews remain separate.

A three-request Codex walkthrough has since completed; see `docs/demonstrated-flow-workflow.md` for exactly what was observed. It demonstrated the manual operating sequence and original downloads, not live execution by this controller. Current tile metadata differs from the initial controller assumptions, so automatic identity extraction still needs adjustment and verification before claiming end-to-end compatibility.

The reviewed implementation also exposes `horror_browser_operation(project, request)` through the same MCP session. Request operations are `create_project`, `select_ingredient`, `inspect_job`, or `download_original`; generation remains reserved through advance. Supply `asset_id` for an existing job/reference and an observed `ingredient_label` for selection. Optional mappings contain only a current `observation_id` and exact button `label`. Helper intents and sanitized attempt events are persisted before activation; unresolved helper actions must be inspected rather than repeated. Successful creation binds its observed project automatically. Successful downloads require the selected media identity, a real MCP download-finish event and an existing valid image file. Relative/unresolved output paths remain unconfirmed.

The bound browser-context.json may include `revision` (default 1). After an evidence-backed regeneration revision is opened within the existing budget, persist that active revision there; controller, checkpoint, asset imports and standalone queue commands then use it. Provider failures are recorded as failures; missing assets never count as completion. Collection rotates fairly through pending jobs. Unknown statuses require inspection instead of indefinite waiting.

This version is verified with offline fixtures. It is **not yet a completed live Codex demonstration**, a trained model or proof that today's Flow layout exposes all expected labels/IDs. Do not advertise fresh-install production reliability from these checks.

## Creative planning

AI chooses the cast, locations, shot count and pacing for each story. Read the existing writer/shots prompts and byte-preserved originals. Duration is creative direction, not a word quota or character count. Preserve approved script rows; review and repair physical directions internally. Save `semantic-review.json` beside plan.json using the schema in `prompts/shots.md`. `python -m runtime.plan_checks --project PROJECT/plan.json --review PROJECT/semantic-review.json` validates structure and freshness. AI is responsible for the truth of its semantic observations.

## Entry point

After an explicit source update and idle restart, gateway startup registers `horror_flow_advance(project)` in `mcp-playwright`, using the existing configured MCP session. No new browser/transport is started. Runtime health reports actual registration and source/installed skill hashes. Drift requires the existing explicit apply/update procedure, not automatic instruction rewriting or gateway restart.

Create a separate Flow project through the selected browser and bind its observed opaque ID in `projects/PROJECT/browser-context.json`: `{"project_id":"observed-project-id","max_pending":3}`. Never adopt another open project silently. `max_pending` is a local safeguard from 1 to 3, not a provider entitlement; reduce it to any actually observed lower UI limit.

The controller consumes the existing approved plan, semantic review, current compiled prompts and queue. Independent accepted submissions are spaced at least five seconds apart; image completion is not required before the next independent submission. Character/background dependency waves remain. Scene reference attachments must contain actual saved ingredient IDs; plain @tag text is insufficient.

Return states: `progress`, `waiting` with next_wake_seconds, `needs_observation`, `blocked`, `complete`. Honor waits silently. Missing attachments/mappings/download evidence are internal agent work, not per-shot permission questions. `complete` means image queue complete, not final delivery.

## Browser routines and recovery

`runtime.browser_operations.execute_operation(port,request)` supports create_project, select_ingredient, submit_image, inspect_job and download_original. All normal generation goes through the controller so reservation precedes input. Adapter mappings presently use current accessible labels and explicit DOM job/media/ingredient IDs when available; compatibility must be checked in the real walkthrough. Missing IDs are not invented.

Fresh observations replace stale refs. Ambiguous controls, hidden windows, changed prompt/ingredients or wrong projects block input. After a timed-out click, inspect for acceptance first. A single mouse fallback requires structured proof of no input, unchanged jobs, a fresh screenshot, current viewport bounds and enabled/unobstructed hit testing. Ordinary ambiguous timeouts do not authorize another activation. Stored coordinates, executable mappings and forced clicks are rejected. A changed label mapping must be bound to the current observation and verified before reuse.

Download clicks remain unknown until a real original file is obtained and technically checked; click success is not download success. A missing download-event notification also does not prove failure. Follow `docs/download-recovery.md`: capture the explicit download directory before the normal original-download menu action, then reconcile changed stable image files. A candidate is not provider identity evidence and cannot bypass the existing import checks. Screenshots are diagnostics, not substitute assets. Use the authenticated browser's original Download/Save image action, never copied cookies or unauthenticated curl.

## Asset evidence

Controller assets require `studio.cli asset ... --evidence FILE.json`. Required evidence:

```json
{
  "provider_project_id":"observed-project-id", "submission_receipt":"observed-job-id", "provider_media_id":"observed-media-id",
  "prompt_sha256":"SHA256_OF_COMPILED_IMAGE_PACKET", "dependencies":{"BG-01-ROOM":"SHA256_OF_BACKGROUND_FILE"},
  "dimensions":[1376,768], "download":{"method":"browser-original","confirmed":true},
  "file_sha256":"SHA256_OF_DOWNLOADED_FILE", "asset_id":"opening-001"
}
```

Prompt hash is `studio.core.plan_hash(compiled['images'][asset_id])`. Dependencies use local reference IDs and file hashes. Evidence is a technical file/job attestation, not visual-quality inspection or automatic image recognition. File decoding, original dimensions, hashes and identity must agree. Use ordinary project URLs as legacy source-url values, not signed media URLs. Legacy imports remain unverified and cannot become controller references without evidence. Register the original, then complete its existing queue item.

## State, demonstrations and limits

The OS project lock serializes controller and standalone queue updates. The queue ledger owns status; checkpoint.json is derived. Unknown jobs stay reserved on restart. Do not submit manual jobs in a bound project while a controller operation is pending; concurrent manual jobs invalidate simple before/after matching and require identity inspection.

`runtime.operating_examples.record_example` exports only enumerated operation, precondition, action, result, recovery and version fields. Arbitrary page bodies, paths, tokens, cookies and signed URLs are excluded. Synthetic examples are labeled synthetic; UI version changes require fresh observations. Later reviewed real examples belong in `prompts/operating-examples/`; none are claimed today.

Before a real demonstration, establish title, scope and maximum generation-credit allowance. In a separate project demonstrate a character, empty background, composed opening with actual ingredients, accepted generation and original download. Record actual successes and naturally occurring failures; do not fabricate a recovery demonstration. Measure action latency separately from model thinking and provider time. No live generation, restart, deployment or push is part of offline verification.
