# Replay the finite gap experiment and check the exact handoff

From a trusted Vibe Research checkout:

~~~sh
python3 -B research.py check fifo-lru-gap
python3 -B research.py replay fifo-lru-gap
python3 -B research.py replay fifo-lru-shortest --safe
~~~

The first two commands only read and hash. The original `--safe` backend keeps its original fixed three-field format and answers **first wins only**. It is not a verifier for arbitrary thresholds. Do not use `--trusted-host` for imported evidence. For this repo-authored no-input [calculation](reproduce.py), inspect its source and use the exact reviewed plan digest from the plan above:

~~~sh
python3 -B research.py replay fifo-lru-gap --trusted-host --run-reviewed PLAN_SHA
python3 -B research.py handoff fifo-lru-gap:C004 --json
python3 -B research.py handoff fifo-lru-gap:C005 --json
~~~

Replay must match [the pinned 50-row output](evidence/result.json), including all 203 canonical words at capacity 2 and length 6 and all 877 at length 7. The maximum gaps are 1 and 2, respectively. `ABACBAC` has misses 4 and 6. This is a finite check for C001 and the small C003 boundary, not the general C002 argument.

To repeat the conditional Lean check with an already installed official Lean 4.26.0 binary, inspect `verify fifo-lru-gap:C004`, [the Lean source](VibeProof.lean), and the stated expected type. Follow the [common review command](../../docs/review-and-release.md) with `--trusted-host`, `--run-reviewed`, and `--lean-bin`. The expected result is `PagingGap.minimum_specializes` with no axioms. The statement assumes the band theorem and mentions no classification. A note can include this relationship explicitly. See the [validation record](../../docs/validation-gap-handoff.md) for the retained review.
