# Validation: open exploration and the paging-gap handoff

The baseline was the public [`4d0afd7` checkout](https://github.com/easyvibecoding/vibe-research/tree/4d0afd71d7ecd0cc0c4f7d7a27f96b32b72a8e36). This records the subsequent development work on handoffs, not a tagged release. The [diagonal threshold](../research/fifo-lru-gap-diagonal/README.md) is a separate result.

## Before the change

On the clean baseline, `check` passed, `replay fifo-lru-shortest --safe` reproduced **4,099 bytes**, and `verify fifo-lru-shortest:C001` matched the retained plan. The existing accepted C001/C003 receipts passed the gate, a fixed-source short-note PDF compiled, and selecting C002 for a paper failed with `no typed verifier configured`. The original C002 bundled minimum length and complete classification. Trying `gate ... --via ...` returned the parser's `unrecognized arguments`. The old gate did not falsely promote the bundled result. It had no way to record or check which part traveled from an adjacent claim.

A fresh signed-in Codex CLI session in a separate baseline checkout was asked to formulate a fruitful quantitative question about the *size* of FIFO's advantage. It received no candidate formula, sequence or answer and did not change the framework. It chose the threshold question itself, recorded an exact result at about **44 s**, recovered the band formula and found the capacity-two boundary. It scaffolded a topic, reproduced the original safe replay, ran its own finite check, inspected prior reviews, and made two local TeX notes. It recorded which parts of the original result did and did not transfer as prose. The wrapper measured **146.4 s** through process exit, for one run, not a benchmark of agent success.

## After the change

| End-user action | Observed result |
| --- | --- |
| Scaffold a rough question and draft a short note on it | No handoff or reviewer required. Ordinary scope/integrity rules remain in place. |
| Original `--safe` and new branch replay | Original data-only output matches exactly. The *locally authored* branch program has a separate reviewed-host replay with no inputs; `--safe` and a hash alone both refuse it. |
| `handoff fifo-lru-gap:C004` with no accepted receipt | Argument exists, but the link is not considered independently verified. |
| Accept the real bridge receipt | `reviewed-conditional-only` for the original minimum-length atom `fifo-lru-shortest:C004`, not the original bundle or classification. |
| `gate fifo-lru-shortest:C005 --via fifo-lru-gap:C004` | Rejected before receipt reuse. The bridge targets only C004. The same applies to the old bundled C002. |
| Inspect the counterexample link, or draft the counterexample itself | `does-not-close-target` for the extrapolation. The side result remains usable in its own short note. A special-case link also gives its general target no credit. |
| Local note and paper requests on the linked minimum | The note includes the conditional link and its limits. The paper request is rejected and produces no deposit files. |

The frozen proposal was reviewed in a second fresh Codex CLI session. It derived the mathematics, matched every field of **50 finite rows** using a separate position-partition enumerator and list-based simulator, ran the actual pinned Lean adapter, and tested the handoff CLI. It finished in **128.4 s** wall time. Its [review](../reviews/gap/independent-review.md) and [standard receipt](../reviews/gap/fifo-lru-gap-C004.json) are retained. The bridge checks `PagingGap.minimum_specializes` under Lean 4.26.0 with no axioms. It covers the whole conditional theorem only, not the source premise or a cache model. The general band and the outside-band minimum have written, independently checked arguments. The new finite search is deliberately separate from the old safe first-win format.

## Added cost and limits

Exploration still needs **zero additional commands or required fields**. To claim a transfer, write one normal bridge claim with one pinned link and its own argument. Use the existing independent review and optionally add one `handoff` inspection (or `--via` to an existing gate or draft). A human still checks the direction, scope, and correspondence before accepting a receipt.

Measured on one arm64 Mac with CPython 3.15.2, including interpreter startup. The medians use 15 interleaved launches per fast path.

| Operation | Median |
| --- | ---: |
| Old / current `check median-of-medians --json` | 61.91 / 64.24 ms |
| Current direct / linked minimum gate | 66.45 / 66.53 ms |
| Current accepted handoff inspect | 66.97 ms |
| Reviewed local branch replay (five launches) | 350.02 ms |

The fast check and the original safe replay JSON matched byte for byte. The tiny observed difference between the two gate medians is within the run-to-run spread, not a claim of universal performance. No formal tool is launched by the gate. The new finite branch is not a new sandbox backend and does not relax the old one. These measurements and Codex/Lean runs were on a Mac. Core CI and other agents do not attest to the local review sessions.

## Reproduce

From a trusted checkout, run:

~~~sh
python3 -B research.py check fifo-lru-gap
python3 -B research.py replay fifo-lru-shortest --safe
python3 -B research.py replay fifo-lru-gap
# Only for this inspected, trusted, repo-authored program:
python3 -B research.py replay fifo-lru-gap --trusted-host \
  --run-reviewed 4943dc250f272b4a2e3177a45168da69144a8d12a5d00a5d06ce3d4b82f36226

set -- --receipt reviews/gap/fifo-lru-gap-C004.json \
  --accept-review 2ec9b43eb8218d484a16843a3c82da38278dbac14619cd4132e55f115a01b19c
python3 -B research.py handoff fifo-lru-gap:C004 "$@" --json
python3 -B research.py handoff fifo-lru-gap:C005 --json
python3 -B research.py gate fifo-lru-shortest:C005 --via fifo-lru-gap:C004 "$@" # rejects
python3 -B research.py draft fifo-lru-shortest --claim fifo-lru-shortest:C004 \
  --via fifo-lru-gap:C004 --kind note "$@" --output /tmp/fifo-gap-linked
python3 -B research.py draft fifo-lru-gap --claim fifo-lru-gap:C002 \
  --claim fifo-lru-gap:C003 --kind note --output /tmp/fifo-gap-standalone
~~~

`--via` never executes the bridge program or a third-party artifact. Repeat the formal run with the [pinned Lean instructions](../research/fifo-lru-gap/REPLAY.md) if you have the toolchain. Nothing here installs tools or publishes.
