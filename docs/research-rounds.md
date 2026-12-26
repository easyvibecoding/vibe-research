# Record a research round and pick up the next one

Use a round when someone needs to resume from known results, failed approaches, or an exhausted search budget. From a clean checkout, start with a bounded [local lookup](local-lookup.md) using `python3 -B research.py focus TOPIC`. Query prior attempts and sources as needed. The complete validated context remains available explicitly:

```sh
python3 -B research.py round context median-of-medians --json
```

The JSON includes the topic question, round history, and the current registry entries for local claims and those cited in its history. Each claim supplies its scope and registered evidence. `next` lists candidate checks from rounds with no successor in this topic. When several branches are active, choose the check most likely to settle an outstanding question within its stated budget. Then carry out the check and record what happened.

## Lightweight notes at a pivot

For optional time limits and cross-agent verification, see [continue a bounded check](continuation.md).

Explore broadly while a question is open. When you change direction, pause, or hand off, you can use the existing round to leave just what someone needs to resume: what you tried, how far the evidence goes, and where to start next. Keep a failed approach if it helps someone avoid repeating it. No step-by-step reasoning or extra form is needed. Hitting a time or usage limit ends the attempt, not the question.

For example, an illustrative FIFO/LRU note could say: “Checked lengths 0–4 over three page labels with initially empty, two-slot caches; found no FIFO win in that range. Stopped at the budget limit, so the original question is unresolved. Next, check length 5.” That fits in the existing attempt, outcome, and next fields. The registered [ABACB witness](../research/fifo-vs-lru/README.md) is what settles the existence question, with 3 FIFO misses and 4 LRU misses. The stopped search does not.

If you have a checkable answer, you can try dropping or replacing one assumption, relation, or tool. State the claim or prediction that must survive *before* changing it, then try a boundary case or counterexample. On ABACB, keep the prediction that FIFO saves one miss under the same empty two-slot setup. If the simplified LRU model no longer refreshes recency on hits, both policies miss 3 times. The simplified model loses the distinction, so keep hit refresh for this explanation. That local check does not prove that the whole explanation is globally minimal. “Use as little structure as needed to explain the result” is an optional research heuristic, not a universal rule, a required step, or an account of how a model reasons. It need not narrow the exploration early.

See the [workflow DAG round](../research/workflow-dag-preservation/README.md) for a second example. It separates a finite reachability check from a weighted boundary case.

## Record the outcome

Save a round input as JSON.

| Field | Contents |
| --- | --- |
| `schema_version` | `1` |
| `id`, `previous` | A stable ID such as `my-topic:R002` and an existing earlier round ID in the same topic. A new branch can start with `previous: null`. |
| `goal` | A one-line `question`, exact `scope`, and `stop_condition` chosen for this round. |
| `attempts` | At least one entry with `method`, actual `scope`, `finding`, and `stop_reason`. Record useful dead ends and the part of a search completed before a limit. |
| `outcome` | `status` of `proved`, `refuted`, or `unresolved`, plus a `summary` and `claim`. Use a cited local result claim for a resolved outcome and `null` for an unresolved one. |
| `claims` | Existing claim IDs for reusable results, with any related findings and their evidence in the registry. An unresolved round can have an empty list. |
| `next` | The next `question`, `scope`, and `stop_condition`, or `null` when the branch is finished. |

For example, save this [counterexample](../research/median-of-medians/README.md) as `round.json` outside the topic.

```json
{
  "schema_version": 1,
  "id": "median-of-medians:R001",
  "previous": null,
  "goal": {
    "question": "Does the median of three group medians always equal the pooled median?",
    "scope": "Three triples of distinct integers.",
    "stop_condition": "Find a counterexample or prove equality for all allowed inputs."
  },
  "attempts": [{
    "method": "Compare the group medians with the fifth pooled element",
    "scope": "The registered three-triple witness.",
    "finding": "The group medians give 3 and the pooled median is 4.",
    "stop_reason": "The witness refutes equality in the stated scope."
  }],
  "outcome": {
    "status": "refuted",
    "summary": "The two medians can differ even with equal-size groups.",
    "claim": "median-of-medians:C001"
  },
  "claims": ["median-of-medians:C001"],
  "next": null
}
```

