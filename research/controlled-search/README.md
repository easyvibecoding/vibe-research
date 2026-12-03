# Seeded substring comparison benchmark

**controlled-search:C001.** On the three pinned, 32-character synthetic strings generated from seeds 13, 29 and 53, the baseline and candidate agree on overlapping occurrences of `aa` in every input. Count literal character comparisons only. See [exact raw rows](evidence/raw.json) and the [protocol](evidence/protocol.json).

The baseline examines both positions of every window, while the candidate stops on the first mismatch. They share the same windows and report the same match counts. This is an operation-count benchmark, not a timing measurement or an evaluation against optimized libraries, real corpora, or all inputs. No CPU-load condition is asserted. A known negative case is an all-`a` string, where the second character is always inspected and there are no savings. See [the previous exhaustive example](../early-exit-search/README.md).

Handoff: reproduce [the fixture, code, and raw rows](REPLAY.md), then calculate expected counts independently from the number of windows, first characters equal to `a`, and overlapping occurrences. Do not infer a speedup from these counts. If latency becomes the question, use repeated, counterbalanced timing runs and retain rejected runs together with load, hardware, warmup and environment details.
