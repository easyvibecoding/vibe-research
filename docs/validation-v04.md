# Development validation: bounded replay and shortest paging traces

This is an unreleased development checkout after v0.3.0. No new release tag is required. The [runner contract](runners.md) specifies the new trust boundary. The [paging topic](../research/fifo-lru-shortest/README.md) separates the finite result, the general written proof, and the one-slot Lean theorem.

## Reproduce the core checks

~~~sh
python3 -B research.py check --json
python3 -B research.py replay fifo-lru-shortest --json
python3 -B research.py --lang zh-TW replay fifo-lru-shortest --safe
python3 -B -m unittest discover -s tests -v
~~~

The old reviewed-program recipes still carry the same plan digests, but the digest alone no longer authorizes execution. Python replay now also requires `--trusted-host` on a POSIX host. Lean verification requires the same explicit opt-in with its own plan digest. The tested safe data backend is not a container or sandbox for imported programs. The tests use benign fixtures: they check plan-only behavior, unavailable-backend failure without fallback, forbidden ambient calls during evaluation, bounds, stable output and locale handling. The local suite exercised 27 tests including Lean 4.26.0 with `VIBE_TEST_LEAN` set to that pinned executable.

## Evidence and measured cost

The initial timestamp-map probe found both capacity-three shortest patterns in about 0.071 seconds and completed all tested capacities in about 0.107 seconds. That elapsed time starts at the direct Python enumeration, not at topic selection. The pinned end-to-end safe replay checked **59,693** canonical patterns. These measurements concern the verification workflow and say nothing about hardware paging performance.

Interleaved subtasks on the same arm64 Mac, median of 15 launches with CPython 3.15.2:

| Operation | Median | Observed range |
| --- | ---: | ---: |
| v0.3.0 `check median-of-medians --json` | 64.6 ms | 61.9–71.0 ms |
| New `check median-of-medians --json` | 67.7 ms | 65.2–70.7 ms |
| New `replay fifo-lru-shortest --safe --json` | 135.9 ms | 133.6–141.2 ms |

These are local wall-clock measurements including interpreter startup. The two structural checks returned byte-identical JSON. The small observed cost difference is not a general performance estimate. The new safe run has no direct v0.3.0 comparison because that backend did not exist there.

## Fresh review and draft decisions

A new Codex CLI 0.169.0 session ran in a clean checkout of the publishable framework and example, without the original conversation. It found its first review artifact after 59.29 seconds, wrote the finite paging receipt at 59.55 seconds and the separate prose proof review at 76.24 seconds, and completed in 97.04 seconds wall time. It independently recovered the minimum and the repeat-position classification, matched all finite winner lists, and verified the exact one-slot Lean proposition. The timing is one observed session, not a success-rate promise.

- [C001 finite receipt](../reviews/v04/fifo-lru-shortest-C001.json) and [C003 one-slot Lean receipt](../reviews/v04/fifo-lru-shortest-C003.json) pass readiness after explicit provenance acceptance.
- [C002 proof and independent review](../research/fifo-lru-shortest/evidence/proof.md) · [review](../research/fifo-lru-shortest/evidence/independent-review.md). This is a substantive proof review, not a typed receipt. The gate for C002 reports `no typed verifier configured` and blocks a paper that includes it.
- The earlier benchmark and downstream handoff receipts were reissued from those same pinned fixtures for this code revision. See [current and historical receipts](../reviews/README.md).

After inspecting the receipts, reproduce the decision from the clean checkout:

~~~sh
python3 -B research.py gate fifo-lru-shortest:C001 fifo-lru-shortest:C003 \
  --receipt reviews/v04/fifo-lru-shortest-C001.json \
  --accept-review 76db648437b9ab5ce5969e5e319b4a01a4c2927b8c9a5159e343ab43ed92c168 \
  --receipt reviews/v04/fifo-lru-shortest-C003.json \
  --accept-review a88948380c3d82e534dc47ca08e1c5dfca7c73c95497ee903f35ea394b8208dd

python3 -B research.py draft fifo-lru-shortest --kind paper --claim fifo-lru-shortest:C001 \
  --commit "$(git rev-parse HEAD)" \
  --receipt reviews/v04/fifo-lru-shortest-C001.json \
  --accept-review 76db648437b9ab5ce5969e5e319b4a01a4c2927b8c9a5159e343ab43ed92c168 \
  --output /tmp/fifo-lru-finite-candidate
~~~

Use `draft --kind note` with both receipts and `--commit` for a fixed-source short note on the full topic. On a checkout with [the manuscript review workflow](paper-review.md), the finite-only command above produces an outline, not a packet. The general claim is deliberately not part of the paper path. No draft files, DOI assignments, or service receipts are stored in the repository.

## Coverage boundaries

- The finite experiment stops at the first winning length per capacity or at length nine. It is not used to prove the general classification.
- The prose eviction-order proof covers arbitrary capacities `k≥2` and finds all `k−1` relabeling classes. Lean compiles only the exact one-slot equality, not the general classification. The separate one-slot declaration depends on no axioms.
- A paper readiness decision for a verified finite claim does not clear other claims in the same topic. The written theorem belongs in a linked short note unless and until a matching typed verifier is configured and its receipt is accepted.
- Trusted-host execution was exercised on the Mac and uses no installed container. A container policy, native Windows host execution, and third-party Lean packages were not verified. No local draft was deposited or assigned a DOI.
