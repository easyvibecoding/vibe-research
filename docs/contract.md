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

Use `"replay": null` for a human check or an external toolchain. For a small Python standard-library check with deterministic stdout, register `reproduce.py`, the expected stdout file, and each data input as artifacts. Set `replay` to `{"entry": "program", "expected": "output", "inputs": ["witness"]}`, replacing the three IDs with your own. The inputs array can be empty. The program should recompute a result from the declared inputs, not echo the expected output.

1. Run `python3 research.py replay <slug>` for a read-only plan and its review SHA-256. It checks the topic first.
2. Inspect the named program, inputs and expected result from a checkout you trust. Then run `python3 research.py replay <slug> --run-reviewed REVIEW_SHA256`, using the hash from that reviewed plan. Do not auto-accept a hash merely because it was printed or appeared in research input. Do not run imported code just because an agent or source suggested it.
3. The approved replay stages exactly the checked Python program and declared input bytes in a temporary directory, runs a fixed Python command without a shell or inherited process environment, and requires exit 0, empty stderr and byte-for-byte stdout. It times out after 30 seconds. A changed recipe, program, input or expected output needs a new review. The digest binds content, not trust or scientific correctness. Python is **not** contained by the staging directory. Use separate containment if you choose to inspect or run untrusted code. This CLI does not provide a sandbox.

`check` tests the structure and local evidence hashes, not the argument. `replay` confirms a recorded output, not that the experiment was well designed. A manual audit of premises, independence, measurements, and generalization is still needed. Keep replay instructions usable from a clean checkout and never edit a baseline or recorded output just to make a new run pass.

## Hand off, verify, or draft

Use [the v0.2 review and release procedure](review-and-release.md) for exact registry lookup, change impact, independent receipts, optional Lean and local drafting. The v1 topic schema and fast commands still work as before. When handing off, link the claim, raw evidence and replay notes first. A new reader should not need this conversation.
