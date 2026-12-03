# How many requests to save more than one cache miss?

Start with equal, initially empty \(k\)-slot caches running FIFO and LRU on the same sequential trace. Each page has unit size, and both insert on a miss. How short can a trace be if FIFO saves **at least** \(d\) misses?

| Claim | Result and scope |
| --- | --- |
| `C001` | Finite search of **132,215** capacity/trace pairs. All canonical patterns for capacities 1–5 and lengths 0–9. The output keeps the first maximizer, not all maximizers. |
| `C002` | [Written proof](evidence/proof.md) that the minimum for \(1\le d\le k-1\) is **\(k+2+d\)**. |
| `C003` | Exact outside-band counterexample to `C006`. At \((k,d)=(2,2)\) the minimum is **7**, not 6. `ABACBAC` yields FIFO 4 and LRU 6. |
| `C004` | Lean checks the **conditional** specialization at \(d=1\), giving only [the original minimum-length claim](../fifo-lru-shortest/README.md). It does not prove the hypothesis or the classification. |
| `C005`, `C006` | The explanatory [counterexample link](evidence/boundary-link.md) and the retained falsified extrapolation. |

The restricted band is attained by repeating the first of \(k\) distinct pages after the cache fills, introducing a new page, then requesting the second through the \((d+1)\)-st of the original pages. The miss counts are \(k+1\) and \(k+1+d\). Substituting \(d=1\) produces one shortest witness and the minimum length. It cannot count or characterize all shortest witnesses.

Since these constructions attain the requested gap exactly, the reported minima are also valid if the goal is **exactly** \(d\) rather than at least \(d\), in the stated band and the single boundary case.

See [REPLAY](REPLAY.md) for the actual CLI, [handoff](../../docs/claim-handoffs.md) for review scope, and the [original definitions and literature notes](../fifo-lru-shortest/evidence/sources.md) for the policy model. Nothing in this topic treats the enumeration as a proof for unbounded inputs, or the conditional theorem as an unconditional result. The separate [diagonal follow-up](../fifo-lru-gap-diagonal/README.md) proves the minimum for `d=k`; larger thresholds remain outside these results.
