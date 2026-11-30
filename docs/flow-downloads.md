# Download existing Flow images without screenshot substitution

Current collection policy: verify source download, decoding, dimensions and exact file/job mapping only. Do not zoom into or judge the generated picture before progressing. Send the final scene images to the owner for appearance decisions in Telegram; no visual-quality attestation is required for image import.

An authenticated Flow image can render in Chrome while an unauthenticated curl request to its URL returns a login/application HTML page. This is not a failed generation. Do not regenerate a completed reference, extract/export browser cookies, copy authorization headers, guess private download endpoints or weaken authentication to retrieve it.

## Preferred paths

1. Keep the selected signed-in browser/profile and the existing Flow project. Locate the exact completed asset by its prompt, scene/character label and saved job/card ID. Use that asset's visible Download/save control. Do not click Generate, Reuse prompt or a different card's download.
2. Observe the actual download event/completion and saved file path through the available browser tool or Chrome downloads UI. Wait for completion, not just the appearance of a partially downloaded file. Use a descriptive local asset filename; preserve its actual PNG/JPEG/WebP format.
3. If the original image is already open as a standalone image in the signed-in browser, use the browser's **Save image as** command from its image context menu. This saves the source image, not the page screenshot. A supported authenticated media-download or page-assets export capability is another option when it exists in the host. Read that capability's documentation; do not invent a tool or assume a browser connector shares curl's authentication.
4. If a native Save dialog appears, select a project-local output file, retain the proper image type, and confirm the saved file exists. Do not overwrite the raw screenshot or other images unnecessarily. If a browser download tool times out, inspect downloads/files before retrying: timeout does not establish whether the file saved.
5. Decode/inspect the downloaded file and compare dimensions to the observed original. A PNG extension alone is not evidence: a full-browser screenshot is also a valid PNG. Register the downloaded original with `studio.py asset`; when source dimensions are known, pass `--source-width WIDTH --source-height HEIGHT` so the CLI rejects a scaled preview or wrong-size screenshot. Example for an original observed as 1376×768:

```text
python studio.py asset --project projects/PROJECT/plan.json --id CHAR-01-MEERA --file PATH_TO_DOWNLOADED_ORIGINAL --source-url https://flow.google.com/project/PROJECT_ID --source-width 1376 --source-height 768
```

Use the installed runtime Python and the actual project/file paths. Keep `--source-url` as the ordinary provider project URL, not a temporary authenticated/signed media URL. Save only opaque media/job IDs for matching; do not print private media URLs, headers or tokens in Telegram or public logs. The importer checks actual file signatures and decodes the image; it does not judge character appearance. Do not add an agent visual review; appearance decisions happen in the final scene gallery.

## When download access is unavailable

If the original remains visible but the host cannot operate its download/save controls, checkpoint the exact completed asset and report **original download pending**. Preserve the screenshot as diagnostic evidence only. Do not crop browser chrome, resize a screenshot, feed it into character conditioning or mark the reference registered/complete. A missing download capability is a precise handoff, not a reason to create the character again. Once the original is saved, register it, complete its existing queue record, and continue backgrounds/openings using the same Flow project.

The previously observed example had a 1376×768 original, an 803×448 preview screenshot and a 1920×843 device screenshot. Cropping the browser frame from the latter cannot establish that the saved pixels equal the original source. Preserve its actual design and resolution through download instead.
