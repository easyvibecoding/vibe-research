# Early exit versus full-window substring matching

**early-exit-search:C001.** On all 511 strings of lengths 0–8 over `{a, b}`, count overlapping occurrences of `aa` by visiting every width-2 window. Full-window comparison checks both characters even on mismatch. Prefix-break comparison stops that window on the first mismatch. The two variants agree on every string (769 occurrences in total). Full-window uses 6,152 character comparisons and prefix-break uses 4,614, exactly 25% fewer.

**early-exit-search:C002.** The shortcut does not save comparisons on the retained input `aaaaaaaa`. Both variants make 14 comparisons there. This is a bounded negative result about this metric on that case.

The [synthetic domain](evidence/domain.json) is explicitly exhaustive, with no seed. This measures character comparisons against the same window-enumeration baseline, not wall-clock time, memory, speed against optimized search libraries, or performance on real or longer text.

Independent check by counting windows: for each length `n≥2` there are `2^n(n−1)` windows across the corpus. Exactly half have first character `a` and one quarter have prefix `aa`. Summing gives 3,076 windows, 1,538 second comparisons after early exit, and 769 occurrences. The all-`a` case has seven windows and reaches both character comparisons on each. [Replay](REPLAY.md) checks against the pinned [raw totals](evidence/replay.txt).
