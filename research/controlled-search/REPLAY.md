# Replay controlled-search:C001

Use Python 3.10 or later. The [protocol](evidence/protocol.json) records the baseline, candidate, generator, environment, and metric. The [fixture](evidence/fixture.json) includes the generated text and seeds. The [raw output](evidence/raw.json) is the exact per-seed measurement.

~~~sh
python3 research.py check controlled-search
python3 research.py replay controlled-search
python3 research.py verify controlled-search:C001
~~~

The replay plan names the program, input, and expected output. Run it only from a trusted checkout, after reviewing the files and explicitly supplying `--trusted-host` and the plan digest. The independent verification computes equivalent counts by position, without calling [reproduce.py](reproduce.py). Scope is only the three fixture rows and character comparison metric.

For the reviewed checked-in example, the execution command is:

~~~sh
python3 research.py replay controlled-search --trusted-host --run-reviewed 8d93ecee2d6a285c2388a89db974ef9c87232ba2cd8c7b83693b183351657a24
~~~
