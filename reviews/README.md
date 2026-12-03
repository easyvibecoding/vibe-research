# Independent review receipts

Only self-contained framework examples are stored here. A receipt binds exact inputs and the verifier implementation. The reviewer’s identity and independence are provenance to be checked by the person deciding whether to accept the receipt, not signed credentials. See [the review procedure](../docs/review-and-release.md).

The current development receipts are in [v04/](v04/). The reissued benchmark and adoption receipts refer to the same finite inputs and changed verifier identity. To check them after reviewing their provenance:

~~~sh
python3 -B research.py gate search-handoff:C001 \
  --receipt reviews/v04/controlled-search-C001.json \
  --accept-review 38d2d5186a4be66216a1f3fc4b7b4bfdf2e618cb65d4dd68586bb449c6c3d1aa \
  --receipt reviews/v04/search-handoff-C001.json \
  --accept-review a837b51c15a48c04477d52d1c597b65a463d031bf3d62168629dc26529c9b0b9
~~~

Paging commands are in [the development validation](../docs/validation-v04.md). The [v03 files](v03/) belong to the [v0.3.0 checkout](https://github.com/easyvibecoding/vibe-research/tree/3ef2d54fa36503e2aee55e5d4cabd37929696a9a). The original two files directly in this directory belong to the [v0.2 checkout](https://github.com/easyvibecoding/vibe-research/tree/750721dc67a52b17d643784de45b6c04bededf26). Do not accept a stale receipt just because its scientific fixture has not changed.

The [paging-gap receipt](gap/fifo-lru-gap-C004.json) verifies only the conditional specialization, independently of the [written proof review](gap/independent-review.md). [Handoff validation and commands](../docs/validation-gap-handoff.md).