```sh
python3 -B research.py round record median-of-medians --from round.json --json
python3 -B research.py round context median-of-medians --json
```

The record is saved under the topic’s `rounds/` directory. A retry with the same contents reports the existing ID. A different record with that ID is refused. Review the output together with the topic evidence before committing them to Git. A later round can cite the same findings and continue from the earlier round ID. To read past claim and round versions together, use their corresponding Git checkout.

The recorded verdict and a claim's independent review are separate. Use the existing `verify` and `gate` workflow to assess coverage and paper readiness. Use `handoff` if a result is meant to answer an exact claim in another topic. The record and context commands read local records and registered claim data. The researcher or Agent chooses and carries out the next check. [Review workflow](review-and-release.md) · [Scoped claim handoffs](claim-handoffs.md).

## Assemble and review an exact multi-stage manuscript

Use the optional topic-local [`integration.json` example](../research/bipartite-odd-cycle/integration.json) when useful stages need to become one manuscript. Neither ordinary `check` nor open-ended rounds require it.

1. **Lock the question being answered.** Read `registry TOPIC:CNNN` and pin that claim's ID and `closure_sha256` in `main_claim`. The closure already includes the statement, scope, registered evidence and direct claim dependencies. When the question actually changes, use a new claim ID or a separate exploration round, rather than shifting a prior lock. An independent review always binds the complete current version.
2. **Record stages against registered artifacts.** Give each stage one local `claim`, an explicit `scope`, named `inputs` and `outputs`, and direct `requires` for stages whose outputs it consumes. Cite stage outputs in that claim's existing evidence list. Name one Markdown output as its `section` in the manuscript. Duplicate producers, unknown or implicit dependencies, and cycles are refused. Root inputs such as definitions need no producer. Scope text is reviewed by a person or separate Agent.
3. **Keep evidence roles distinct.** The `argument` role must address the exact locked claim. `certificate` covers specified instances and `finite` is a bounded cross-check. Neither can replace or become a prerequisite for the general argument. Keep a directed or otherwise changed claim in ordinary `round record`, or use the existing `handoff` if a separate claim needs an explicit argument back to the original. The tool does not infer equivalence, decide proof correctness, or promote a claim.
4. **Assemble and review the same bytes.** A deterministic standalone Markdown file and a review form are written to a new local directory. Give a fresh reviewer the assembled manuscript, the pinned artifacts and the existing replay instructions. The reviewer independently checks the fragile argument, checks certificate or finite scope, and records an explicit finding and pass/block decision for every stage and the manuscript. Preserve `subject` exactly. After checking provenance, accept only that exact canonical JSON digest. The tool compares the checked manuscript bytes, claim closure, stage scopes, contents and dependencies, and receipt. It does not authenticate reviewer identities.

~~~sh
topic=bipartite-odd-cycle
work=$(mktemp -d)
python3 -B research.py round assemble "$topic" --json
python3 -B research.py round assemble "$topic" --output "$work/bundle"
# An independent reviewer produces $work/review.json from bundle/review-request.json.
review_hash=$(python3 -B -c 'import sys; from pathlib import Path; from vibe.registry import digest,read_json; print(digest(read_json(Path(sys.argv[1]))))' "$work/review.json")
python3 -B research.py round accept "$topic" --manuscript "$work/bundle/manuscript.md" \
  --review "$work/review.json" --accept-review "$review_hash" --json
~~~

An accepted result says `accepted-scoped-integration` and `paper_gate: not-run`. It is not a replacement for a typed `verify` receipt, a resume checkpoint, or early and final paper reviews. The toolkit never invokes an assistant, installs dependencies, sends artifacts, or publishes. The graph case reuses reviewed-host replay for a trusted offline verifier. Do not use it for imported code. [Graph experiment and commands](../research/bipartite-odd-cycle/REPLAY.md).
