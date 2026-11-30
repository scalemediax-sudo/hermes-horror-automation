# Character sheets and empty backgrounds

Read `prompts/original/style_reference.md`, `4- CHARACTER IMAGE PROMPTS.txt`, `5- IMAGE PROMPTS.txt` and `planning-decisions.md` first. Their exact original visual language and character→empty-background→scene process are authoritative; current workflow rules override historic timing/provider/approval instructions. Compile provider prompts using `runtime/visual_prompts.py` rather than replacing these with generic horror descriptions.

From the locked script list all visible characters and distinct locations before writing opening images.

For each character produce an ID such as `CHAR-01-NEERA`, display name and reusable `reference_prompt`: age, adult proportions, build, skin tone, exact face, brows/eyes/nose, hairstyle, clothing colors/materials, jewellery and distinguishing marks. Full body neutral three-quarter pose on a plain neutral background, with consistent front/side facial details if multiple views are needed. No text, typography or watermark. Treat a disembodied entity hand as a separate reference with locked side, skin color, cuff, finger count and where the wrist connects. Never let the protagonist's hand stand in for the entity's hand.

For each room/angle produce `BG-01-ROOM` etc., display name and `empty_prompt`: EMPTY room, no people, entities or disembodied hands. Lock floor, wall material, closed/open door and exact gap, window position, furniture and practical lights. Use a primary wide plate plus detail angle only when needed. Same physical geometry, camera-side orientation and lighting in every angle. Props already placed in the empty set must not duplicate when characters are composited.

Generate backgrounds and characters in Google Flow first, inspect, then reuse those actual uploaded/reference images for the opening scene images. Logical IDs are manifest references, not a magical external provider conditioning syntax. Save provider IDs/URLs and selected local files. Use full matching descriptors and the UI's actual reference attachments in addition to names/tags.

Style anchor: semi-realistic flat 2D Indian illustration, clean ink outlines, smooth flat cel shading, natural adult anatomy, cohesive teal/amber light, landscape 16:9, no text or watermark. No unrelated extra faces, limbs or props.

Repeat this anchor explicitly in EVERY character/creature reference prompt,
not only backgrounds and scene openings. Add: hand-drawn 2D, no 3D render,
no CGI, no photorealism, no volumetric/Pixar-style shading. Inspect the actual
first reference before dependent generations. A realistic/3D reference must
not condition a 2D opening frame or animation.
