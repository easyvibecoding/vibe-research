# Two-entry FIFO vs. LRU

Can an initially empty two-entry FIFO cache have fewer misses than an initially empty two-entry LRU cache on a request sequence of length at most six over A, B, C?

**fifo-vs-lru:C001 — Yes.** On [ABACB](evidence/witness.txt), FIFO misses 3 times and LRU misses 4 times.

Both caches start empty, hold at most two entries, insert on each miss, and evict only when full. FIFO keeps insertion order on hits. LRU moves a hit to the most-recent end. The table shows cache contents after each request, with the next eviction candidate first.

| Step | Request | FIFO | LRU |
| --- | --- | --- | --- |
| 1 | A | A (miss) | A (miss) |
| 2 | B | AB (miss) | AB (miss) |
| 3 | A | AB (hit) | BA (hit) |
| 4 | C | BC (miss) | AC (miss) |
| 5 | B | BC (hit) | CB (miss) |

The third request changes only LRU's order. When C arrives, LRU evicts B while FIFO keeps it, so the final B hits only in FIFO.

The hand trace checks the premise and the exact miss counts independently of the replay program. The [replay](REPLAY.md) checks the same witness against [recorded stdout](evidence/expected.txt). A separate acceptance check using timestamp-based eviction also reproduced both traces. No external evidence was used. This result does not establish minimality. If the shortest possible witness matters, the next check is to rule out all sequences of length at most four.
