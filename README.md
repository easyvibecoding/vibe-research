# Vibe Research

**English** · [繁體中文](README.zh-TW.md) · [Español](README.es.md)

![Vibe Research — turn questions into checkable results. The illustrated ledger connects a claim, evidence, and review.](docs/assets/cover.svg)

**A small, open-source Python toolkit for reproducible research with humans and coding agents.** Turn one question into a scoped claim, versioned evidence, and a verification path that another person can follow without the original chat. Start with a counterexample, a bounded experiment, or a research note. A paper is optional.

[![Core tests](https://github.com/easyvibecoding/vibe-research/actions/workflows/ci.yml/badge.svg)](https://github.com/easyvibecoding/vibe-research/actions/workflows/ci.yml) · [MIT license](LICENSE) · [v0.7.0-beta.1](CHANGELOG.md) · Python 3.10+ · standard library only · [Use this template](https://github.com/easyvibecoding/vibe-research/generate)

## Run your first result

Can an empty FIFO cache ever miss **less** than an empty LRU cache of the same size? At capacity two, **ABACB** yields 3 FIFO misses and 4 LRU misses. At capacity three, the shortest witness is no longer unique: both **ABACDB** and **ABCADB** work. [Inspect the finite search and the general proof.](research/fifo-lru-shortest/README.md)

~~~sh
git clone https://github.com/easyvibecoding/vibe-research.git
cd vibe-research
python3 research.py check fifo-lru-shortest
python3 research.py replay fifo-lru-shortest
python3 research.py replay fifo-lru-shortest --safe
~~~

The first two commands only read the metadata and pinned files. The third recomputes the finite result using a built-in **data-only** backend, not a program from the topic. A missing or unsupported backend fails closed. Python and Lean source need distinct, explicit trusted-host authorization; that mode is not a sandbox. [Runner boundaries](docs/runners.md).

Start your own topic with `python3 research.py scaffold my-topic "What result would change my mind?"`. No install step, model account, API key, or network access is needed for the core after cloning.

## Local-first research (beta)

Use a small context rather than loading a whole history. The beta adds local lookup and source reuse without changing proof acceptance:

~~~sh
python3 research.py focus workflow-dag-preservation
python3 research.py focus workflow-dag-preservation --query reachability --kind attempt
python3 research.py source-cache fifo-lru-shortest
~~~

[Local lookup, optional source downloads, and passive checkpoints](docs/local-lookup.md). The public example may report an unsupported source; only pinned modern arXiv versions are eligible for automated retrieval. Search and cached sources are aids, not proof. Existing continuation locks, independent review, and the gate still apply. A timeout remains unresolved.

## From evidence to a draft

![Four steps: scope a claim, pin the evidence, review it independently, and prepare a local draft only after the gate passes.](docs/assets/workflow.svg)

1. **Scope.** Write a falsifiable claim and make its assumptions visible.
2. **Pin.** Keep the inputs, output, direct dependencies, and limits with the claim ID. Use `registry` for exact lookup and `impact` to see which receipts go stale after a change.
3. **Review.** `check` validates structure and integrity, `replay` compares outputs using the selected runner, and an independent `verify` receipt records what someone actually checked. These are different kinds of evidence.
4. **Draft locally.** `gate` requires fresh accepted receipts. Optional Lean checks the exact proposition, not the surrounding prose. Only papers add [body review before the abstract and exact PDF review](docs/paper-review.md) before a local packet. Nothing automatically publishes.

After an interruption, [resume a bound safe replay](docs/resume.md) without guessing whether an external effect happened.

Between research rounds, use [`round record` and `round context`](docs/research-rounds.md) to keep completed checks, useful failures, and the next question available to another researcher. For a timed handoff, [pin the claim and verifier across agents](docs/continuation.md).

Opt formal experiments into [Lean CI](docs/lean-ci.md) to compile and audit their registered propositions on the default branch. For a completed one-off experiment, preserve the build report and mark the topic archived in the catalog.

| Result | What you can check |
| --- | --- |
| [Integer median counterexample](research/median-of-medians/README.md) | Three triples refute equality with the pooled median. |
| [Seeded computational benchmark](research/controlled-search/README.md) | 186 versus 140 character comparisons on three pinned synthetic inputs. Not timing. |
| [Independent handoff](research/search-handoff/README.md) | Which method meets the same fixture's operation budget, with accepted dependency evidence. |
| [Paging-gap exploration](research/fifo-lru-gap/README.md) | A free branch, a falsified extrapolation, and a handoff to just the original minimum-length claim. [The diagonal follow-up](research/fifo-lru-gap-diagonal/README.md) proves the next threshold. |
| [Lean proof fixture](research/lean-add-zero/README.md) | Whole theorem, supporting lemma, and explicit assumptions under a pinned Lean version. |
| [Bipartite graph integration](research/bipartite-odd-cycle/README.md) | A locked theorem, different evidence scopes, and a [same-version manuscript review](docs/research-rounds.md). |
| [Workflow DAG round](research/workflow-dag-preservation/README.md) | Reachability survives an edge deletion, but a minimum waiting-time bound does not. |

See the [claim-to-artifact map](docs/evidence-map.md) for the exact inputs, expected outputs, environment, and replay links. The framework checks what it can reproduce. It cannot authenticate reviewer identities, infer scientific truth from a checksum, or generalize an experiment's scope.

## Languages, agents, and documentation

Use the README language links above, or change the CLI interface with `--lang en`, `--lang zh-TW`, `--lang es`, or `VIBE_RESEARCH_LANG`. Locale detection and fallback are documented. JSON, claim IDs, hashes, and recorded data do not change with language. [Language coverage and precedence](docs/localization.md).

Codex, Claude Code, Gemini CLI, and other agents can all start from [AGENTS.md](AGENTS.md). Codex additionally discovers a repo-local Skill. The CLI also works without an agent. See [current runner verification](docs/validation-v04.md) and the [v0.3.0 release test matrix](docs/validation-v03.md) rather than assuming all agents or platforms were exercised.

[Research contract](docs/contract.md) · [Scoped claim handoffs](docs/claim-handoffs.md) · [Review, Lean and local release](docs/review-and-release.md) · [Design references and remaining gaps](docs/design-notes.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Citation](CITATION.cff)
