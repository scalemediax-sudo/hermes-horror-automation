# Plan and artifact contract

`studio.py new` creates a private `projects/SLUG/plan.json`. Python validates and tracks plans/artifacts; Hermes writes the story, operates Chrome, and supplies honest visual/listening observations. The format identifier stays `antigravity.horror.v1` for compatibility with the existing editor; Antigravity itself is not a runtime dependency.

This is a valid tiny supplied-script plan, documenting fields rather than a duration template:

```json
{
  "format": "antigravity.horror.v1",
  "title": "बंद दरवाज़ा",
  "script_source": "supplied",
  "target_seconds": null,
  "script_options": [{"title": "Supplied script", "text": "दरवाज़ा बंद था। परछाई फिर भी भीतर आई।"}],
  "script": [{"scene": 1, "speaker": "NARRATOR", "text": "दरवाज़ा बंद था। परछाई फिर भी भीतर आई।"}],
  "characters": [],
  "backgrounds": [{"id": "BG-01-ROOM", "name": "Door room", "empty_prompt": "Empty flat 2D Indian room, red floor, closed blue door, amber floor lamp on right, teal walls, no people, landscape 16:9."}],
  "scenes": [{
    "scene": 1, "background": "BG-01-ROOM", "characters": [], "opening_characters": [],
    "audio_mode": "narration",
    "opening": "Closed blue door, red floor; no shadow yet.",
    "action": "One thin shadow slides under the closed door.",
    "camera": "Locked floor-level view.",
    "ending": "Shadow lies inside the room; door stays closed.",
    "continuity_from_previous": "opening shot",
    "sound_cues": ["Distant rain; direction only, final edit adds speech only."],
    "image_prompt": "Empty hand-drawn flat 2D Indian room, clean ink lines, red floor and closed blue door, amber brass floor lamp on right, teal walls, floor-level view, no shadow yet, no people, no 3D/photorealism, no text, landscape 16:9.",
    "motion_prompt": "Animate this exact opening image as one continuous flat 2D 16:9 shot. A thin shadow slides under the closed blue door onto the red floor. Locked camera; lamp stays on right. End with shadow fully inside and door still shut. Preserve geometry and shading. No frozen sections, extra people, cuts, speech, music or text."
  }]
}
```

Scratch stories use `script_source: scratch`, an integer `target_seconds` (15–3600) and TWO complete script options. Supplied scripts use one full option and null target: actual media determines timing. Option text contains spoken words in order without speaker labels/scene directions; those belong in separate fields. The script rows must preserve the whole chosen text in order, allowing only whitespace normalization for splitting into rows. No expected word counts.

Character definition: `{id: "CHAR-01-NEERA", name: "Neera", reference_prompt: "Complete stable flat 2D adult character description..."}`. IDs use uppercase letters/numbers/hyphens. Each visible character, including an entity hand, has its own reference. `characters` covers everyone visible anywhere in a shot; `opening_characters` is the opening subset. Character speakers use their ID. `NARRATOR` uses narration. `offscreen` character speech adds `offscreen_staging` explaining how the mouth stays hidden. `native` requires actual synced provider audio and reviewed sync; a silent model cannot supply that.

Commands use `--project PATH` or `--plan PATH`; they also accept the created project directory/slug and default to the current project. Run `python studio.py COMMAND --help` for exact flags. Main sequence:

```text
new -> fill plan.json -> validate -> accept-script
asset (character/background/opening IDs) -> gallery-send
gallery-decision -> motion-prompt -> review-take (all four) -> select
choose-voice -> audio -> ready -> edit
```

Asset registration imports content-addressed copies, never overwrites raw sources. Local `state.json` records the selected script hash, visual-input hash, asset hashes, voices, review observations, selected take, speech and gallery state. `scene-gallery.json` contains only the scene opening files and their input hashes. Changing an opening/reference file invalidates its gallery authorization. Changing a motion direction invalidates take reviews while preserving authorization for unchanged visual inputs; matching speech/voice records can also carry forward. No hash proves visual quality; Hermes must inspect the output. Updating non-speech directions after internal repair requires re-accepting the same script automatically, not asking the user again; changed scene images must pass the gallery checkpoint again.

`checkpoint.json` is a compact agent-written resume record: `{stage, provider_project_urls, pending_jobs:[{scene,provider_job_id,status}], next_scene, next_step}`. Store real IDs immediately. The helper cannot inspect provider queue state by itself; the agent must reconcile it before new submissions.

Take observations JSON requires `start, middle, end, motion, speech, continuity`. Describe actual full playback, not a thumbnail. Record four distinct take URLs per batch. `select` only accepts a current passing review after all four are present. `replacement-batch` tracks bounded automatic retries; use a reserved batch ID before submission and do not resubmit it on resume.

Speech registration checks exact source text and chosen voice. `delivery.json` contains output path/hash, edit report path, actual duration and upload status. `edit-report.json` includes identical decoded source-frame verification, speech intervals and tempo. These are local files, not public links. The final delivery initially awaits internal playback review; do not interpret that status as a new creative approval request.
