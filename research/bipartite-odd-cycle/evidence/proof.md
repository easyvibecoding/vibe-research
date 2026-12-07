### Definitions and claim

A finite simple undirected graph `G=(V,E)` has a finite vertex set and edges that are unordered pairs of different vertices, without duplicate edges. A graph is bipartite if it has a proper 2-coloring: a color 0 or 1 at every vertex, differing across every edge. A cycle of length `m ≥ 3` consists of `m` distinct vertices, successive edges, and a closing edge from the last vertex to the first.

**A finite simple undirected graph is bipartite if and only if it has no odd cycle.**

### A proper coloring rules out odd cycles

Along any cycle the color flips at each edge, so after an odd number of edges the color differs from the starting color. Returning to the starting vertex requires the same color. Every cycle is therefore even.

### From search trees to a coloring or an odd cycle

Run breadth-first search in every connected component. In each search tree, give the root color 0 and a vertex at tree depth `d` the color `d mod 2`. Every graph edge stays within one component. If all edges have different endpoint colors, the assignments together are a proper 2-coloring.

Otherwise take a same-color edge `uv`. Its endpoints are distinct. Let `a` be their lowest common ancestor in the rooted search tree. The tree paths from `u` and `v` to `a` have no overlap before `a` and join to a simple `u`-to-`v` path of length `d(u) + d(v) − 2d(a)`. This is even because the endpoint depths have the same parity. It is positive because the endpoints differ, hence at least two. The edge `uv` is not a tree edge, since a tree edge changes the depth by one. Add `uv` to close a simple odd cycle. If no odd cycle exists there cannot be a same-color edge, so the search necessarily yields a proper 2-coloring.

The procedure terminates because the graph is finite. An isolated vertex is a one-vertex search tree and needs no edge check. The empty graph has the empty coloring and no cycle. This constructive argument uses neither the sample certificates nor finite enumeration. It is a written argument, not a Lean proof or a claim of novelty.
