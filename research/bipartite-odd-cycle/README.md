# Bipartite graphs, odd cycles, and an independently reviewable manuscript

This is a workflow demonstration using a known theorem, not a new research claim. The locked claim [C001](evidence/proof.md) is that a finite simple undirected graph is bipartite if and only if it contains no odd cycle. The proof constructs a 2-coloring or an odd cycle from rooted search trees, including empty and disconnected cases.

- **C002** records [certificates for five specific graphs](evidence/certificates.json). The replay checks each proposed coloring or odd cycle from its definition, and rejects four deliberately invalid certificates.
- **C003** records an [independent finite comparison](evidence/finite-report.md). Testing all 1,100 labeled graphs with 0–5 vertices gives 428 bipartite graphs and 672 with an odd cycle. It is not a premise of C001.
- **C004** is a [counterexample in a directed-graph side branch](evidence/branch.md). It is retained in the round history and omitted from the manuscript.

Read [the normal commands](REPLAY.md), the [staged manuscript workflow](../../docs/research-rounds.md), and the [same-version test record](../../docs/validation-staged-graph.md). The graph generator, verifier, and manuscript do not require a model, network, external library, or API key. The [independent review](../../reviews/graph-integration.json) verifies an exact snapshot, not a Lean theorem or paper-release approval.
