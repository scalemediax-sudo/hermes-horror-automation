# Background input: cause, reproduction and fix

Date: 2026-11-30. Scope: stop normal browser-element actions from stealing the user's selected tab or failing solely because another tab/app has focus. No media generation, live gateway restart or installation mutation was used for this investigation.

## Root cause and pattern comparison

`runtime.browser_visibility.ensure_visible` previously listed the MCP-controlled tabs, selected its current tab on every input, then required both `document.visibilityState === visible` and `document.hasFocus() === true`. The pinned Playwright MCP 0.0.86 implementation of selectTab explicitly calls page.bringToFront. Both patched raw Hermes input and ExistingPort used this check. Flow prepare/intended_context imposed the same foreground condition independently.

A diagnostic fake session reproduced all layers: visible/focused passed; a visible page with another app focused failed; a hidden page with another Chrome tab selected failed. Every case issued browser_tabs select first. This establishes an application-enforced focus restriction, not a Google generation error or proof of a dead extension.

The pinned upstream Context keeps its own `_currentTab`. Normal defineTabTool calls use ensureTab and that controlled page; selectTab is the explicit operation that brings it forward. Ordinary Chrome user tab selection is not the same as changing MCP's selected target in this implementation. Browser type uses a locator fill. Page close can change the MCP target, so controller site/project checks remain essential.

Hypothesis: applying foreground checks only to pointer/global-keyboard recovery, and removing automatic tab selection plus the duplicate controller focus requirement, allows page-scoped actions while retaining the correct project and foreground safety for fallback.

## Implemented change

- Normal element clicks/fills no longer call an activation/focus preflight. They use the already controlled MCP page; they do not select the user's active tab as a new target.
- Flow still requires the correct allowed origin, project, exact prompt, references and unambiguous enabled/unobstructed element. Hidden/unfocused document state alone is no longer a rejection.
- Pointer-coordinate and global-keyboard recovery checks visibility/focus without selecting or raising a tab. Missing focus means no input; no silent foreground takeover.
- Screenshot/mouse fallback requires visible/focused evidence both before and after capture. Existing unknown-submission and duplicate protections remain.
- The existing pinned Hermes patch upgrades old guards idempotently when explicitly applied. Health reports background_element_input, automatic_tab_activation=false and foreground_pointer_guard. A Git pull does not update an already loaded gateway.

## Evidence and limitations

Six focused regression checks were run before and after the fix: four reproduced failures before the change, and all six passed afterward. They cover no automatic tab selection, no focus probe for element input, hidden bound-project submission, wrong-project rejection, no pointer fallback on a background page and blocked coordinate input without focus. The full offline suite passes 64 checks.

The upgrade was applied twice to a temporary copy of the actual pinned installed Hermes source, which compiled and was unchanged by the second application. The source installation itself was byte-checked unchanged. No credentials were read.

This proves removal of our own blocking/activation behavior and guarded routing. It does not prove Flow/Vibes rendering, downloads or locator stability on every inactive/minimized page. Live background verification remains pending; current chat previously lacked direct browser-extension access, and native desktop clicks are not a valid substitute for that test. No guarantee of unattended operation, no requestAnimationFrame/browser-throttling workaround and no changes to Chrome security settings are included.

Keep the controlled provider tab open while working in other tabs. Intentional provider/tab switching during setup can still activate a tab once. Native file dialogs and desktop/mouse recovery may still need a brief user foreground step; pause those operations instead of interfering with their work. Do not deliberately minimize Chrome until that case has been separately verified.
