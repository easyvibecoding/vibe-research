# Replay fifo-vs-lru:C001

From the repository root, use Python 3.10+ with only the standard library.

1. Run `python3 research.py check fifo-vs-lru` to check the manifest and evidence hashes.
2. Run `python3 research.py replay fifo-vs-lru` to get the review digest.
3. Read [reproduce.py](reproduce.py), the [input](evidence/witness.txt), and [expected stdout](evidence/expected.txt). Compare the policy and output with the hand trace in [README.md](README.md).
4. Run with the digest from that reviewed plan. For the checked-in version:

~~~sh
python3 research.py replay fifo-vs-lru --trusted-host --run-reviewed ac20891256443849515e6a4cc323d3f1a30c871c0688ad19715f52fd7be9a0b1
~~~

Expect FIFO to miss 3 times and LRU to miss 4 times on ABACB. This replay checks only the exact witness in C001, not minimality.
