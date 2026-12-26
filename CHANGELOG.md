# Changelog

## v0.7.0-beta.1 — Local-first research lookup (prerelease)

- Add bounded incremental local `focus` search across selected topics, with exact IDs, short-text fallback, evidence locators and explicit omissions. The validated full round context remains unchanged.
- Add opt-in, version-pinned public arXiv source caching with offline-default lookup, content hashes, local text extraction, explicit unsupported/missing states and shared-writer coordination. No cached texts ship in the release.
- Add optional passive atomic progress checkpoints for deterministic long-running experiments. A completed batch or timeout is not proof acceptance.
- Shorten model-facing workflow guidance: native goals steer research; retained independent verification and pinned continuation/integration remain unchanged.
- Beta scope: new deterministic retrieval/checkpoint regressions, not a claim of improved model reasoning or token savings.

## v0.6.0 — Scoped research integration

- Assemble a multi-stage round against a locked claim. Keep the general argument, instance certificates, and finite checks separate, then bind an independent review to the exact assembled version. This does not run the paper gate.
- Add optional handoff notes for pivots, pauses, and budget stops, without adding round fields or tracking every step.
- Add a workflow DAG example that exhaustively checks reachability reduction on five ordered vertices and shows why the same deletion need not preserve a weighted waiting-time bound.

## v0.5.0 — Lean CI and research rounds

- Register exact Lean claims and toolchains in `lean-ci.json`. On the default branch, GitHub Actions compiles the selected proofs, audits proposition types and axioms, and retains a build report for each toolchain.
- Record a one-off Lean build report and archive its topic to preserve the verified scope outside the recurring schedule.
- Record proved, refuted, and unresolved research rounds and read their evidence, earlier attempts, and next questions through the CLI or JSON.

## v0.4.0 — Bounded replay and independent paper review

- Split read-only planning, bounded data replay with `--safe`, and trusted-host execution. Reviewed Python and Lean recipes now require `--trusted-host` as well as the reviewed plan digest.
- Add a deterministic FIFO/LRU paging backend, an independently checked shortest-trace experiment, and written proofs for the shortest-trace classification and diagonal gap threshold. Lean checks the separate one-slot equality and the conditional gap handoff.
- Add claim handoffs that record exactly which earlier claim a result bears on and what the argument establishes.
- Require two manuscript reviews before packaging a paper locally. The first checks the outline before drafting the abstract. The second reviews the exact candidate and supplemental PDFs. `draft --kind paper` now starts at the outline stage.
- Add `resume` checkpoints for the built-in paging replay, so a later session can check whether the recorded run still applies to its inputs and environment.

## v0.3.0 — International open-source launch

- English canonical documentation with Traditional Chinese and Spanish quickstarts. Localized CLI summaries, deterministic machine output, locale precedence tests, and a minimal environment record.
- Original accessible diagram and cover, citation metadata, MIT license, contribution and security policies, and standard-runner CI.
- Claim-to-artifact map and explicit evidence labels. Reissued independent receipts for the current verifier code while preserving the v0.2 record.
- Preserves reviewed replay, proof scope and axioms, readiness control, local paper drafts and offline full-manifest DOI planning.

## v0.2.0 — Independent verification and draft readiness

Cross-topic impact, typed review receipts, paper readiness, Lean type and axiom audit, local TeX/PDF, and offline DOI version comparison. [Pinned v0.2 acceptance record](https://github.com/easyvibecoding/vibe-research/blob/750721dc67a52b17d643784de45b6c04bededf26/docs/validation-v02.md).

## v0.1.0 — Reproducible first results

Python scaffold, structural check, opt-in replay, exact and computational examples, and the initial Codex, Claude Code, and Gemini CLI adapters.
