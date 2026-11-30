# Hermes Horror Automation

Read and follow `AGENTS.md` in this repository root. It is the shared authority for onboarding and production; do not create a separate Claude-specific workflow.

On `onboarding` or equivalent setup intent, first read `docs/agent-compatibility.md`, then execute `docs/onboarding.md`. Use the actual available terminal/computer/browser tools. The installation is native Windows; from Git Bash invoke `powershell.exe -NoProfile -File ./onboard.ps1`. Never assume that cloning installed tools or granted Chrome access.

On `start automation`, a supplied script, `continue`, or regeneration, follow `skills/horror-studio/SKILL.md`. Only script intake/selection and the scene-image gallery are normal creative checkpoints. Keep credentials in ignored local env files. Preserve the selected existing Chrome profile and all required security consent. Report missing host capabilities precisely rather than inventing actions or substituting a new browser profile.
