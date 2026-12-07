# Local validation of a staged graph manuscript

The implementation extends the local v1 `round` prototype without changing the paper-review, resume, verification, or replay runners. It was exercised on a separate Mac worktree based on `aa6ab0e`. There was no push or publication.

The [bipartite graph case](../research/bipartite-odd-cycle/README.md) is a known theorem used as a demonstration, not a novel research result. The BFS construction supplies five named certificates. The independent replay verifies three 2-colorings and two explicit odd cycles, refuses four invalid certificates, and compares the two exhaustive definitions on **1,100** labeled graphs of orders 0 through 5. The automated tests also cross-check a BFS certificate for every graph in that finite domain. Finite evidence is not a premise of the written proof, and the directed counterexample is kept outside the manuscript.

A fresh independent Codex session received only the exact local graph materials and its review form. It re-derived both directions of the theorem and the same-color-edge construction, verified the examples independently, used a different finite traversal, ran the actual CLI and compared a fresh manuscript assembly and review-request file byte for byte. Its [review record](../reviews/graph-integration.json) notes that one invalid fixture also lacks a closing edge. A separate regression now exercises an odd closed walk where every edge is present and only the repeated vertex fails. The local workflow and rechecks use standard-library Python offline. The optional independent prose review used the existing ChatGPT sign-in and did not use an API key.

## Exact CLI experiment

~~~sh
topic=bipartite-odd-cycle
work=$(mktemp -d)
python3 -B research.py check "$topic"
python3 -B research.py round context "$topic" --json
python3 -B research.py replay "$topic" --json
python3 -B research.py replay "$topic" --trusted-host \
  --run-reviewed ddbb670c8d613398d3a633626402659cfbf3bfa5e35aafaa3c75bc4be87fa72e
python3 -B research.py round assemble "$topic" --output "$work/bundle"
# Inspect who performed the review and its argument and scope before accepting it.
python3 -B research.py round accept "$topic" --manuscript "$work/bundle/manuscript.md" \
  --review reviews/graph-integration.json \
  --accept-review c09ab63c41c00a86c2a681b840f958fd0df1bb95cd5bfbc02e8ba3014faef728 --json
~~~

The accepted version's manuscript SHA-256 is `3d8072d40c23c8b01f300628c1211190ea9b35b3f9c77ffc465088277651a0ef`. The replay matches 583 bytes. Normal acceptance reports `accepted-scoped-integration` with `paper_gate: not-run`. The graph theorem is not Lean-formalized and the ordinary paper gate remains blocked for lack of a typed verifier. The review identifies the theorem's proof separately from all instance and bounded evidence.

The negative CLI tests use disposable topic copies. They reject a changed main statement, missing or implicit dependencies, cycles, a directed branch passed as the main argument, a finite stage made a general-proof dependency, stale stage and manuscript versions, insufficient or blocked independent review, and a rehashed false certificate that still passes the ordinary integrity check.

~~~sh
python3 -B -m unittest discover -s tests -p test_integration_cli.py -v
VIBE_TEST_LEAN=/path/to/pinned/lean-4.26.0/bin/lean python3.12 -B -m unittest discover -s tests -v
~~~

The full local suite passed **57 tests with no skips**, including the three existing Lean 4.26.0 tests. This verifies backward compatibility of the existing Lean entry points, not formal verification of the graph theorem.
