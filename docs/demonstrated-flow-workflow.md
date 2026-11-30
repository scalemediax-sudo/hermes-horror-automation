# Codex-observed Flow workflow — 2026-11-30

This records an actual bounded Codex walkthrough, not a model-training claim or a complete Hermes/Telegram test. Exactly three generation requests were made in a separate project: character, empty background, composed scene. All three completed and their original PNG files were obtained at 1376×768. There were no retries, animation or audio requests. Private account information, signed URLs and screenshots of browser chrome are excluded from this repository.

## What actually worked

1. In the selected existing Chrome profile, open Flow and activate **New project** once. A disabled button while navigation is pending is not a failure; inspect the resulting project URL before retrying. Edit the project name through **Editable text** and confirm it.
2. Use **What do you want to create?** as the composer. Search and project-title fields are also textboxes: do not select an arbitrary textbox. The demonstrated image configuration displayed **Nano Banana 2.1**, landscape and **x1**. Record the current actual choices; this observation does not authorize a future upgrade or silently changing models.
3. Enter the character reference using the original style lock: one adult woman, natural proportions, blue kurta/cream trousers, neutral gray studio, one composition. Check the exact entered prompt, activate **Start generation** once and inspect the prompt-matched progress card. In this run the composer cleared and the card changed from 0% to increasing progress. That was visible submission evidence; no private API request was needed.
4. When complete, a tile becomes a labeled **group** containing **Tile displaying a user's image**. A single click did not open its details in this run. Double-click the correct tile, then verify its heading and `/edit/<media-id>` URL. Never assume the first tile is the intended asset.
5. Original download is two steps: **Download media**, then the **1K Original size** menu item. Do not select 2K/4K upscaling. The browser download-event wait timed out for the first asset even though the file arrived. Subsequent UI evidence showed **Your image has been downloaded!**. Verify a newly created exact-name file, successful decoding, dimensions and visual contents before retrying the download. A tool timeout does not prove download failure. A browser screenshot is not the original file.
6. Return with **Finished editing**. Generate the empty room plate without people or attached characters. This run used one desk, left lamp, brass key and red thread, bed right and doorway left. Download/review it by the same original-download path.
7. Open **Add ingredients to the prompt box**. Select the correct saved asset from **Asset list** by its actual option name. In this UI, clicking the option attached it immediately and closed the picker; a second Add to prompt click was not needed. Reopen the picker for the second reference. Verify two actual image chips, not two strings typed into the prompt. The demonstrated chips have the generic accessible name **Ingredient**: inspect the images/source selection rather than relying on that repeated label for identity.
8. Enter the composed opening prompt while preserving both ingredients. Use the background for geometry and the character for identity. Specify the pre-action pose: hand empty above the desk; key/thread still on the desk. Keep later action out of the still. Activate Start generation once, verify a matching progress card and later inspect the completed scene and its two reference thumbnails in History.
9. Download the original composed scene. Record file digest/dimensions and actual visual issues. This scene kept the character, blue outfit, room layout and pre-pickup key placement. The shutter was not fully closed as requested, and the generator added a mark. The allowance was exhausted, so no correction was submitted. Do not describe this as perfect prompt compliance.

## Recovery observed in this run

Browser extension access became unavailable to this chat after the two reference images. Native computer access still exposed the same existing Dhrumil Chrome window and project. No second profile was opened and Chrome was not reset.

Native coordinate input initially reported unavailable geometry. Raising the window alone did not solve it. The editable composer accepted a normal accessibility SetValue action; the result was re-read to confirm the prompt and reference chips. Maximizing the existing window with the normal Windows shortcut exposed the full composer and allowed a normal Generate click. This is one observed recovery, not proof every click timeout has this cause.

If page input is unreachable, inspect current window size, visibility and focused page before declaring a provider failure. Do not run JavaScript clicks or bypass a disabled button. If supported controls are unavailable, checkpoint instead of inventing results.

## Integration limits the walkthrough revealed

The implemented controller has offline checks but was not the executor of this walkthrough: Codex used its browser/computer tools. The inspected media tile was a `FLOW-GRID-TILE-CONTAINER` with role group and aria-label; it did not expose the controller's assumed data-job-id/data-generation-id attributes on that tile or inspected parents. Saved chips had a generic Ingredient label. Therefore the existing attribute-based controller must return missing evidence rather than claim live end-to-end compatibility. This playbook guides supported semantic inspection/recovery until actual identity extraction has been implemented and verified for the current UI.

The run also does not prove five-second pipelining: each demonstration image depended on obtaining/reviewing references, and the bounded allowance was not a concurrency benchmark. No Vibes take review, narration, edit, Telegram delivery, installation update or deployment was performed.

## Reuse across different stories

Reuse the operation goals, checks and recovery observations, not this cast, story, coordinates or tile names. AI still chooses duration-appropriate beats, cast, rooms and props. Reinspect labels and result evidence after a website change. The exact local originals and project details live in ignored `.local/codex-demonstration/`; no credentials or private browser state belong in an example export.
