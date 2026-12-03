# Replay

Use Python 3.10+ from the repository root. No dependency, download, or randomness.

~~~sh
python3 research.py check median-of-medians
python3 research.py replay median-of-medians
~~~

Read [reproduce.py](reproduce.py), the [witness](evidence/witness.json), and [expected stdout](evidence/replay.txt). Once reviewed, this is the execution command for the checked-in version.

~~~sh
python3 research.py replay median-of-medians --trusted-host --run-reviewed 8e2d3d959ad0c77a537a9ab421e8bb08131dba7584ef46fa25c777b9d9772b79
~~~

To check by hand, compute each sorted group's second element and the pooled list's fifth element.

This checks the premises and exact inequality in `median-of-medians:C001`. It does not estimate the frequency of failure.
