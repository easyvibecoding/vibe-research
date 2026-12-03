# How short a trace lets FIFO save one cache capacity of misses?

For two initially empty caches of the same integer capacity \(k\ge2\), using standard demand paging with unit pages, a trace needs at least **\(2k+3\)** requests for the LRU-minus-FIFO miss gap to reach \(k\). This extends the [gap study](../fifo-lru-gap/README.md) to its next threshold, not to the classification of shortest first wins.

- **`fifo-lru-gap-diagonal:C002`** is the [general written proof](evidence/proof.md). The first differing eviction is a common miss. A length of \(2k+2\) would leave exactly \(k\) consecutive FIFO-only hits, but the resident sets become equal after the first \(k-1\). The trace `a1,...,ak,a1,x,a2,...,ak,y,x` with distinct `a1,...,ak,x,y` has **\(k+2\) FIFO misses and \(2k+2\) LRU misses**. The same minimum applies to a gap of exactly \(k\).
- **`fifo-lru-gap-diagonal:C001`** is the finite [normalized-state search and witness check](evidence/result.json). For \(k=2,3,4,5,6\) the first lengths are 7, 9, 11, 13, 15. The construction was simulated for \(k=2\) through \(20\), without claiming exhaustive optimality for that larger range.

[Replay the pinned experiment](REPLAY.md) or read the [independent review](evidence/independent-review.md). The written proof is not Lean-formalized or certified by the paper gate. No claim of novelty is made, and gaps larger than \(k\) are out of scope.
