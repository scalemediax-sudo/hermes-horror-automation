# Submit now, collect later

No per-image visual-quality review or zoom. Collect technical original downloads and reference bindings only. After all composed scene images exist, send the numbered scene-only Telegram gallery for Continue / Regenerate selected scenes. Characters/backgrounds remain internal inputs. Independent prompts use minimum five-second spacing after observed acceptance, subject to real capacity; reference dependencies still have to complete before composing scenes.

With the adaptive controller installed, use `horror_flow_advance(project)` for routine dispatch. It owns reservation, observed acceptance, short spacing and reconciliation. Follow `docs/adaptive-browser.md`; retain the raw queue commands below for inspection and evidence-backed completion, not duplicate manual submissions.

Do not wait for each image to finish before submitting the next independent prompt. The target cadence is **one submission at least five seconds after the previous accepted submission**, with up to three generation-in-flight jobs by default. Completed outputs with observed media IDs no longer occupy generation slots, even before download. Five seconds is spacing, not a claim that generation finishes in five seconds. Browser actions/model latency may make the actual interval longer. A disabled submit control, provider queue limit, rate-limit notice or unknown submission state takes precedence; never force or bypass it.

## Dependency waves and consistency

1. Compile original-style prompts with `runtime/visual_prompts.py --project PLAN`. Submit the character-reference wave first, then the empty-background wave, then scene openings as in the original manual workflow. Independent jobs within each wave do not wait for each other to complete. Inspect/reference-register each completed result before the next dependency wave.
2. Scene openings become eligible after the character and background waves are ready. Keep the same chosen character identity, clothing and room geometry across scenes. The queue's `next` response includes the exact compiled work packet and tells whether to submit rather than wait for completion.
3. In Flow's actual reference/ingredient picker, attach or select the saved matching background and character images. When the UI supports character tags, select the real saved character/ingredient entry from its menu. Verify the resolved tag/chip/attachment before submit. Typing an `@name`, CHAR ID or describing the character in text alone does not prove it is attached. Do not depend on tags persisting after the previous submit: inspect the current composer and remove stale/wrong references.
4. Fill the next eligible image prompt and submit normally. Confirm an actual distinct job/card ID promptly without waiting for completion. Record it immediately, wait about five seconds, and submit the next ready prompt. If acceptance is unclear, stop submissions and reconcile; do not press Generate again.
5. At the generation-in-flight limit, observe pending jobs to identify completed outputs and free generation capacity, then refill with remaining eligible prompts. Do not download yet. After every prompt in the current wave is submitted and all output identities are observed, queue `collection_allowed` becomes true. Only then call `horror_download_asset` for each original, one at a time. Completion order is not scene order. Avoid repeated per-job waits/screenshots and do not send Telegram messages for individual submissions.
6. Once every complete scene opening has been downloaded/registered, send the existing scene-only gallery once, without agent appearance review. The user's Continue still gates video generation.

## Local submission ledger

Use the runtime Python, from the repository:

```text
python runtime/submission_queue.py status --project projects/PROJECT/plan.json
python runtime/submission_queue.py next --project projects/PROJECT/plan.json
python runtime/submission_queue.py reserve --project projects/PROJECT/plan.json --asset CHAR-01-NAME
# Submit through Flow, observe its real distinct job/card ID, then:
python runtime/submission_queue.py accepted --project projects/PROJECT/plan.json --asset CHAR-01-NAME --receipt ACTUAL_JOB_ID
# After the whole wave is generated and collection_allowed is true:
# Call registered tool horror_download_asset(project, asset_id).
# The controlled tool owns registration and queue completion; do not patch records
# or run direct asset/complete CLI commands from the production agent.
```

`reserve` precedes the browser click and records an unconfirmed submission plus the exact reference-file hashes. `accepted` records a real observed queue receipt and starts the five-second spacing timer. Do not fabricate receipts to unlock the next job. A reserve left unconfirmed after a crash is intentional: reconcile the UI first, and record acceptance only if evidenced. If explicit rejection/failure is confirmed, use `failed --asset ID --evidence "Actual observed failure"` with the same project/revision; this archives the record without erasing it. A completed result invalidated by changed references may also be archived as failed, after confirming the job has finished. A timeout, missing output or uncertain status is NOT evidence of failure and must not be archived just to unlock the queue. Do not register a stale-reference opening as current. Scene asset IDs are `opening-001`, etc. The helper tracks Flow image jobs only; it does not generate media, click tools, sleep, or independently observe provider state.

Opening reservations additionally require `attachments --asset opening-NNN --evidence LOCAL_JSON` immediately beforehand, recording the actual saved Flow references visible in this composer. See `docs/original-workflow.md` for the shape. It is tied to the compiled prompt/reference hashes, expires after two minutes and is consumed on reservation. Do not use stale chips from a prior scene. Character/background jobs use their compiled prompt without scene attachments.

For requested gallery regenerations or a repair after confirmed failure, preserve the existing ledger and pass `--revision 2` (then 3, etc.) consistently to every queue command. The previous revision must contain only completed or explicitly confirmed failed jobs before a new revision can start. Respect existing retry budgets; a new ledger revision does not grant unlimited retries. The new ledger proposes only missing/stale assets, so the existing gallery-decision command should invalidate the requested scene openings first. Save the current revision in the checkpoint. Never silently erase or change revisions on ordinary resume. Do not combine a changed plan with old pending jobs.

## Other tools

Vibes can use the same submit/collect pattern after gallery Continue when the actual service allows multiple pending batches: pin each complete Start Frame, motion prompt and scene ID, submit, confirm its receipt, space subsequent submissions, and review all four candidates after results are ready. Do not apply the Flow image-ledger command to Vibes videos. Keep its batch IDs in the production checkpoint. Respect the existing bounded replacement budget. Narration can be queued only if the UI supports independent jobs and keeps exact speaker/line IDs. A blocking provider connector call may itself wait for completion; do not claim five-second concurrency or open extra sessions to work around its scheduler.
