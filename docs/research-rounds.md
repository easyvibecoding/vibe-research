# Record a research round and pick up the next one

Use a round when someone needs to resume from known results, failed approaches, or an exhausted search budget. From a clean checkout, start with the selected topic's context.

```sh
python3 -B research.py round context median-of-medians --json
```

The JSON includes the topic question, round history, and the current registry entries for local claims and those cited in its history. Each claim supplies its scope and registered evidence. `next` lists candidate checks from rounds with no successor in this topic. When several branches are active, choose the check most likely to settle an outstanding question within its stated budget. Then carry out the check and record what happened.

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

The recorded verdict and a claim's independent review are separate. Use the existing `verify` and `gate` workflow to assess coverage and paper readiness. Use `handoff` if a result is meant to answer an exact claim in another topic. The two round commands read local records and registered claim data. The researcher or Agent chooses and carries out the next check. [Review workflow](review-and-release.md) · [Scoped claim handoffs](claim-handoffs.md).
