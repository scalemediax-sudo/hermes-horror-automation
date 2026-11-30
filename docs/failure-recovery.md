# Failure audit and recovery

This package carries forward fixes from the earlier Windows/Hermes automation. Historical problems were not all the same failure. Never reset Chrome or delete the student's profile as a generic repair.

| Observed failure | Cause / correction in this package |
| --- | --- |
| Very slow turns despite quick clicks | Large histories/instructions and remote model latency. Keep stage-specific context, compact checkpoints and 40% compression with eight recent messages. This does not guarantee NVIDIA latency or provider capacity. |
| Wrong or signed-out Chrome | Pin the selected existing `profile-dir-name`, absolute Node/MCP paths and extension transport. Never silently open a fallback profile or copy cookies. Confirm actual UI access. |
| Consent on every connection | Save the authorized extension token in the private profile env and reuse it. Initial consent, revoked access, extension repair or a changed token still requires normal authorization. |
| Chrome extension blocked/corrupt | Confirm extension status in Chrome. Use Chrome's official Repair/enable UI if offered. Refresh the local token after repair. Never edit extension internals, disable safeguards or reset the entire browser. |
| MCP server disabled after a bad page click | Upstream counted returned application errors as transport failures. A narrow pinned-source patch resets transport failures on responsive MCP results. Genuine exceptions retain the original circuit breaker. |
| Invalid click target | Normalize only an explicit snapshot label ending `[ref=eNN]` into its actual ref, for Playwright only. Refresh snapshot once after DOM changes. Never guess hidden selectors. |
| Tools present in CLI, missing in background bot | Windows pywin32 `.pth` bootstrapping was missed by base pythonw. `site.addsitedir` runs before MCP imports, followed by real required-tool discovery. Startup fails if snapshot/click/type are absent. |
| Detached bot loses TLS trust | Combine certifi with trusted Windows ROOT certificates in a private CA bundle and pass it to background Python. TLS verification remains enabled. |
| Bot dies with host terminal / false readiness | Detached venv pythonw and Windows job-breakaway fallback; startup checks current PID, profile, Telegram state and browser tool registration. A stale health file cannot mark a different/dead process ready. Venv identity keeps dependency installs out of system Python. |
| Two pollers / another student can control bot | Isolated HERMES_HOME, owner binding via random expiring Telegram link, allow-all disabled, active webhook rejection, duplicate-gateway guard. Gateway env starts with allowed OS variables plus supported clone-local settings. Persisted runtime dotenv is sanitized before upstream reloads it; inherited personal adapters/open ACLs cannot enter the student gateway. Use a new bot token per student. |
| Wrong CLI arguments / working directory | `--plan` and `--project` aliases, directory/slug/current-project resolution, absolute workspace in installed skill. No forced Linux paths or custom CDP/WebSocket scripts. |
| Repeated word-count / per-shot approval | No word-count validator. Supplied scripts use automatic media timing. Script intake/selection records existing authorization; gallery Continue is the only later creative checkpoint. Internal take review remains mandatory. |
| Old Continue applies to new scene image | Gallery authorization is tied to displayed scene openings and reference file hashes. Selective regeneration invalidates affected selections and requires refreshed scene gallery. Motion-only corrections preserve unchanged image authorization while invalidating old take reviews. |
| Rate-limited gallery retries empty files | Multipart file handles rewind before an explicit Telegram 429 retry; successful batches save message IDs so an interrupted send skips completed batches. A connection failure can still be delivery-ambiguous; check chat before retrying. |
| Frozen/laggy edited video | Preserve matching native-fps H.264/yuv420p story frames and compare decoded frame hashes. Normalize only intro; no forced 24-to-30fps conversion, repeated scene stills or hidden speed changes. Different source formats stop with an actionable error. |
| Long audio gaps or speech doesn't fit | Conservative silence trimming and at most 1.2x speech compression. Recheck audible boundaries. If still too long, split the locked speech into feasible shots or obtain longer moving takes; never clip words or add frozen frames. |
| Unsuitable/3D reference conditions every image | Repeat the explicit flat 2D style in every character/creature prompt; inspect actual first reference before dependent shots. Empty rooms stay empty; each visible entity uses its own reference. |
| Bad take chosen by thumbnail / silent lip sync | Full in-browser playback of all four alternatives, observations and distinct URLs; only the selected valid take downloads. Native speech requires actual synchronized audio; narration/offscreen is the default. |
| Repeated generations after timeout/resume | Save provider job IDs/project URLs before moving on; reconcile pending jobs first. Bounded replacement batches. A timeout alone never permits a duplicate submission. UI job reconciliation remains the operator's responsibility. |

## Recovery order

1. Read `studio.py status`, the project's `checkpoint.json`, and private gateway health. Determine whether the failing layer is model, Telegram, browser transport, provider UI or media/format validation.
2. Retry one page action using a fresh snapshot. If the same failure persists or a transport cooldown begins, stop hammering the tool. Checkpoint the failed action and its actual provider job state.
3. Check only this clone's `.local/hermes-home/logs/gateway-stdio.log` and `gateway_state.json`. Logs may contain private URLs/messages; sanitize before sharing. Run runtime `manage.py health`. Registered tools do not prove an authorized Chrome connection; perform a harmless real browser action separately.
4. Resolve the specific cause: normal sign-in/extension consent for account issues; matching configuration/token for wrong profile; original provider project/job for queue state; rerun onboarding for missing dependencies. Never print envs, automatically reset global browser/Hermes state, or turn off TLS verification.
5. Resume from the latest real checkpoint. Reuse completed current artifacts and reviews. If a true blocker needs human action, explain that specific blocker once. It is not a per-shot creative approval.

Provider UI redesigns, exhausted credits, security challenges, expired sessions, model outages and network failures cannot be guaranteed away. There is no guarantee of zero future errors or unattended sign-in on a new student's machine.
