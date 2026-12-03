# Replay

Use Python 3.10+ from the repository root. The generator enumerates the entire fixed, synthetic input domain. It uses no seed, download, package, timing measurement or machine-specific parameter.

~~~sh
python3 research.py check early-exit-search
python3 research.py replay early-exit-search
~~~

Inspect [reproduce.py](reproduce.py), the [domain](evidence/domain.json), and [expected stdout](evidence/replay.txt). Once reviewed, this is the execution command for the checked-in version.

~~~sh
python3 research.py replay early-exit-search --trusted-host --run-reviewed ec181c3e455c5c9bf824ba99fbe754e002630fa32d70867b5ec55e49440109ae
~~~

The program compares per-string match counts with `str.startswith` as a third implementation, then reports counts for both tracked variants and the no-savings case.

This checks `early-exit-search:C001` and `early-exit-search:C002` only for the pinned domain and operation metric. The separate counting argument in [the topic README](README.md) is a check on the reported totals.
