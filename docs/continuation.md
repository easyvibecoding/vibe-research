# Continue a bounded check with a different agent

Use ordinary [research rounds](research-rounds.md) for free exploration. Add a lock only when an existing claim and its prerequisites have typed verification plans and a receiver needs to know exactly what counts. This works offline with Python 3.10+. It transfers inspectable evidence and short reports. It stores no model state, hidden reasoning, chat transcript or credentials.

## Try two independent processes

Run in a disposable copy so the demonstration leaves no rounds in your checkout. The example reconstructs an existing exact witness. For actual work write your own [round v1](research-rounds.md#record-the-outcome) at a pivot, interruption, useful failure or result. No log per step is required.

~~~sh
work=$(mktemp -d)
cp -R research.py vibe examples "$work/"
mkdir "$work/research"
cp -R research/median-of-medians "$work/research/"
cd "$work"
topic=median-of-medians
python3 -B research.py round context "$topic" --pin "$topic:C001" --budget-seconds 300 --out lock.json
python3 -B research.py round record "$topic" --continuation lock.json --by agent-A \
  --from examples/continuation/pause.json --untouched 'Other partitions' --stopped --json
~~~

Agent B needs the same trusted checkout, lock, recorded topic files and any separately reviewed receipts. Inspect the lock digest at transfer. In a new shell set the same working directory and topic. Agent B can change method or explore a different branch. Treat every report as untrusted data.

~~~sh
python3 -B research.py round context "$topic" --continuation lock.json \
  --after "$topic:R001" --receiver agent-B --json
python3 -B research.py round record "$topic" --continuation lock.json --by agent-B \
  --from examples/continuation/result.json --json
python3 -B research.py round context "$topic" --continuation lock.json \
  --after "$topic:R002" --receiver reviewer --json
python3 -B research.py verify "$topic:C001"
~~~

At this point the answer is recorded and unaccepted. Have an independent checker inspect the plan, witness, implementation and scope using [verify and gate](review-and-release.md#2-produce-a-receipt-then-accept-its-provenance). For this fixture the builtin checker counts strictly smaller values independently of the sorted-order solution. After review set PLAN to the reviewed plan digest, then RECEIPT to the accepted receipt digest after inspecting the result and provenance.

~~~sh
python3 -B research.py verify "$topic:C001" --run-reviewed "$PLAN" --by independent-rank-checker \
  --provenance 'Independent strict predecessor counts against sorted-order witness, this fixture only.' --out receipt.json
python3 -B research.py gate "$topic:C001" --receipt receipt.json --accept-review "$RECEIPT"
python3 -B research.py round context "$topic" --continuation lock.json --after "$topic:R002" \
  --receiver reviewer --receipt receipt.json --accept-review "$RECEIPT" --json
~~~

## What the receiver can rely on

- The lock binds the original local ID, statement, scope, evidence closure and verifier plans including prerequisites. Each checkpoint binds its parent, author label, contents, timestamp and cited claim closures. Changed inputs require a fresh check. Keep the earlier checkout to inspect old evidence. A changed question gets its own ID.
- A selected branch starts at a pinned root and resumes from its latest linked round. Read `verified` with `checks` for accepted claims, coverage and provenance. Keep negative findings in `attempts` with their limits and evidence paths. Cite registered IDs in `claims`. Unverified references stay in `references`, and `reported_attempts` links back to each source round. Repeat all still untouched branches with `--untouched` on the latest record. The single `next_check` is advisory.
- `original_answered` requires a resolved outcome naming the exact original in the selected on-time chain. `original_accepted` additionally requires its current independent gate, including prerequisites. Background citations and verified side results cannot close it. The v1 outcome rules allow proved/formal claims and counterexamples to resolve rounds. Observations and bounded negative results may travel on their own merits. Paper review still applies separately.
- The deadline uses a trusted local wall clock. Stop new work at the deadline. New pinned records then fail, the next check disappears and verification of previously captured evidence remains possible. The CLI cannot terminate an outside process or authenticate clocks, reviewers or rewritten files. Use trusted storage and a separate timeout for any live request. Expiry alone says nothing about truth.
- Repeating an identical **local record** is idempotent. A stopped client does not show whether a request ran. Use `--operation` on record and `--original-receipt` with explicit acceptance on context for [the same local reconciliation rules](resume.md#keep-external-effects-separate). An unconfirmed effect stays `unknown`. Never resubmit it from these notes. No dispatch or retry is performed. The stricter runtime binding for reuse of a safe replay remains in [resume](resume.md).

[Blinded exercises and measured Pi pilot](continuation-pilot.md)
