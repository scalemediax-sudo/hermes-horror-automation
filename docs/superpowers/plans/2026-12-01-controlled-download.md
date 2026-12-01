# Controlled Downloads Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for inline implementation and a fresh final review.

**Goal:** Give Hermes one verified original-download tool and prevent direct completion-record edits.
**Architecture:** A fixed existing-session browser routine supplies selected-media evidence; a locked Python journal owns delivery reconciliation, existing importer invocation and queue completion. A central production-dispatch guard routes only approved CLI arguments and planning writes.
**Tech Stack:** Python, pinned Hermes dispatcher/MCP, existing Playwright extension, Windows.
**Spec:** docs/superpowers/specs/2026-12-01-controlled-download-design.md

## Constraints
- No new media generation, credentials, provider changes or browser replacement.
- Keep existing validator and active-project fences; never trust a filename alone.
- Preserve user edits and registered originals; no forced clicks or private endpoint retrieval.

## Review focus
- Missing download events and an interrupted download must not cause duplicate clicks.
- Wrong media, prompt, stale plan, partial/ambiguous file or forged completion must fail closed.
- All model tool execution paths, including deferred tool calls, need the production guard.
- Shell quoting/aliases and Python inline code must not bypass record protection.
- An approved plan cannot be rewritten through a nominal planning file operation.

## Task 1 — Verified download operation
- [ ] Add RED tests for wrong context, missing events, idempotency, ambiguity and registration failure.
- [ ] Implement runtime/original_download.py and fixed browser routines; register horror_download_asset in the existing MCP bridge.
- [ ] Reuse the original importer, durable intent, file decoding/digest and locked queue completion; verify GREEN.

## Task 2 — Production record ownership
- [ ] Add RED tests for direct patches, inline Python, shell separators, approved-plan edits and allowed CLI routing.
- [ ] Implement runtime/production_tools.py and a narrow idempotent pinned dispatcher hook; configure startup/apply recovery and authoritative skill.
- [ ] Verify forbidden requests cannot reach handlers and safe workflow commands still work.

## Task 3 — Independent verification
- [ ] Run full adaptive suite and fresh branch review; fix important findings.
- [ ] Commit/push, update only idle test clone, preserve its user changes, restart and verify tool registration.
- [ ] Ask Hermes to re-download one existing output with refresh=true, monitor its actual tool result and validate saved proof. No new generation.
- [ ] Record actual result and limits; do not substitute a Codex browser walkthrough for the Hermes test.
