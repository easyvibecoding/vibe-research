# Replay workflow-dag-preservation

From the repository root, use Python 3.10+ with only the standard library. This was checked on macOS. The inputs are exhaustive or fixed, with no seed or network dependency.

    python3 -B research.py check workflow-dag-preservation
    python3 -B research.py replay workflow-dag-preservation
    python3 -B research.py round context workflow-dag-preservation --json

The replay command above only prints the plan. Review [the small program](reproduce.py) and [the input](evidence/input.json) before running them. To reproduce [the pinned stdout](evidence/expected.json) directly:

    (cd research/workflow-dag-preservation && python3 -I -S -B reproduce.py | cmp - evidence/expected.json)

That Python invocation runs local code, not a sandbox. No existing data-only runner handles this recipe. Use the framework's trusted-host runner only for reviewed, explicitly authorized code, with the plan's exact review digest. For this revision the digest is e404750fd6a38282a96cf6ab7f92dcb78e5f6588f5f1bbbc585a942a869f8377. The [runner contract](../../docs/runners.md) explains the trust boundary.

For C001, check that the generator considers 2^10 forward-edge graphs and tests each of their subgraphs. An allowable edge has three roles across the graph/subgraph pairs (absent, present only in the graph, present in both), so 3^10 = 59,049 is the expected count. The reduction uses an alternate-path search. The independent minimum uses Boolean Floyd–Warshall and an exhaustive subset search, not the same edge deletion algorithm. For C002, manually compute the two A-to-C path weights before removal and the single remaining one afterward.

These checks do not prove a new general theorem. The known unweighted result is described in the README with its own argument and source.
