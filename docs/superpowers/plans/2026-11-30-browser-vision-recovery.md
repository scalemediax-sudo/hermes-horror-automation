# Browser vision and recovery repair

Goal: give Hermes actual screenshot pixels through its existing multimodal tool-result contract, and prevent hidden-page fallback guidance from becoming an endless restore/click loop.

Evidence: pinned MCP handler converts image blocks into MEDIA file tags; Hermes tool executor accepts `_multimodal` envelopes. Recent logs show repeated foreground-only mouse/key rejections after locator timeouts. Installed model is configured as vision-capable. Current Flow metadata extraction remains unverified and must not be presented as working.

1. Add regression tests executing the patched pinned MCP handler with a fake browser session. A screenshot must reach the model as image content, preserve text, and never produce Telegram MEDIA tags. Non-screenshot results retain the existing contract. Apply patches twice and compile.
2. Implement a small screenshot-envelope adapter and narrowly integrate it into pinned MCP dispatch. Validate image bytes, bound payload size, and preserve structured evidence. Do not change browser permissions or synthesize clicks.
3. Add structured foreground-blocked guidance that explicitly ends recovery until the user restores the window, rather than encouraging more clicks or focus navigation. Verify element input remains independent of focus.
4. Run offline checks, review the changes, push the repository update. Do not overwrite the student's unrelated local modifications, delete reservations, or claim a live Flow generation succeeded.

Live installation restriction: the user previously requested GitHub updates for their own testing. No live installation mutation/restart unless separately authorized. Read-only diagnostics are allowed.

Execution ruling: the current request to "execute everything and fix" authorizes applying the completed repair to the existing idle installation, without cloning, paid media generation or altering project assets. Recheck active_agents through the existing stop guard; never interrupt an active production turn. Keep unrelated student edits intact.
