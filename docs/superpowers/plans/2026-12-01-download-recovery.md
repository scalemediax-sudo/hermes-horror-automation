# Flow Download Recovery Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Reconcile originals delivered despite missing tool events and avoid intermediate image approvals.
**Architecture:** A bounded filesystem delivery check supplements browser evidence, without replacing asset provenance or submission guards. Queue instructions and stage-specific prompt constraints express the existing workflow.
**Tech Stack:** Python standard library, existing ffprobe/Pillow validation, PowerShell, selected Chrome tools.
**Spec:** docs/superpowers/specs/2026-12-01-download-recovery-design.md

## Global Constraints

- No new media generation, credentials, cookie access, provider switch or browser/profile replacement.
- Keep five-second acceptance spacing, technical checks, script and gallery decisions.
- Keep current user project and dirty test-install edits intact.

## Review Focus

- A completed browser click may have delivered an original even without an event.
- An old, ambiguous or partial image must never be imported by inference.
- File delivery is distinct from provider/job provenance.
- Internal missing evidence must not become another creative approval question.
- Current compiled plans must not be mutated by a prompt-builder update.

### Task 1: Original file delivery

Files: create runtime/download_delivery.py and verification/adaptive/test_download_delivery.py.
Interface: capture(directory) -> baseline; reconcile(baseline, expected_dimensions=None) -> changed stable image candidates, never ready-to-import evidence. CLI capture/inspect uses an explicit baseline path.
- [ ] Write regressions for unchanged, new, overwrite, ambiguity, incomplete and HTML files; observe RED.
- [ ] Implement bounded directory checks, full decoding, dimensions, hashes and no automatic registration; observe GREEN.
- [ ] Document normal menu download and recovery in the authoritative skill.

### Task 2: Image-stage contract

Files: runtime/submission_queue.py, runtime/visual_prompts.py, skills/horror-studio/SKILL.md, docs/adaptive-browser.md.
- [ ] Write failing tests for owner_action_required=false and studio-only character instruction.
- [ ] Implement the contract and prompt override without altering approved plans; run regressions.

### Task 3: Verify and synchronize

- [ ] Run the full adaptive suite and a live existing-original delivery check.
- [ ] Obtain one fresh branch review, address important findings, verify again.
- [ ] Commit/push authorized changes; update idle test clone without touching local edits or project files.
- [ ] Apply recovery, restart, verify health and source/installed skill equality. Report live limits honestly.
