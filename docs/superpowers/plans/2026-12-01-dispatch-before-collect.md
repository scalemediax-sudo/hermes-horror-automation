# Dispatch Before Collection Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans inline.

**Goal:** Submit a dependency wave before downloading its originals.
**Architecture:** Existing queue exposes generation-in-flight, generation-waiting and collection phases; controller observation frees capacity without requiring file import. Download transaction enforces that contract.
**Tech Stack:** Python, existing queue/controller and original-download tool.
**Spec:** docs/superpowers/specs/2026-12-01-dispatch-before-collect-design.md

## Constraints and review focus
- Keep five seconds from observed acceptance and the configured actual-capacity bound.
- Never equate output readiness with verified original registration.
- Unknown/stale/failed jobs must not unlock later waves or duplicate input.
- No paid live generation in this change; existing originals and saved test reports remain intact.

## Tasks
- [x] Write failing regressions for early collection, completed-media capacity, and all-output readiness.
- [x] Add queue phase and in-flight contract; update controller completion observations and download gate.
- [x] Update authoritative workflow; run adaptive suite and review code against dependency/unknown-job invariants.
- [x] Push and update idle test installation, verify registered tools and instruction hashes; report live download proof separately from offline batch checks.
