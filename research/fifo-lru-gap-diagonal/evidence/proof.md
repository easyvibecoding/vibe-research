# Diagonal threshold: the first advantage of at least the capacity

Let both caches start empty with the same integer capacity `k >= 2`. Pages have unit size. Every miss inserts the requested page and evicts one resident if full. FIFO evicts by load order, and LRU evicts by last request. A FIFO hit does not refresh load order. The advantage is LRU misses minus FIFO misses.

## Lower bound

Before the resident sets first differ, every request has the same hit/miss outcome in both policies. The request that first makes the sets differ is a common miss and needs an eviction, so its prefix contains at least `k+1` distinct pages. It also needs an earlier hit. Without a hit, all resident pages' last-use times would agree with their load times, so both policies would choose the same victim. The earlier hit repeats a page, giving at least `k+2` requests through the first set difference.

On a trace of length at most `2k+2`, attaining gap at least `k` now requires the difference exactly at position `k+2` followed by `k` consecutive FIFO hits and LRU misses. There are at most `k` slots after that common miss, each adding at most one to the gap.

Write `x` for the page inserted by the common miss. FIFO's resident set stays fixed throughout the proposed run. In LRU, `x` is newest at the start, and the first `k-1` misses cannot yet evict it. None of these requests can repeat `x` or any earlier page inserted during the run, since the latter likewise cannot be evicted before `k` further consecutive misses. Thus after the first `k-1` steps the LRU set consists of `x` and those `k-1` distinct pages. All belong to the unchanged FIFO set, so the two sets coincide. The final step cannot have different hit/miss outcomes. This contradiction rules out every length at most `2k+2`.

## Attainment with one additional step

Take all of `a1,...,ak,x,y` distinct and request:

~~~text
a1, a2, ..., ak, a1, x, a2, a3, ..., ak, y, x
~~~

Both policies miss on the first `k` requests and hit on the repeat of `a1`. At `x` they both miss. FIFO evicts `a1`, while LRU evicts `a2`. The next `k-1` requests are all FIFO hits and all LRU misses: under LRU each requested page was evicted by the preceding miss, with the last such miss evicting `a1`. At this point both sets are `{x,a2,...,ak}`, ordered `a2,...,ak,x` by FIFO insertion and `x,a2,...,ak` by LRU recency, oldest first.

The request for fresh `y` misses in both. FIFO evicts `a2` and LRU evicts `x`. The final `x` is one more FIFO hit and LRU miss. The length is `2k+3` and the miss counts are exactly `k+2` for FIFO and `2k+2` for LRU.

This proves the minimum for either a gap of at least `k` or a gap of exactly `k`. It neither classifies the shortest traces nor proves any threshold above `k`. The separate finite replay is not a premise of this proof.
