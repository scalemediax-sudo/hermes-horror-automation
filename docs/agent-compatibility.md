# One workflow across coding agents

The coding agent installs/configures the same local Hermes runtime. After onboarding, Telegram talks to Hermes directly: production does not depend on keeping Codex, Claude Code or Antigravity open. The Windows computer, Hermes gateway and selected Chrome or Edge session must remain available.

| Host | Repository entry point | Shared workflow |
| --- | --- | --- |
| Codex | `AGENTS.md` | `docs/onboarding.md` and `skills/horror-studio/SKILL.md` |
| Claude Code | `CLAUDE.md`, which routes to `AGENTS.md` | Same files, installer, env and runtime |
| Antigravity / Gemini | `GEMINI.md` and `.agent/rules/horror-studio.md` | Same files, installer, env and runtime |
| Another coding agent | Explicitly read root `AGENTS.md` | Same files if the required local tools exist |

## Before setup

1. Locate the actual cloned folder and read its root instructions. A request to clone installs no software by itself; once the folder exists, `onboarding` means execute setup, not merely describe it. If the host does not automatically read its entry point, explicitly read `AGENTS.md` and continue.
2. Check the execution machine and available tools. This release requires native Windows, local file/terminal access and the student's selected existing Chrome or Edge profile. Detect installed browsers and ask which one to use before configuration; do not choose a default browser for them. A cloud-only sandbox or WSL terminal does not automatically control their Windows desktop. Do not install the Windows workflow into an unrelated remote machine.
3. Select the correct shell. In PowerShell run `./onboard.ps1`. In Git Bash on Windows run `powershell.exe -NoProfile -File ./onboard.ps1`. Keep the working directory at the repository root. Later use the installed runtime Python, not a host's unrelated/global Python.
4. Inventory actual browser/computer tools. Host tools may assist the initial extension installation/consent and provider logins; they do not replace Hermes's configured Playwright extension transport. If absent, perform terminal setup and give the student the exact one-time UI step. Never pretend a host has browser tools, auto-install an untrusted integration, alter the host's global permissions or replace their signed-in profile.
5. Follow the shared onboarding checklist. Verify owner binding, startup health, and a harmless real Chrome action through Hermes before reporting ready. Model responses, tool registration and actual browser access are distinct checks. After that, the same Telegram workflow runs regardless of which coding agent did the setup.

The instruction entry points are provided for these hosts; this does not claim that every host edition, permission mode, operating system or browser extension version has been tested. No repository can guarantee first-time account authorization or make missing computer tools appear. Respect the host's permissions and ask only for genuinely required actions; do not introduce extra creative approval checkpoints.
