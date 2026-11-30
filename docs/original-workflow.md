# Restore the original visual process

## Evidence and intended appearance

The reviewed Flow gallery showed anime-like faces and a split composition. The sampled image prompt combined reflection motion, a hand pressing a mirror, lights cutting out and a phone glow, with no explicit locked Indian character or room description. That is motion/ending direction, not a single opening instant. The current clone had no saved current plan or submission ledger when inspected. This does not establish every past action, but it explains why merely installing batch instructions did not establish their use.

Original source material lives in `prompts/original/`. Read `style_reference.md`, `planning-decisions.md`, the character/background/scene templates and approved shot excerpts before planning. The required language is flat semi-realistic 2D Indian illustration, natural adult proportions, expressive Indian faces, bold clean outlines, smooth flat cel shading and consistent teal rainy-night/amber practical lighting. Do not substitute anime, a youthful generic protagonist, a different face or a multi-panel illustration.

## Required sequence

1. Write/lock the supplied or selected script using current intake rules. Build and validate a full `plan.json`, with a reference for every visible person/entity/hand, exact speaker assignments, one primary physical beat per shot and pre-action opening states. Read all lines against the scene directions internally. No fixed word/scene count or new approval.
2. Run `runtime/visual_prompts.py --project projects/PROJECT/plan.json` with the installed runtime Python. This compiles `visual-prompts.json` using the original style lock. Do not paste an improvised paragraph instead. Character prompts use the selected plan's locked physical description; empty sets exclude all characters/entities; scene openings include their exact reference descriptions, starting poses and props. Motion/action/ending are separate.
3. Generate the character-reference wave first, sending independent character jobs five seconds apart after real acceptance. Inspect the actual face/anatomy/style and register the chosen reference files and saved Flow IDs. If the script has no visible character in an opening, do not invent one just to decorate the frame. Characterless stories may have an empty character wave.
4. Generate the empty-background wave using the same style, fixed geometry and reusable angles. The same batching rule applies. These are images; do not generate background music for compositing. Inspect and register the plates.
5. Compose scene openings using the exact saved character ingredients and background plate. Choose the real tag/chip/media entry in Flow's picker. Verify its resolved identity and actual attachment in the current composer. A typed `@CHAR` or `#BGD` name alone is insufficient. Do not generate an already-lifted handset in a pickup's starting frame, a ghost hand before it enters, the lights-out ending before its action, multiple poses, panels or a montage.
6. Submit opening jobs through the queue using its compiled work packets. Do not wait for one opening to finish while another is eligible and the queue has room. Download/inspect completed results in groups, bind them to the original job IDs and collect the existing scene gallery.
7. After Continue, animate the complete approved starting images with the adapter's separate motion directions, then perform the existing review/narration/edit workflow. Do not import old upload approval, title/logo/music or native-audio requirements from the archived workflow.

Character references can specify `reference_kind: human|creature|body-part|object`. Use `body-part` for a disembodied entity hand so the adapter does not add a body or face; use creature/object when appropriate. Human adult face/body rules apply only to human characters. Every kind retains the same 2D visual treatment. Legacy names explicitly identifying a hand/arm/etc., or descriptions saying disembodied/severed/hand-only, are treated as body-part references; explicit classification is preferable.

The scene composite prompt reuses the actual attached reference images instead of pasting their original generation instructions wholesale. In particular, an empty plate's “no people” instruction must not remove the intended scene cast, and a character sheet's “grey studio/full-body neutral pose” must not override the scene's room and opening pose. Those instructions belong only to the reference-generation wave.

## Submit loop and composer evidence

Use `runtime/submission_queue.py next --project PLAN` to get the exact next asset, prompt and reference tags. If `do_not_wait_for_completion` is true, wait only `wait_seconds` if needed, prepare the next composer and submit it. Polling completion at this point is the wrong next step. If the window is full, the stage's dependencies are incomplete, or acceptance is ambiguous, the reported collect/reconcile instruction takes precedence. Actual browser/agent latency can exceed five seconds; this is not a real-time scheduler.

Before reserving a scene opening, record a local JSON describing the actual reference attachments visible in the current composer:

```json
{
  "references": {
    "BG-01-ROOM": {"provider_asset_id": "actual-saved-media-id", "resolved_label": "Actual room ingredient label"},
    "CHAR-01-NEERA": {"provider_asset_id": "actual-saved-character-id", "resolved_label": "Actual character ingredient label"}
  }
}
```

Use only the required refs from the work packet, then run `attachments --project PLAN --asset opening-001 --evidence PATH_TO_JSON` on the queue helper. It checks the required set, current reference-file hashes and prompt, and creates a single-use short-lived attestation for `reserve`. The agent must actually inspect the composer; this JSON is not automatic visual recognition. Never fabricate labels/IDs or reuse the evidence after another submit. Character/background jobs need no scene attachment attestation. `reserve` binds the compiled prompt hash; `accepted` needs the actual job/card receipt. Mark complete only after downloading, inspecting and registering the right image.

For existing outputs with the wrong style, preserve the files and old job history. Build a repaired plan/reference set and generate replacements only within the user's approved revision scope and existing retry budget. Do not silently reuse the anime/split-panel outputs as style references. Do not delete the previous Flow project or regenerate during setup.
