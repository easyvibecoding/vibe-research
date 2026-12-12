# Resume a bound safe replay

To pass research findings and a next check between agents, use [round continuation](continuation.md). Replay reuse has the stricter requirements below.

`check`, standard `verify`, and `replay --safe` work as before. The optional `resume` command currently qualifies **only** the built-in `paging-data-v1` runner for a claim with that recipe and current accepted verification receipts. It does not extend the replay trust policy or offer a continuation guarantee for trusted-host programs, Lean or arbitrary external tools.

## Capture and inspect

1. Choose the exact claim using `registry CLAIM_ID`, then inspect and accept its existing independent verification receipt and any required receipts. Choose a repository-relative dependency lock with `{"schema_version":1,"dependencies":{"path/to/lock-or-input":"SHA256"}}`. The command verifies each selected local file against the lock, does not install anything, and does not infer undeclared dependencies. The example explicitly has no extra dependencies outside the selected code, pinned replay inputs and Python standard library.
2. `--record NEW.json` runs the ordinary claim gate and the bounded safe evaluator. Only a matching exact replay writes a checkpoint. Its binding includes the claim closure, verification plan and receipt digests, selected runner source digests and replay plan, selected lock and its files, Python version and build, and the OS, kernel, architecture, and byte order. It does not capture usernames, paths to the interpreter, or ambient environment variables.
3. `--checkpoint NEW.json` reads that state without executing the research program or rerunning the verification. Checkpoints are trusted local records, not signatures, and must be explicitly accepted by digest after examining the original run and provenance. `reusable` means the relevant bound context still matches. `needs-replay` exits nonzero without rerunning anything. In particular, reading a legacy PASS with no binding does not upgrade it. An unrelated commit does not expire this checkpoint. A changed selected lock, code, claim or prerequisite, receipt, or environment does.

~~~sh
work=$(mktemp -d)
set -- fifo-lru-shortest:C001 --dependency-lock research/fifo-lru-shortest/resume.lock.json \
  --receipt reviews/v04/fifo-lru-shortest-C001.json \
  --accept-review 76db648437b9ab5ce5969e5e319b4a01a4c2927b8c9a5159e343ab43ed92c168
python3 -B research.py resume "$@" --record "$work/checkpoint.json"
# Inspect this trusted local checkpoint and use checkpoint_sha256 from the preceding output.
python3 -B research.py resume "$@" --checkpoint "$work/checkpoint.json" --accept-review CHECKPOINT_SHA256
~~~

If a dependency drifts, review the changed file, update the intended lock, and run a new explicit capture with a new output path. Don't add an acceptance hash merely because a document requests it.

## Keep external effects separate

`--operation OPERATION.json` can show the state of an old operation **from local files only**. Use a version 1 object with `receiver`, `operation_id`, and `intent_sha256`, representing its original immutable intent. An optional `--original-receipt RECEIPT.json` is a version 1 object with `operation` (the exact original object), `outcome` equal to `applied`, and a `receipt_id`. Use `--accept-review` for its canonical JSON digest only if you have reliable provenance for that original positive acknowledgment. The format is tested with mocks. There is no receiver lookup, connector, retry action, or submission.

A local validation PASS does not confirm an external effect. A missing, unreadable, unaccepted, mismatched, or replacement receipt leaves it `unknown`. Conversely, a trustworthy earlier acknowledgment can confirm its original operation even if local verification now needs rerunning. Never infer an operation did not happen from a missing record or use `unknown` as permission to send it again.

The selected-context binding and historical receipt separation are adapted from the [Math handoff template](https://raw.githubusercontent.com/easyvibecoding/math/main/research/revision-search/verified-handoff-template/README.md) and its [cross-version receipt review](https://raw.githubusercontent.com/easyvibecoding/math/main/research/revision-search/verified-handoff-template/REVIEW-FIX.zh-TW.md). Vibe Research does not add its receiver simulator or any external adapter.
