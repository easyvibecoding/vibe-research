The bounded oracle treats each possible edge as a bit. For each labeled graph on vertices 0 through n−1, it independently enumerates all bit assignments and all simple odd cycles of length at most n. The cut test succeeds when one assignment places every graph edge across the cut. The odd-cycle test succeeds when the graph contains every edge of at least one enumerated cycle. Each graph at these sizes satisfied exactly one test.

| n | All labeled graphs | Proper 2-coloring exists | Odd cycle exists |
| ---: | ---: | ---: | ---: |
| 0 | 1 | 1 | 0 |
| 1 | 1 | 1 | 0 |
| 2 | 2 | 2 | 0 |
| 3 | 8 | 7 | 1 |
| 4 | 64 | 41 | 23 |
| 5 | 1,024 | 376 | 648 |
| Total | 1,100 | 428 | 672 |

No graph is counted twice within a labeled edge-mask search. Isomorphic graphs with different edge masks are different labeled inputs. This bounded oracle does not supply a proof for arbitrary order and was not used in the general argument.
