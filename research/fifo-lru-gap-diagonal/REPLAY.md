# Replay the exact diagonal search

Use Python 3.10+ and a trusted checkout. Start with the read-only paths:

~~~sh
python3 -B research.py check fifo-lru-gap-diagonal
python3 -B research.py replay fifo-lru-gap-diagonal --json
~~~

The [program](reproduce.py) has no external input. Inspect it and the exact file hashes in the plan before opting into the ordinary trusted-host runner. No safe-mode fallback or external topic code is involved. This is not an OS sandbox.

~~~sh
python3 -B research.py replay fifo-lru-gap-diagonal --trusted-host \
  --run-reviewed ae64e26dd01f34d9cc081aa6550d0145b96bac6842682b3e2eadb700859bebd9
~~~

The replay checks byte-for-byte [recorded output](evidence/result.json). There are 60 capacity/depth rows for `k=2..6`, with all exact lengths from zero through `2k+3`, and 19 constructed witnesses for `k=2..20`. There is no seed or dependency beyond the standard library. Each state is the pair of ordered resident lists, normalized under a simultaneous renaming. All pages outside both resident sets have the same transition up to renaming, so one genuinely fresh page suffices to represent them. At the same exact depth only the largest gap per state matters: all future score increments depend on that state, not the earlier gap. Taking maxima after each complete layer gives the exact finite result.

This executes C001, not the general proof C002. The separate test exhausts canonical words at capacities 2 and 3 with a timestamp simulator, a check that does not use the state quotient. The [independent review](evidence/independent-review.md) also re-derived the proof and checked capacities 2–6 independently. A structural `check` pass or a successful replay does not create a typed receipt or clear the paper gate.
