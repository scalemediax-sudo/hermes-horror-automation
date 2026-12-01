# Hermes Horror Automation

A Windows toolkit and Hermes skill for creating Hindi horror videos through your selected existing browser session, controlled from Telegram. NVIDIA runs the agent; Google Flow creates references and scene images; Vibes animates; Google AI Studio or ElevenLabs produces speech; FFmpeg assembles the selected clips and your intro.

## Start here

1. Clone this repository and open its folder in **Codex, Claude Code, Antigravity**, or another coding agent with local terminal/computer access. All use the same onboarding and Hermes workflow; see [host compatibility](docs/agent-compatibility.md).
2. Type **onboarding**. Codex reads [AGENTS.md](AGENTS.md), Claude Code reads [CLAUDE.md](CLAUDE.md), and Antigravity reads [GEMINI.md](GEMINI.md). They route to the same [onboarding checklist](docs/onboarding.md), install the pinned Hermes runtime and missing Windows tools, and prepare your private configuration.
3. Fill **NVIDIA_API_KEY** and **TELEGRAM_BOT_TOKEN** in `.env`, copied from `.env.example`. Use your own new bot from BotFather. Never paste keys into a chat or commit `.env`.
4. Onboarding detects your installed browsers and asks **Which browser should I use?**, then lets you select a profile in that browser. Chrome and Edge are supported; other detected browsers are clearly flagged. Complete the one-time Telegram owner link, extension consent, and provider sign-ins. Supply your reusable 5–6 second intro with audio and choose your audio provider/voice. Browser/profile choices are saved for future runs.
5. Run `./start.ps1` in PowerShell. Message your bot **start automation**.

Manual setup entry point: `./onboard.ps1`. It can be rerun after interrupted downloads. Installer/license, extension and account screens may require you to act. A Git clone cannot grant browser permissions or log into your accounts. On machines restricting PowerShell scripts, follow your organization's script policy; the Python entry point is `python setup/onboard.py install` after prerequisites are installed.

Only two keys are required. `N8N_API_KEY` and `N8N_BASE_URL` are optional placeholders for an integration you explicitly request; this browser workflow does not require n8n. Flow, Vibes and voice providers use their browser interfaces and your subscriptions/credits. No provider credits are included.

## What the bot asks

Image generation uses a submit/collect queue: submit every eligible prompt in the current dependency wave at least five seconds after the previous acceptance, then download that wave's originals one by one after all its output identities are known. Completed provider images free generation capacity before file download. Normal downloads are deferred while the wave is still dispatching. Dependent scenes wait for their actual character/background references, with saved tags/attachments reused for consistency. Provider limits and submission confirmation still apply. See [batch submission](docs/batch-submission.md).

The [original Codex + Flow visual workflow](docs/original-workflow.md) and byte-preserved prompt templates are included. The prompt adapter restores the exact flat semi-realistic Indian 2D style, separates pre-action stills from motion, and gives the queue concrete prompts/reference tags. The queue requires current composer attachment evidence for scene openings.

Save completed Flow assets through the selected signed-in browser's Download or Save image as. [Download recovery](docs/flow-downloads.md) explains authenticated images, source-dimension checks and why browser screenshots must not become character references.

- **Your script or a new story?** Your script keeps its wording: no duration question, estimate or word-count gate. For a new story, choose duration, then select one of two complete script options.
- **Scene-image gallery:** receive numbered scene images only. Reply **Regenerate 1, 3, 6** to replace those openings, or **Continue** to animate.

After Continue, the agent reviews all four alternatives in the browser, selects a suitable take, downloads only that take, generates narration and edits the video. Small cosmetic defects may pass. Wrong action, broken anatomy, major continuity errors or a frozen shot fail. There are no per-shot creative approvals. One automatic replacement batch per failed scene is allowed by default. Real login, credit, provider or technical failures pause with a saved checkpoint rather than silently spending forever.

## Files and commands

Original image downloads use the built-in `horror_download_asset` tool, registered automatically when this clone starts Hermes. It checks the selected media and prompt, downloads the original once, recovers a missing download notification through file-delivery checks, and validates registration before completing the queue. Direct production-record patches are blocked. See [controlled downloads](docs/controlled-downloads.md) and the [actual Hermes test](docs/controlled-download-verification.md).

Chrome's default Downloads folder works without another setting. If Chrome saves somewhere else, set `HERMES_FLOW_DOWNLOAD_DIR` to that absolute folder in the local `.env` before onboarding/configuration. Existing configured profiles can set it in `.local/hermes-home/.env` while the gateway is stopped, then restart. No credentials belong in Git. Website/browser changes and missing permissions can still cause a clear blocker; the tool never treats a screenshot or an unverified file as an original.

Telegram stays quiet during routine work. It sends required choices, brief stage-completion updates, final delivery and actionable errors with their fixes. Existing installs can apply this with `./quiet-telegram.ps1`, then restart an idle gateway. See [Telegram updates](docs/telegram-updates.md).

For the Windows WSL/Bash lookup error or invalid browser-click references, existing installs can run `./apply-recovery.ps1` after pulling updates, then restart an idle gateway. See [failure recovery](docs/failure-recovery.md). It pins full Git Bash and updates browser-call settings/instructions; it does not execute a production test or prove a previously blocked button is fixed.

Repeated Flow button timeouts use a bounded [screenshot/mouse recovery](docs/flow-click-recovery.md) with the supported Playwright vision tools. The target must be visibly enabled and unobstructed, and previous submission state must be reconciled before any alternate activation. Existing installs need the latest recovery configuration and an idle restart to register those tools.

`projects/` holds each student's plans, selected media, review records and final video. `.local/` holds the isolated Hermes runtime, private profile, voice inventory and reusable intro. Both are ignored by Git. Other Hermes installations and Chrome profiles are not reset.

- `./start.ps1`: start this clone's Telegram gateway; refuse duplicate pollers.
- `./stop.ps1`: stop this clone's idle gateway. Cancel an active task in Telegram first.
- `python studio.py --help`: planning, gallery, asset registration and edit commands.
- [Production instructions](docs/production.md), [plan format](docs/plan-format.md), [failure recovery](docs/failure-recovery.md), [verification limits](docs/verification.md).

This release targets native Windows with Python 3.11–3.13. Keep the computer on and Chrome available while it operates. Cloning this repository does not provide a cloud desktop or make browser automation run with the computer off. Third-party UIs and model availability can change; [versions.json](versions.json) pins the tested integration versions.
