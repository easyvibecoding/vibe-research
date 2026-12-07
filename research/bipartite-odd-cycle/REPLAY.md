# Replay exact bounded graph evidence

From the repository root use Python 3.10+. Check artifact integrity and inspect the locked program, inputs, and expected stdout first:

~~~sh
python3 -B research.py check bipartite-odd-cycle
python3 -B research.py replay bipartite-odd-cycle --json
~~~

The independent verifier checks graph premises, checks each proposed certificate without importing the BFS generator, exercises the four invalid-certificate controls, and compares two exhaustive definitions on the finite mask space. Use the existing reviewed-host replay for this trusted, repo-authored script only. It is not a sandbox for untrusted code, and `--safe` never selects it.

~~~sh
python3 -B research.py replay bipartite-odd-cycle --trusted-host \
  --run-reviewed ddbb670c8d613398d3a633626402659cfbf3bfa5e35aafaa3c75bc4be87fa72e
~~~

The expected result is the exact [recorded JSON](evidence/census.json). The BFS generator can also be run independently with `python3 -B research/bipartite-odd-cycle/generate.py`; its stdout must match [the certificate record](evidence/certificates.json). The successful replay covers the finite evidence C002/C003 only. For C001 read the general written argument in [proof.md](evidence/proof.md). There is no Lean formalization here and no typed paper-ready receipt.
