The author-side generator uses the search-tree construction. A different program checks each certificate from its definition without importing the generator. A certificate answers only its stated graph instance.

| Example | Input and certificate |
| --- | --- |
| Empty graph | No vertices or edges. The empty bit list is a proper 2-coloring. |
| Forest with an isolate | Vertices 0–5 and edges 01, 12, 34. The coloring `[0,1,0,0,1,0]` checks every edge. Vertex 5 is isolated. |
| Square | Edges 01, 12, 23, 30. The coloring `[0,1,0,1]` alternates on all four edges. |
| Triangle | Edges 01, 12, 20. Certificate `[1,0,2]` is a simple cycle of length three with a closing edge. |
| Disconnected five-cycle | Edges 01, 12, 23, 34, 40 and 56. The first five vertices form a simple odd cycle, irrespective of the second component. |

The verifier also rejects a triangle coloring with a monochromatic edge, a supposed triangle with no closing edge, the square presented as an odd cycle, and a walk with a repeated vertex. These are negative tests of the verifier, not counterexamples to the theorem.
