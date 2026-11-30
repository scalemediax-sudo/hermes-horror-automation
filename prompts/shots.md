# Ordered opening images and motion

Before generation, write `semantic-review.json` beside plan.json: `{plan_sha256, scenes:[{scene, line_action:{pass,observation}, pre_action:{pass,observation}, continuity:{pass,observation}, visible_references:{pass,observation}, prop_custody:{pass,observation}}]}`. Supply actual specific observations for every check, not a blanket pass. Run `python -m runtime.plan_checks --project PROJECT/plan.json --review PROJECT/semantic-review.json`. Repair flagged directions and affected neighboring shots, recompute the hash and review again. This is internal quality work, not a user approval. Never rewrite locked Hindi to make the check pass. Body-part references remain body parts; offscreen speakers need not be visible. A changed approved script needs a real new selection; never fabricate it.

Use the original still/motion separation in `prompts/original/6- ANIMATION PROMPTS.txt` and its style lock, adapted by `runtime/visual_prompts.py`. Do not paste the action or ending as the opening still. No anime redesign, storyboard panels or unplanned extra people. Archived native-audio/provider/duration text does not override the current selected workflow.

Create exactly one shot per locked speech row, in the same order. Keep the exact Hindi string and speaker separate from provider prompts.

Each shot must have:

- `scene`: sequential integer from 1.
- `background`: existing background ID.
- `characters`: every character visible at any time in the shot.
- `opening_characters`: only those visible in the opening image, all contained in `characters`.
- `audio_mode`: `narration`, `offscreen`, or `native`. Narrator uses narration. Character mode is native only when its take actually supplies reviewed synchronized audio, or offscreen with the character mouth out of view by explicit staging. No separate staging approval question.
- `opening`: current pose, gaze/expression, screen positions, hands and prop custody BEFORE the action.
- `action`: one concrete visible action AFTER the opening.
- `camera`: locked view or one restrained motivated move; keep the decisive action readable.
- `ending`: exact ending pose, prop custody and positions.
- `sound_cues`: intended cues; the default local edit adds speech only, so these are provider direction rather than permission for an extra music/SFX track.
- `continuity_from_previous`: explicitly bridge the previous ending to this opening. First shot says `opening shot`.
- `image_prompt`: complete still prompt including background/character descriptors, camera/light and correct pre-action prop placement.
- `motion_prompt`: complete provider-ready motion instructions using that starting image, action, camera, ending and restrictions.

For a pickup, the opening must show the object on the surface and an approaching hand. For a hand entering a gap, opening has no entity hand yet, and the movement names its point of entry, skin/cuff and one hand only. For a return transfer, track the same key and thread; do not change who holds it without showing release/contact/grasp. Favor simple movement over elaborate choreography. The scene should not do the next shot's action early.

Motion prompt pattern (replace every bracket with actual scene details):

> Animate this exact opening image as one continuous 16:9 flat 2D Indian horror shot. [Precise action after starting pose]. Camera: [camera]. End: [ending state]. Preserve [room/wardrobe/prop reference locks]. Natural readable movement through the beat; no unintended frozen or still-image sections. No montage, internal cuts, extra figures, duplicated props, text or music. [Narrator mode: all mouths closed, no generated speech. / Native character mode: only named speaker says the EXACT approved Hindi line, others silent; use an audio-capable model and verify output. / Offscreen mode: no visible speaking mouth, no generated speech, exact TTS is added later.]

Vibes configuration: Advanced 720p, actual complete opening image as Start Frame, End Frame empty unless an approved ending image exists, four alternatives when supported. Don't hard-code an invented model or a duration the UI does not support. A moving shot can include brief intentional pauses, but must not become a held still to accommodate speech.

Self-review exact Hindi versus opening/action/ending. Check all visible cast references, prop custody, hand identity, door state, lamp position and next-shot connection. Fix flagged shots and their affected neighbors internally before saving. The selected script remains locked; do not add per-shot permission requests. Small surface imperfections can be accepted after generation; wrong physical action cannot.
