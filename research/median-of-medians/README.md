# Can equal-size group medians replace the pooled median?

**median-of-medians:C001.** No. Partition nine integers into the three triples [0, 1, 9], [2, 3, 4], and [5, 6, 7]. Using the middle element of each sorted odd-length list, the group medians are 1, 3, and 6, so their median is 3. The fifth element of the sorted pooled list is 4.

This exact witness refutes the universal equality claim even for three equal-size groups of distinct integers. It says nothing about approximation bounds or median-of-medians as a pivot selection strategy.

The [literal witness](evidence/witness.json) and [recorded output](evidence/replay.txt) are pinned in [claims.json](claims.json). The sorted-order calculation above can be checked without Python. [Replay](REPLAY.md) checks the same arithmetic from the literal input. No data source, seed, or search scope is implied.
