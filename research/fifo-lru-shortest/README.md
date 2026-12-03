# When can FIFO first beat LRU?

Can demand-paging FIFO beat LRU on a length-`k+3` trace when both caches start empty and hold `k` unit pages? Is the quickstart-style witness the only shortest one, up to page renaming?

- **fifo-lru-shortest:C001 — finite observation.** Exhaustive search over `1 ≤ k ≤ 6` and traces of length at most 9 reproduces the first winning lengths and lists every shortest relabeling class in that range. It starts with `k=1` (no win in range) and `k=2` (only `ABACB`). The first counterexample to unique shape is `k=3`: both `ABACDB` and `ABCADB` work, each at 4 FIFO misses to 5 LRU misses.
- **fifo-lru-shortest:C002 — written general proof.** For every `k≥2`, the minimum is `k+3`. The shortest traces are exactly `a₁…aⱼ a₁ aⱼ₊₁…aₖ b a₂`, with distinct `a₁,…,aₖ,b` and `2≤j≤k`. There are `k−1` classes up to relabeling, with `k+1` FIFO misses and `k+2` LRU misses. See [the argument](evidence/proof.md) and [separate proof review](evidence/independent-review.md). The finite search is not a premise of this proof.
- **fifo-lru-shortest:C003 — Lean statement for one slot.** FIFO and LRU have exactly equal miss counts on every finite trace, when the two one-slot models start empty. The pinned [Lean theorem](VibeProof.lean) checks this exact statement. It does not formalize C002 for `k≥2`.
- **fifo-lru-shortest:C004 and C005 — separate deliverables.** C004 is just the minimum length, and C005 is the classification of every minimal trace. The original combined C002 is unchanged. The [miss-gap branch](../fifo-lru-gap/README.md) can specialize to C004, not C005.

Assumptions are equal initially empty caches, unit pages, insert on every miss, no prefetch, invalidation, admission policy, or cost other than miss count. FIFO evicts by load order and leaves it unchanged on hits. LRU evicts the least recently requested resident and refreshes it on hits. The question is an exercise-sized theorem, **not advertised as novel research or as a recognized open problem**. [Definitions and scoped search](evidence/sources.md).

## Handoff without the chat

Start with the [request](evidence/request.json), [raw enumeration](evidence/result.json) and [replay notes](REPLAY.md). The supported data verifier reads three JSON integers, not code. Its canonical restricted-growth words name pages in order of first occurrence. The independent verifier uses an iterative odometer and timestamp maps, rather than recursive prefix generation and ordered lists. Check the proof about *when the first resident-set difference can occur* separately from both computations.
