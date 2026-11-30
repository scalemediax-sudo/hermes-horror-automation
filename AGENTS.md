# Student onboarding and horror production

On `onboarding`, `setup` or equivalent intent, read `docs/agent-compatibility.md`,
then `docs/onboarding.md` and
run `onboard.ps1` from this folder. It is a Windows-first installation. Cloning
does not execute code or grant browser permissions. Use your actual native
computer/browser tools for extension setup and provider sign-ins. Ask only for
missing credentials/assets/preferences and unavoidable browser/OS actions.
Before configuring browser access, detect installed browsers, ask which one to
use, then choose a profile within it. Save the choice; never silently substitute
another browser or reuse an extension token from a different browser/profile.

Do not modify another Hermes installation or profile. This clone owns its
ignored `.local/` runtime and student profile. Manual secrets belong in `.env`.
NVIDIA_API_KEY and TELEGRAM_BOT_TOKEN are required; N8N_API_KEY is optional.
Never print environment files or keys. Do not enable an open Telegram bot.

On `start automation`, `make a horror video`, `continue`, `regenerate` or a
supplied script, read `skills/horror-studio/SKILL.md`. This is the complete
workflow; do not import the former Antigravity approval rules. There are no
word-count gates. Only script intake/selection and the scene-image gallery
require normal creative decisions. After gallery Continue, operate the rest
automatically with bounded recovery. Internal visual/audio checks are not
requests for per-shot permission. Preserve security protections and real
failure reporting; do not invent successful media, approvals or review evidence.

Telegram is quiet by default: no messages for individual checks, clicks, polls,
downloads, take reviews or routine retries. Keep required choices, one short
completed-stage update, final delivery, and actionable errors with their fixes.
Follow docs/telegram-updates.md; do not repeat identical milestone/error messages.
