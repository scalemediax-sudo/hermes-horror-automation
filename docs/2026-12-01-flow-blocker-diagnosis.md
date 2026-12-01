# Flow blocker diagnosis — 1 December 2026

## Confirmed observations

- Current story: तेरहवीं घंटी. Two character outputs exist; three empty backgrounds and six composed openings were not generated at inspection time. Both visible History prompts contain the intended separate character reference instructions.
- The double appears on a neutral background. The normal Rohan output includes a rainy street, contrary to its requested studio background. This is an observed provider-output deviation; it does not establish that Hermes submitted a composed-scene prompt. No scene set exists yet to judge continuity.
- The latest saved Telegram-session report describes a download blocker. Its claim that browser cookie access is needed is incorrect. Tool records show synthetic anchor clicking was rejected, canvas export raised a tainted-canvas error, cookie access was denied, and unauthenticated retrieval returned HTML. These are separate invalid recovery attempts, not evidence that image generation failed.
- A normal **Download media → 1K Original size** action produced the selected original PNG in Downloads while the tool's event wait timed out. A second bounded existing-image test captured the directory before the action and found one new, fully decoded 1376×768 image afterward. No new generation was submitted.
- The bot's previous assistant report asked whether to retry. The workflow already authorizes internal retries/reconciliation; this was an unnecessary conversational approval, not Flow permission or an OS security prompt.

## Changes

`runtime/download_delivery.py` captures an explicit directory before downloading and identifies stable changed/new original-file candidates after missing event notification. It does not certify job identity or register assets. It rejects unchanged, corrupt, truncated, incomplete, ambiguous, symlinked and wrong-dimension candidates as appropriate.

Queue status explicitly returns `owner_action_required: false` and `operator_action: continue_automatically`. The authoritative skill distinguishes internal observation/recovery from owner script/gallery decisions and gives the executable download-recovery procedure. These instructions do not guarantee that a language model will never stop at its tool limit.

Future character compilation adds a final studio-only lighting/background override while retaining the original 2D style. Existing approved plans, compiled prompts, output files and accepted receipts are preserved. The current rainy-street character was not automatically regenerated.

## Remaining architectural obstacle

The attribute-based controller expects job/ingredient IDs that current Flow tiles do not consistently expose. The manual Codex walkthrough used semantic UI observation; it did not validate the controller as an end-to-end executor. Download recovery cannot resolve that separate identity-mapping gap. A successful file test or passing offline suite is not proof of autonomous Telegram production or foreground-independent operation in every Chrome state.

## Browser-control choices

1. Keep the selected existing-browser extension, with narrow semantic routines and durable file/job evidence. This preserves the user's signed-in Dhrumil session. It is the chosen repair scope.
2. Use a separate persistent automation browser/session. This can isolate automation from ordinary browsing, but needs its own profile/login and live verification. Do not point a persistent launcher at the user's main Chrome User Data directory. See [Playwright BrowserType](https://playwright.dev/docs/api/class-browsertype).
3. Desktop screenshot/mouse control is useful for recovery but consumes foreground focus; it is a poor default when the owner wants to work elsewhere.

The extension's intended existing-session behavior is described in [official Playwright connection documentation](https://playwright.dev/mcp/configuration/browser-extension). The normal event-before-click download pattern is in [Playwright Downloads](https://playwright.dev/docs/downloads). Neither document proves this installation's real-world reliability; the local observations above are the evidence for this incident.
