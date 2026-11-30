# Adaptive Hermes implementation record

Implemented in isolated branch codex/adaptive-hermes from 9003f47. No changes to the original installation, browser profile, gateway, Telegram bot or private credentials during offline implementation. No push or deployment.

Five planned tasks completed. Initial full offline suite: 38 checks. Fresh whole-branch review identified wrong-origin input, unrelated receipt adoption, unsafe fallback revalidation, known-unexecuted reservations, unreachable helpers/download confirmation, false completion, missing active revisions, unfair/error polling, unrelated import identity and missing attempt journal. Regression cases were run failing before correction; the final offline suite passed 55 checks on Python 3.12 with FFprobe. A malformed semantic-review row was regraded important and repaired with a regression because model output can contain it.

## Decisions and limits

- Use installed Python 3.12 rather than PATH Python 3.15 for supported-runtime checks. Other supported versions were not independently exercised.
- Register composite tools through the pinned Hermes registry at gateway startup rather than adding another upstream text patch. Applying this to an installation requires an explicit idle update/restart; the currently running bot is unchanged.
- The 30/60/120-second and supplied-script assessment drafts are Codex-authored with explicit Codex reviews, saved in ignored .local/adaptive-evaluation/. They are not an independent NVIDIA writer comparison, production approval or measured speech timing.
- Browser labels, explicit job/ingredient metadata and output paths remain provisional until observed in the authorized walkthrough. Insufficient correlation stays unknown rather than guessing success.
- Independent-model quality and gateway/Telegram deployment behavior were outside offline review. No claim of live compatibility or a complete video run follows from fixture tests.
- No deferred minor code findings: the one malformed-review issue was promoted and corrected. The review fix pass is verified by tests, not a second reviewer.

On 2026-11-30 the user separately authorized a live demonstration of at most three generation requests: character, empty background, composed scene, in a separate Flow project. No retries, audio, animation or extra submissions. Demonstration outcomes must be saved separately and must not be invented if browser access is unavailable.
