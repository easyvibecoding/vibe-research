# Replay search-handoff:C001

This conclusion uses the results of `controlled-search:C001`. Follow [the upstream replay](../controlled-search/REPLAY.md) and check that the measured candidate total is at most 155 while the baseline exceeds 155. Compare only the pinned fixture.

~~~sh
python3 research.py registry search-handoff:C001
python3 research.py impact controlled-search:C001
python3 research.py verify search-handoff:C001
~~~

The structured reviewer recomputes the upstream counts by a separate method. There is no separate research-program replay for this policy decision.
