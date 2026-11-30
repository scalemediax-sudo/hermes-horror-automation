# Quiet Telegram updates

New onboarding sets `display.platforms.telegram` to tool progress off, interim assistant messages off, long-running notifications off, busy acknowledgement detail off, streaming off and reasoning off. Typing indicators, normal replies, required decisions and actual errors are not disabled. Other platforms keep their own settings.

Existing installs: pull the latest code, then run `./quiet-telegram.ps1`. It updates only this clone's display configuration, installed workflow skill and Telegram policy in SOUL.md. It does not restart the bot or change the user's browser/credentials. Restart the gateway once it is idle to load the change. Do not interrupt a production run just to apply verbosity settings. For an old Telegram chat, start a fresh chat/session if it retains previous verbose instructions.

The operator must work without narrating each check, click or retry. Send only:

- Required setup choices, script selection and the scene gallery Continue/Regenerate question.
- Images complete: the existing gallery announcement, once. Do not send it again separately.
- Videos complete: `python runtime/notifications.py milestone --project projects/PROJECT/plan.json --stage videos` after every current selected file is saved.
- Narration ready: the same command with `--stage audio`, after readiness checks pass.
- Final output: deliver the video with one short caption; do not add another completion message.
- A persistent/blocking error: `python runtime/notifications.py error --project projects/PROJECT/plan.json --message "Actual problem" --fix "Actual fix or required next action"`. Before a project exists, omit `--project`. Keep both fields brief and free of credentials, account details and raw stack traces. A routine failed click that succeeds on the allowed retry stays silent. If automatically repaired and worth reporting, one short message can state the observed problem and completed fix; no separate retry announcements.

Use the installed runtime Python for these commands. Notifications go only to the bound owner. Repeating the same milestone for the same plan or the same error/fix in that project is suppressed by a local ledger. Do not delete that ledger on resume or bypass it with direct sendMessage calls. If Telegram delivery times out, inspect the chat before retrying, since the server may have accepted the message. Do not send a final conversational reply merely to repeat a milestone already delivered. Internal logs and checkpoints remain detailed so quiet messaging does not hide a failed production.
