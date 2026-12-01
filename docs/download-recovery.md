# Original downloads without cookie extraction

The live 2026-12-01 diagnosis reproduced a missing browser download event while the selected original PNG arrived in the configured Downloads directory. This is a delivery-notification ambiguity, not proof that Flow failed to generate. Hermes then tried canvas export (tainted canvas), document.cookie (sandbox denied) and unauthenticated fetch (HTML). None is needed or allowed for this workflow.

1. Open the exact generated output. Match History prompt to the reserved compiled packet and identify its actual selected provider media, which need not equal the editor container ID. In the 1 December live UI, the completed tile's `img` and the selected History image exposed `data-media-id`; outer tile containers did not. Read the actual current DOM rather than assuming this mapping persists forever. Do not invent a media ID from the edit URL. When the accepted queue item already contains that observed output ID, use the ordinary project URL for import, not an editor-container URL misrepresented as a media URL.
2. Before the original-download action, capture a baseline of the **actual configured download directory**, using a unique file under the project's `download-intents/` folder:
   `python -m runtime.download_delivery capture --directory "ACTUAL_DIRECTORY" --baseline "PROJECT/download-intents/UNIQUE.json"`
3. Click **Download media**, then **1K Original size**. Do not request upscaling. If the browser supports an event wait, arm it before clicking.
4. Whether that event succeeds or times out, inspect local delivery:
   `python -m runtime.download_delivery inspect --baseline "PROJECT/download-intents/UNIQUE.json" --width 1376 --height 768`
   Use dimensions actually observed for this output; the numbers above are only this walkthrough's original size.
5. A stable new/changed image is a candidate, not automatic asset evidence. Match it to the exact browser action, output identity and prompt. Multiple candidates, mismatched identities or missing delivery remain unresolved; do not pick the newest image. A baseline captured after the click cannot establish that earlier download.
6. Create the ordinary asset evidence with project, media, receipt, compiled prompt/dependency hashes, dimensions and file digest; register with `studio.py asset --evidence ...`, then complete the accepted queue item. Existing import checks remain unchanged. No cosmetic review or extra owner approval.

The helper reads only a single explicitly supplied directory, ignores symlinks/partial files, fully decodes candidate images and rejects changing files. It never reads browser cookies or browser databases, changes browser preferences, clicks Generate, registers files, or certifies visual quality. Its output intentionally always has `ready_to_import: false`.

If the browser's ordinary download is not delivered and no supported recovery can establish the original, report that exact limitation. Do not claim that a screenshot, HTTP 200, button click or candidate filename proves an original or a successful generation.
