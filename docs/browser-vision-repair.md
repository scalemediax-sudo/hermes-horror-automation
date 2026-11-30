# Browser screenshots and bounded recovery

## Observed failure

On 2026-11-30, the running gateway had background element input enabled. Its configured model was `nvidia/nemotron-3.5-super-vl-120b-a12b` with vision enabled in configuration. Recent logs showed repeated locator calls followed by three mouse and one global-keyboard rejection because the controlled page was hidden. No composite controller calls appeared in that inspected log section. This is evidence of that attempt, not every run.

Pinned Hermes MCP dispatch cached screenshot image blocks and returned `MEDIA:<file>` text. The tool executor already supports `_multimodal` image envelopes, but the screenshot handler did not use them. This means the screenshot call alone did not provide model-visible pixels; a separate vision-tool read could still have supplied them. We did not establish that the model never saw images elsewhere.

## Repair

- Browser screenshot responses now use Hermes's existing multimodal result contract: text plus inline image content. No browser screenshot MEDIA tags are emitted to Telegram by this path. Other MCP tools retain their current response format.
- Invalid or oversized screenshot payloads fail explicitly; no visual coordinates may be inferred from a missing image.
- Hidden-page coordinate recovery returns `foreground_required`, `stop_recovery`, a checkpoint requirement and a concrete resume condition. Instructions end this recovery episode instead of encouraging repeated focus attempts. This is structured guidance; it is not a replacement for the agent's global iteration limit.
- Normal element clicks/fills still do not require focus. Unknown submissions remain unknown until reconciled. No synthetic clicks, tab resets or reference substitutions were added.

## Verification and limits

Regression verification extracts the actual pinned handler from a temporary copy, applies the patch twice, compiles it and executes it with an isolated MCP session. The pre-fix handler returned a MEDIA string; the patched handler returns the exact image bytes through the multimodal envelope. Tests also exercise invalid/truncated images, ordinary response compatibility and hidden-page recovery guidance. The real pinned image-stripping fallback preserves the missing-pixels warning and structured evidence after rejecting image content. All 69 offline checks passed. No live browser or paid media operation is part of these tests.

Run all checks from the repository root with `python -m unittest discover -s verification/adaptive -t . -v`. To include the pinned handler integration check, set `HERMES_MCP_SOURCE` to this clone's `.local/runtime/hermes-agent/tools/mcp_tool.py` first.

Existing installs receive the patch through `apply-recovery.ps1` and an idle gateway restart. Do not restart an active agent or discard its pending scene reservations. Git pull alone does not replace imported Python code. Startup health reports `browser_screenshot_multimodal`.

Unverified: the provider's acceptance of image-bearing tool messages on the actual NVIDIA endpoint, live background Flow actionability, and the current Flow metadata mapping for autonomous dispatch. Desktop-only demonstration does not prove these paths. The screenshot repair improves the observation channel; it does not make Codex and Hermes the same model or guarantee successful clicks on every site.
