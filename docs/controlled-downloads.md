# Controlled original-image downloads

Hermes calls `horror_download_asset(project, asset_id)` after an accepted image output exists. It generates no media. The existing selected browser session runs a fixed routine that opens the precise saved media, checks the History prompt and dimensions, and chooses Download media → 1K Original size once. It listens for the file event before the click. If that event is missing, the transaction reconciles a directory baseline captured before the click and requires a unique decoded candidate bound to that output and the unchanged selected context.

A fresh connection may own an about:blank tab. The routine opens the explicitly bound project from that blank tab only. A different project or unrelated page still returns `wrong_project`. Blocked results include a safe phase and enumerated browser diagnostic code; raw browser errors and private image URLs are not serialized.

The Python transaction owns the project lock and a durable intent under `download-intents/`. Interrupted or ambiguous downloads reconcile the same intent; they do not trigger a second click automatically. The existing `studio.py asset` importer checks exact plan/prompt/reference/file evidence before the transaction completes the queue. A complete queue row with no verified original is rejected. Already verified assets return cached completion; `refresh: true` explicitly downloads an existing original again and requires its digest to agree.

The default download directory is the current user's Downloads folder. If Chrome uses another directory, set `HERMES_FLOW_DOWNLOAD_DIR` in the local runtime environment; do not guess success when no file arrives. Neither credentials nor browser databases are used. No screenshot/canvas/cookie substitution is supported.

The production dispatcher allows fixed workflow CLI arguments without a shell and limits direct file writes to named planning inputs. Direct patching, inline code execution, runtime/source writes, direct asset imports and queue-completion commands are rejected. The unchanged importer remains callable internally by the transaction. This protects the production agent's tool paths; it is not an OS security sandbox against the machine owner or a promise of unrestricted filesystem safety for arbitrary external code.

Current limitation: this routine handles completed original downloads. It does not fix the separate pending-job and ingredient mapping in `horror_flow_advance`. A passing download test must not be advertised as full autonomous video-production verification.
