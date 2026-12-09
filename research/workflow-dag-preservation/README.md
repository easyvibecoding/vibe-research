# Workflow DAGs: what does the smaller graph preserve?

**Question.** Can a dependency edge be redundant for ordering, but necessary for a minimum waiting-time bound? Yes. This is a worked example of choosing what to preserve before simplifying, not a new theorem or a general scheduling model.

| Scope | Result |
| --- | --- |
| **Known, unweighted finite DAGs** | Transitive reduction preserves directed reachability with the fewest edges. For a simple finite DAG it is unique. See [Aho, Garey and Ullman (1972)](https://epubs.siam.org/doi/abs/10.1137/0201008). |
| **workflow-dag-preservation:C001 — finite check** | On all 1,024 graphs with five vertices in a fixed topological order, a per-edge alternate-path test gives the same unique minimum as independent exhaustive subgraph enumeration. The latter checks 59,049 graph/subgraph pairs. |
| **workflow-dag-preservation:C002 — weighted counterexample** | With minimum waits 1 on A→B and B→C, and 5 on A→C, removing A→C keeps reachability but changes the longest A-to-C path weight from 5 to 2. |

**Why unweighted reduction works.** An edge with no alternate path is forced in any reachability-preserving subgraph. If an edge has an alternate path, every edge in that path crosses a strictly smaller span in the fixed topological order. Induction on span shows that the forced edges already supply a path for every original edge. This is the standard finite-DAG argument, separate from the five-vertex check.

**What fails for the waiting-time model.** A directed edge u→v with weight w means that the event times satisfy t(v) ≥ t(u) + w. With t(A) = 0, the chain only requires t(C) ≥ 2. The direct edge requires t(C) ≥ 5. The assignments (0, 1, 5) before removal and (0, 1, 2) afterward attain those respective lower bounds. All three reachable pairs A→B, B→C, and A→C remain reachable. This is a toy system of lower-bound constraints. It says nothing about schedules with shared resources, unrelated durations, or other semantics for edge weights.

The [round note](rounds/R001.json) records where the ordering-only claim was overgeneralized and why the simplification should be kept for reachability but not used for waiting time. The default next step is to choose which invariant the task actually needs before removing anything. No further research round is required for this example.

[Inputs](evidence/input.json) · [Exact output](evidence/expected.json) · [Replay and scope](REPLAY.md)

Local evidence includes a hand check of the three-node boundary, an independent finite enumeration, and matching script output. No formal proof tool or independent manuscript review was used.
