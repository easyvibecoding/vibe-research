# Replay the finite observation, then inspect the general proof

~~~sh
python3 research.py check fifo-lru-shortest
python3 research.py replay fifo-lru-shortest --json
python3 research.py replay fifo-lru-shortest --safe --json
python3 research.py verify fifo-lru-shortest:C001
~~~

The first two commands do not run a backend. The explicit `--safe` run recomputes the pinned [output](evidence/result.json) using the built-in paging verifier and [bounded request](evidence/request.json). It does not execute files from this topic. The output records shortest patterns up to renaming for each requested capacity and checks all shorter patterns. At capacity one it examines all lengths through 9. The statistical unit here is a canonical equality pattern, not a sampled trace; there is no seed.

`verify` without an execution flag shows the independent receipt plan. Review the ingredients and use its exact digest with `--run-reviewed` to generate a receipt. See the [common review workflow](../../docs/review-and-release.md). That receipt covers **C001 only**. To review C002, inspect [the full counting and eviction argument](evidence/proof.md). Do not infer the general theorem from the finite run.

For C003, list the Lean verification plan with `python3 research.py verify fifo-lru-shortest:C003`. With the pinned standard-library Lean 4.26.0 binary already available, explicitly add **both** `--trusted-host` and `--run-reviewed` (plus `--lean-bin` and receipt options) after inspecting the source and plan. The trusted-host run is not isolated. It checks only `PagingOne.empty_agree`, the one-slot statement.
