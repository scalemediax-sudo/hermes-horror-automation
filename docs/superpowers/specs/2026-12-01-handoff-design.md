# Planner/browser handoff design

## Intent
Make the selected Hermes production workflow consume the same project and locked work packet across CLI tools, controller helpers and browser validation. This repair follows the live diagnosis: a bare project ID failed six controller calls, and Flow's contenteditable inserted extra paragraph breaks that failed exact prompt equality.

## Approaches
1. Patch the individual controller path and prompt comparison locally. Smaller, but leaves different entry points interpreting the same inputs differently.
2. Share a small handoff contract across existing components. Recommended and selected under the user's instruction to fix the approach we judge best. The user delegated the choice and asked us to proceed, rather than hold another approval exchange.

## Design
- Keep the existing architecture, queues and provider adapters. Add one pure shared handoff module for project resolution, editor-text equivalence and typed precondition errors.
- A project slug, workspace-relative project path, absolute project directory and absolute plan path resolve to the same existing plan beneath the configured projects root. No fallback to another project, traversal outside that root or auto-creation.
- Preserve current lifecycle fences after resolution. A valid old project must still fail if it is inactive.
- Compare editor text by collapsing only presentation whitespace (ASCII spaces/tabs/newlines and NBSP). Preserve every other character, word order, punctuation, case and Hindi text. Stored prompts/scripts and their hashes are unchanged. This is not fuzzy matching.
- Use that comparison for preparation, raw submission preconditions and observed job prompt correlation. Existing digest checks remain exact.
- If the current composer already contains equivalent text and correct references, do not fill it again. If wording differs, fill the original compiled prompt once, then re-observe.
- Return stable error codes and specific controlled explanations for project/formatting preconditions. Never expose raw exception payloads or claim an async/provider failure without evidence.

## Constraints and completion
No generation requests, paid tests, ledger resets, original-file changes, browser-profile changes or approval bypasses. Preserve five-second accepted-job spacing, reference-first waves, technical provenance, unknown-submission protection and owner gallery decisions. Ingredient/job DOM identity extraction remains a separate live mapping limitation and is not declared fixed by this repair.

Tests must reproduce both observed failures through the real public entry points. Read-only live comparison must confirm that the actual editor text matches the compiled packet under the new rule. Offline success alone is not proof of a successful provider submission.
