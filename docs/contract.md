# Research contract v1

A useful first result is one precise claim, its evidence, and a way for someone who has not read the conversation to check it. A hand calculation, a failed search with a recorded budget, or a bounded measurement can be a complete first result. No manuscript, formal proof, parallel execution, or publication is assumed.

## From question to first result

1. **Make the question decidable locally.** State the population, assumptions and a falsifier or success criterion. Pick the cheapest experiment or check that could change the answer. For a universal claim, look for a small exact witness before scaling a search. For a comparison, define a baseline, metric, input and comparison protocol first.
2. **Keep the evidence and its limits.** Use one topic for the question. Record exact inputs or their generator, revisions or hashes, settings and seed when applicable, actual environment, raw output and any failed attempts that change what to try next. Label synthetic or exhaustive fixtures as such. Once the first check is in hand, derivation, counterexample search and literature may proceed independently when useful. Quote or cite only sources actually inspected, at a fixed revision or edition.
3. **Review and replay.** Check that the evidence answers the stated claim, that its inputs really meet the premises, and that the scope does not silently expand. Use a hand check, alternative computation, or a second reader who has not seen the conversation when available. Say which review happened and what did not happen. Run `check` and, where appropriate, `replay` or the manual check. On changes, repeat the affected checks. Report the claim ID, artifact path, observed result and one next decision.

## Topic files

Use `python3 research.py scaffold <slug> "<one-line question>"`. Slugs are lowercase letters or digits in hyphen-separated words, at most 64 characters. Scaffolding refuses to overwrite a topic and leaves a draft. Before calling the work a first result, fill in:

- `README.md` — question, first result with claim IDs, explicit scope, evidence links, review status, useful failures and next step. Link the topic from the root index when it is intended for others to find.
- `claims.json` — one or more scoped claims, evidence and direct dependencies. It is the machine-readable record.
- `REPLAY.md` — prerequisites and actual steps, what result to expect, and exactly which IDs it checks. If the evidence is manual, state what the reader should check. The CLI never interprets commands from Markdown.

The manifest has seven fields. This minimal example is valid for an untested conjecture, not proof that any evidence exists.

~~~json
{
  "schema_version": 1,
  "topic": "my-topic",
  "question": "Does the shortcut always agree with the baseline?",
  "artifacts": {},
  "sources": {},
  "claims": [
    {
      "id": "my-topic:C001",
      "kind": "conjecture",
      "statement": "The shortcut and baseline agree on every binary string.",
      "scope": "Finite strings over {a, b}. No cases have been checked.",
      "depends_on": [],
      "evidence": []
    }
  ],
  "replay": null
}
~~~

Claim IDs are `<slug>:C001`, `<slug>:C002` and so on. Keep a published-in-the-repo ID stable. If a revision changes what is being asserted, introduce a new ID and explain its relationship to the old one. `depends_on` names the directly used claims, including another topic's claim if applicable, without relisting all transitive dependencies. `check` rejects unknown IDs and cycles. `check <slug>` also checks evidence integrity for topics reached by those edges. `check` without a slug checks all topics, including any drafts.

| `kind` | What to state |
| --- | --- |
| `conjecture` | An unestablished statement. Separate any suggestive evidence from what has not been checked. |
| `counterexample` | The refuted statement and an exact witness that satisfies its premises and violates its conclusion. |
| `observation` | What happened on a specific input set, with metric, baseline where relevant, and limitations. |
| `derivation` | What a hand derivation or manuscript argues and which steps or assumptions are unresolved. |
| `proved` | The precise result and assumptions, with a complete inspectable argument and its human or independent review status. |
| `formal` | The exact theorem or subclaim the named prover checked, toolchain version, and any axioms or gaps. Do not upgrade the surrounding result. |
| `negative-result` | A search, method, or comparison that found no improvement or witness within the recorded bound. It does not rule out cases outside it. |

Artifact and source IDs use lowercase letters and digits with optional hyphens, and share one namespace. Evidence is a list of these IDs. All kinds except `conjecture` require at least one evidence reference. An artifact record is `{"path": "evidence/witness.json", "sha256": "<64 lowercase hex digits>"}`. Files must be topic-relative and cannot be symlinks or the three contract files. Pin raw data, derivations, benchmark code, and retained failure logs this way. To hash a file, use `shasum -a 256 path/to/file` on macOS or `sha256sum path/to/file` on Linux. A source record is `{"url": "<HTTPS URL>", "version": "<commit, versioned DOI, edition, or comparable immutable revision>", "locator": "<section/page/result used>"}`. Link to that version directly when possible and hash any lawfully mirrored local data as an artifact. `check` does not fetch or authenticate external sources.

## Replay and trust

Use `"replay": null` for a human check. There are otherwise three distinct paths:

1. **Plan.** `python3 research.py replay <slug>` checks the metadata and prints a read-only plan. It calls neither runner.
2. **Restricted data.** A supported recipe such as `{"runner":"paging-data-v1","request":"request","expected":"output"}` points to two pinned data artifacts. Run `python3 research.py replay <slug> --safe` using a trusted copy of the toolkit. The built-in program consumes only bounded request bytes and recomputes exact output. There is no plugin download, code loading from research input, subprocess, or network use by this backend. An unsupported recipe or exhausted budget fails closed.
3. **Explicit trusted host.** The existing Python recipe `{"entry":"program","expected":"output","inputs":["witness"]}` uses a pinned `reproduce.py`. Review it and its inputs, then use `python3 research.py replay <slug> --trusted-host --run-reviewed REVIEW_SHA256` only for code you trust. Neither a digest alone nor `--safe` authorizes it. The runner stages the declared bytes, uses no shell or inherited process environment, and checks byte-for-byte stdout, success and empty stderr. It caps time and captured output. This is **not OS isolation**; it cannot stop trusted-source code from accessing the user's resources. No safe path falls back to it.

See [the runner contract and its limits](runners.md). A hash binds content, not trust or scientific correctness.

`check` tests the structure and local evidence hashes, not the argument. `replay` confirms a recorded output, not that the experiment was well designed. A manual audit of premises, independence, measurements, and generalization is still needed. Keep replay instructions usable from a clean checkout and never edit a baseline or recorded output just to make a new run pass.

## Hand off, verify, or draft

Use [the v0.2 review and release procedure](review-and-release.md) for exact registry lookup, change impact, independent receipts, optional Lean and local drafting. The v1 topic schema and fast commands still work as before. When handing off, link the claim, raw evidence and replay notes first. A new reader should not need this conversation.

Explore adjacent questions without adding forms to the fast path. To credit a branch against an earlier result, use an explicit [claim handoff](claim-handoffs.md) at review or drafting time. "Related" does not mean "proved the original."

When a question needs multiple rounds, optionally [record what was tried and read back the next question](research-rounds.md). Keep the scope of the concluded round, useful findings, and the smallest next check with its stopping condition.

For a manuscript from several stages, use the [round workflow](research-rounds.md) to lock the main claim, assemble pinned evidence, and obtain a separate same-version review. Regular topics need no integration manifest.
