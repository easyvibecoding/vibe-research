# Explore freely, transfer an exact claim

Use the normal scaffold, notes, and evidence files during exploration. A new question can be rough, change assumptions, turn into a counterexample, or remain a standalone result. There is no required handoff form, reviewer or extra replay step until you want to credit a result against an earlier claim.

At that point, name the **source**, the exact **target**, and a third ordinary **bridge claim** in the source topic. Split a bundled target into new atomic IDs when only one piece follows, without repurposing or retiring the original ID. A bridge is not a `depends_on` edge: it can discuss an implication without asserting either endpoint as a premise of the bridge's conditional theorem. Continue to use the ordinary dependency graph for actual proof inputs.

| Relation | What it says from source to target |
| --- | --- |
| `equivalent` | Both directions hold under the same documented assumptions. |
| `partial` | The source implies this **entire named atom**, but not all of the broader question. Other atoms get no credit. |
| `special-case` | The source covers a narrower slice only and does not establish the named general target. |
| `counterexample` | The source meets the target's premises and violates its conclusion. It does not verify the target. |
| `independent` | The side result is deliverable on its own, with no implication asserted. |
| `unestablished` | The direction remains a question, including conjectured equivalence. |

## Add a link when there is something to hand off

1. Create the bridge as a normal scoped claim. Cite exactly one registered `handoff-*` artifact with the version 1 structure shown in the [minimum example](../research/fifo-lru-gap/evidence/handoff-minimum.json). Get each endpoint's current `closure_sha256` from `registry CLAIM_ID`. The bridge must be distinct from the two endpoints. The endpoint digests bind the exact statements, scope and dependencies without freezing exploration elsewhere.
2. Register and cite the bridge's own argument or witness as indicated by `argument` in the record. It cannot be an empty artifact or a byte-for-byte copy of an endpoint's evidence. `null` is allowed only for an independent or unestablished relation. Describe the direction, hypotheses lost or retained, and claims left out. A refutation can show its witness independently of any supported typed verifier.
3. Inspect `handoff BRIDGE_ID`. An argument recorded in prose is not an automatically verified implication. Use the existing `verify` path, a real independent review of correspondence, and the same `--receipt` and `--accept-review` options if an existing typed verifier can actually consume the bridge argument. The receipt covers the bridge claim and its evidence, including the exact endpoint fingerprints. No new receipt schema or second readiness ledger is introduced.

The CLI checks integrity, relevance by exact ID, and receipt coverage, not the meaning of arbitrary proof text. Accepted provenance still requires someone independent to read the source, target, assumptions and argument. A valid conditional Lean bridge with an unverified source is reported as `reviewed-conditional-only`, not as proof of its premise or target. A change to an endpoint invalidates the link. Changing the record and rehashing it also invalidates the earlier bridge receipt. Ordinary `check`, `replay`, and unlinked `draft` do not interpret the link as part of their rules.

## Gate or draft with the claimed relationship

~~~sh
python3 research.py handoff BRIDGE_ID --json
python3 research.py gate TARGET_ID --via BRIDGE_ID --json
python3 research.py draft TARGET_TOPIC --claim TARGET_ID --via BRIDGE_ID --kind note --output /tmp/linked-note
~~~

Add the inspected receipt and acceptance options where applicable. `--via` applies to exactly one target ID. A note can show a conditional link, special case, or refutation with an explicit limitation. The paper path remains conservative: a link can be included as verified support only for equivalence or partial transfer with an accepted bridge and a ready source, and it does not replace the target's normal verification. This release does not promote arbitrary reviewed prose to automatic paper readiness. A wrong target or an invalid handoff refuses both the linked note and the paper. A standalone note on the branch, selected by its own claims, needs no handoff.

See [the measured baseline and the paging run](validation-gap-handoff.md).
