# Design references and next work

Vibe Research is a lightweight workflow toolkit for small reproducible results, not a repository of papers, a review venue, a proof assistant, or a hosted reproducibility platform. These comparisons explain design choices. They do not imply affiliation or evaluation by those projects.

| Primary example | What is analogous | Adopted here |
| --- | --- | --- |
| [OpenAI's mathematics release and revision protocol](https://openai.com/index/sharing-ai-progress-in-mathematics/) | Result families and revisions need citations tied to exact versions. Their repo shares mathematical results; this one provides tooling and small fixtures. | Stable claim IDs plus commit-pinned citations, claim-to-artifact links and explicit current versus historical receipts. |
| [ACM SIGSIM artifact evaluation](https://sigsim.acm.org/conf/pads/2024/blog/artifact-evaluation/) and [ACM policy](https://www.acm.org/publications/policies/artifact-review-and-badging-current) | Artifact availability, artifact functionality and independent results validation are separate questions. A command should identify what result it checks. | Plain-language evidence labels and an [exact artifact/replay map](evidence-map.md). No official badges or external assessment claims. |
| [The Turing Way on reproducible environments](https://book.the-turing-way.org/reproducible-research/renv/) | Software environments and computational details matter for reproducibility. A broad handbook is useful without importing all of its infrastructure. | A minimal, shareable `environment` snapshot, plus fixture seeds, protocols, limitations and explicit optional-tool versions. No personal environment dump. |
| [Lean's proof validation reference](https://lean-lang.org/doc/reference/latest/ValidatingProofs/) | An axiom audit helps establish precisely what Lean checked. It is not evidence that an informal claim matches the formal statement. | The pinned exact type, axiom allowlist and whole-theorem versus lemma gate. The review of informal correspondence stays separate. |

## Priorities and falsifying tests

| Priority | Remaining gap | One good negative test |
| --- | --- | --- |
| High | The [data runner](runners.md) does not execute imported code. Other algorithms that require a program still need separately managed isolation; the trusted-host path is not a sandbox. | Tests reject host fallback when a data handler is missing, protect the plan-only path from execution, and check limits using benign fixtures. Before adding a sandbox, test the advertised filesystem and network boundaries with synthetic inputs. |
| High | A verified fixture does not establish independent replication on new data or a different implementation. Third-party formal dependencies and external benchmark environments are not covered by the bundled checks. | Already tested: a wrong metric, stale dependency or changed Lean type with a valid-looking ID is rejected. Before claiming replication, use an independently built checker and intentionally supply a subtly different protocol that has to be rejected. |
| Medium | Translated quickstarts and CLI summaries exist, but the complete technical corpus and automatic adoption by every coding agent are not validated. | Already tested: unsupported locales fall back, and locale changes cannot mutate JSON or replay digests. For each declared new live agent, start it on a clean checkout and require it to report a rejected readiness gate in the requested language without translating IDs. |
| Later | A machine-readable package export could improve interoperability. No [RO-Crate conformance](https://www.researchobject.org/ro-crate/) is claimed. | Before advertising a format profile, reject a manifest that points to a missing artifact or incorrect file digest. |

The first pass favors small portable evidence records over heavier packaging, badges from outside organizations, or an always-running service.
