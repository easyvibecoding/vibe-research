# The bounded band and its boundary

Model both policies on the same word, with equal integer capacity `k`, empty start, unit pages and insertion on a miss. Hits refresh the timestamp of use in LRU, never the insertion order in FIFO. Write the advantage as LRU misses minus FIFO misses. The goal is advantage **at least** `d`.

## Lower bound

Before the first different resident sets, each request is a hit in both or a miss in both. The first differing sets need an eviction and thus at least `k+1` distinct pages in the prefix. They also need a previous common hit. Without one, the resident pages' load and last-use times agree, so the two policies evict the same page. That earlier hit contributes a repeat, so the sets cannot first differ before step `k+2`. Their misses cannot first differ before step `k+3`. Each request adds at most one to the advantage. Thus to gain `d≥1`, at least `k+2+d` requests are needed.

## Matching construction, only for `1≤d≤k−1`

For distinct pages `a1,...,ak,b`, request

~~~text
a1, a2, ..., ak, a1, b, a2, a3, ..., a(d+1)
~~~

The first `k` requests miss in both. The repeat of `a1` hits in both but makes it recent only in LRU. The request for `b` evicts `a1` in FIFO and `a2` in LRU. The FIFO resident set is now `{a2,...,ak,b}`, so all tail requests hit and there are no further FIFO evictions. The remaining old LRU pages from `a3` through `ak` are older than both the repeated `a1` and `b`, and older than newly reinserted tail pages. Therefore each tail request finds its named page evicted by the preceding miss. The counts are exactly `k+1` and `k+1+d`. The lower bound is attained throughout the stated band.

## Outside the band at `k=2,d=2`

The general lower bound gives six. To attain a two-miss advantage by step six, requests five and six must both distinguish in FIFO's favor. A difference at step five forces the first set difference at step four. At capacity two, this means four requests with exactly three distinct pages and a previous common hit. The order-changing hit has to repeat the original oldest page after the other page was loaded. Thus the first four requests must be `ABAC` after renaming. FIFO then holds `B,C`, LRU holds `A,C`, so step five must be `B`. LRU evicts `A`, leaving `B,C` in both, and step six cannot distinguish. Seven is attainable by `ABACBAC`: FIFO misses on positions 1, 2, 4, 6 and LRU on positions 1, 2, 4, 5, 6, 7. The minimum is seven, not six.

## What transfers back

For `k≥2`, substitute `d=1`. At least one fewer miss is exactly a strict FIFO win, so this recovers the original **minimum length**. It gives one witness, not a necessary description of all minimum-length traces. The original relabeling classification is separate. Neither the finite search nor the Lean specialization proves the band theorem itself.
