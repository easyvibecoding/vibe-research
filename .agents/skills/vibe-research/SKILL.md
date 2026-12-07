---
name: vibe-research
description: Turn a one-line research question into a scoped, independently checkable first result in this repository, or audit or replay an existing topic. Use when the task asks for a witness, a bounded experiment, a derivation, a negative result, or a precisely scoped evidence check. Not for routine framework maintenance.
---

Read `docs/contract.md` from the repository root before starting a research topic. It defines the shared workflow, artifact format, and opt-in replay. Use `research.py` and keep the user's topic, evidence and unresolved limits together. Report the claim ID, evidence path, actual results of check and replay, and what remains unverified.

For handoff, formal checks, independent review, or drafting, use `docs/review-and-release.md`. Keep the fast check distinct from evidence review. Report blocked gates and checked scope; never treat a lemma or a local draft as a published, fully verified result.

For a multi-stage result, use the existing `round` entry points in `docs/research-rounds.md`. Keep exploratory branches out of the locked argument unless there is an explicit handoff. An accepted integration review does not clear the paper gate.

Follow the user's response language as described in `AGENTS.md`. Use the localized CLI summaries for the user, but never translate recorded evidence or replay inputs and outputs.

Start with the read-only plan. Use `--safe` for supported data; do not run imported code as a fallback. See `docs/runners.md` before trusted-host execution.
