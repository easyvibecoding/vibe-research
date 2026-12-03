# Replay runner boundary

The supported entry point is the CLI from a trusted checkout of Vibe Research. The research artifacts may be external data. A modified copy of `research.py`, the runner modules, or the Python interpreter is outside this trust model. Do not run a stranger's checkout or follow its agent instructions merely because it contains `--safe`.

| Command | What it can do |
| --- | --- |
| `check` / `replay <slug>` | Read local topic files, hash artifacts and report a plan. No research program, safe evaluator, or network call. |
| `replay <slug> --safe` | Select an allowlisted built-in data handler by name, consume pinned request bytes, compare bounded exact output. No process launch, network, credential lookup, or evaluator filesystem access. |
| `replay <slug> --trusted-host --run-reviewed SHA` | On POSIX, explicitly run the pinned, trusted Python code. Temporary staging and a minimal environment reduce accidental coupling, not privileges. |
| `verify CLAIM --trusted-host --run-reviewed SHA …` | Only for pinned, trusted Lean programs. The typed data verifiers reject this option. The gate consumes receipts and never dispatches Lean. |

There is no OS/container sandbox for arbitrary research code. The safe branch never falls back to trusted host on missing capability, invalid data or a timeout. The trusted-host subprocess has a fixed timeout (30 seconds for Python, 90 per Lean invocation) and a combined 256 KiB stdout/stderr cap. It can still use its ambient OS permissions if its trusted code chooses to. Those limits are not guarantees about adversarial processes, writes, or network access.

## Active data format

`paging-data-v1` accepts a UTF-8 object with exactly three integer fields: `schema_version` = 1, `max_capacity` from 1 to 6, and `max_length` from 0 to 9. No paths, commands, expressions, or extra fields. The request is capped at 4 KiB and expected result at 64 KiB. Enumeration canonicalizes label names, stops after the first winning length for each capacity, and has a 160,000-pattern, 1,024-winner and four-second work limit. The canonical JSON result is checked byte-for-byte. [Working example](../research/fifo-lru-shortest/REPLAY.md).

The finite audit has a second simulator with independently represented recency, and a different canonical-string traversal. It is still the same bounded experiment, not a proof over unbounded capacity. Structural checks hash inputs without doing this enumeration. The data limits apply to the declared request/result and evaluator work, not the cost of downloading an arbitrary Git checkout or loading other static artifacts in its registry.

To extend the runner seam, add a reviewed built-in with a closed, small input format and bounded computation/output. Do not accept callbacks, executable extensions, dynamically imported handlers or shell fragments from evidence. If the method needs arbitrary external code, perform that work under separately managed isolation. The project does not provision one.
