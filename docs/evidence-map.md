# Claim-to-artifact map

Use `python3 research.py registry CLAIM_ID` for live, exact artifact hashes, direct dependencies, formal scope and replay references. Use `registry --json` for a versioned snapshot. Pin the Git commit as well as the claim ID when citing, since a stable ID alone is not a version.

| Claim | Inputs and raw output | How to check it |
| --- | --- | --- |
| `fifo-vs-lru:C001` | [Request sequence](../research/fifo-vs-lru/evidence/witness.txt) · [expected trace](../research/fifo-vs-lru/evidence/expected.txt) | [Exact witness replay](../research/fifo-vs-lru/REPLAY.md). No claim outside this cache model and sequence. |
| `median-of-medians:C001` | [Three triples](../research/median-of-medians/evidence/witness.json) · [expected medians](../research/median-of-medians/evidence/replay.txt) | [Exact replay and rank check](../research/median-of-medians/REPLAY.md). Both the premises and violated equality matter. |
| `controlled-search:C001` | [Seeded inputs](../research/controlled-search/evidence/fixture.json) · [protocol and environment](../research/controlled-search/evidence/protocol.json) · [raw comparison counts](../research/controlled-search/evidence/raw.json) | [Reviewed replay](../research/controlled-search/REPLAY.md) and [independent receipt](../reviews/v04/controlled-search-C001.json). Operation counts, not elapsed time. |
| `search-handoff:C001` | [Budget](../research/search-handoff/evidence/policy.json) plus `controlled-search:C001` | [Handoff instructions](../research/search-handoff/README.md) and [independent receipt](../reviews/v04/search-handoff-C001.json). Change the upstream claim in a disposable copy to see why the old receipt becomes stale. |
| `lean-add-zero:C001` and `C002` | [Pinned toolchain](../research/lean-add-zero/lean-toolchain) · [declarations](../research/lean-add-zero/VibeProof.lean) · [expected types](../research/lean-add-zero/verification.json) | [Lean audit](../research/lean-add-zero/REPLAY.md). C001 is a whole theorem. The audited part of C002 is a lemma only. |
| `fifo-lru-shortest:C001–C003` | [Bounded request](../research/fifo-lru-shortest/evidence/request.json) · [exact raw patterns](../research/fifo-lru-shortest/evidence/result.json) · [general proof](../research/fifo-lru-shortest/evidence/proof.md) · [one-slot Lean theorem](../research/fifo-lru-shortest/VibeProof.lean) | [Finite receipt](../reviews/v04/fifo-lru-shortest-C001.json) · [prose proof review](../research/fifo-lru-shortest/evidence/independent-review.md) · [one-slot Lean receipt](../reviews/v04/fifo-lru-shortest-C003.json). |

## Evidence labels

These labels describe a check, not a badge, endorsement or certification. They are not levels that automatically imply one another.

- **Recorded** means a versioned artifact and scope are available. `check` adds structure, hash and dependency checks, not validation of the result.
- **Replayed** means an explicitly reviewed run matched the recorded output in the stated environment. A replay can faithfully reproduce a flawed method.
- **Independently checked** means a separate reviewer or method checked the evidence and scope, with the reviewed inputs and provenance in a receipt. It does not establish reviewer identity cryptographically or imply an independent replication on new evidence.
- **Kernel-checked proposition** means the registered Lean type and axiom audit passed over precisely stated coverage. It does not establish that the informal statement corresponds to that type. A supporting lemma is not whole-theorem coverage.

## Share just the environment needed

Run `python3 research.py environment` for a small JSON record of the toolkit version, OS, architecture, and Python runtime. It does not collect paths, usernames, hostnames, or arbitrary environment variables. Alongside it, record the input generator and seeds, pinned external packages or prover versions, measurement protocol, and constraints. For timing claims add warmup, repeats, order and load information. Do not infer elapsed-time speedup from an operation-count result.
