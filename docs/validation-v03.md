# v0.3.0 verification

This is the historical record of the [v0.3.0 checkout](https://github.com/easyvibecoding/vibe-research/tree/3ef2d54fa36503e2aee55e5d4cabd37929696a9a). Its receipts apply there, not to a changed verifier on main.

## Test matrix

| Path | Evidence |
| --- | --- |
| macOS arm64, Python 3.15 | 22 tests, including CLI locale parity, replay boundaries, stale receipts and exact Lean proof checks using the installed 4.26.0 binary. |
| Ubuntu 24.04 / Python 3.10 and macOS 15 / Python 3.13 | Standard-runner core test matrix. See the [actual GitHub Actions run status](https://github.com/easyvibecoding/vibe-research/actions/workflows/ci.yml). These jobs do not download Lean or execute AI agents. |
| Codex | Live CLI 0.169.0 in a new session on a clean checkout. The Agent responded in Spanish, exercised Traditional Chinese and Spanish CLI summaries, observed unsupported-language fallback, and compared identical JSON replay plans. It also independently checked the pinned benchmark and handoff and produced two new receipts. |
| Claude Code, Gemini CLI | Static entry points through the common contract. Claude Code was installed but not signed in. Gemini CLI was not available on the test Mac. No live pass is claimed for either. |
| Not independently exercised | Native Windows, WSL, external mathlib dependencies, external review services, or replication with new datasets. |

The fresh Codex session wrote both receipts after about 41.3 seconds and took 56.3 seconds end to end. It checked fixed synthetic inputs and comparison counts only. Neither the timing observation nor the bounded benchmark generalizes beyond the observed setting.

## Reproduce the checks

~~~sh
python3 -B -m unittest discover -s tests -v
python3 -B research.py check --json
python3 -B research.py --lang es check fifo-vs-lru
python3 -B research.py --lang zh-TW replay fifo-vs-lru
python3 -B research.py --lang fr-FR locale --json
python3 -B research.py environment
~~~

To include real Lean tests, set `VIBE_TEST_LEAN` to the direct path of the pinned Lean 4.26.0 binary. Without it, the test suite explicitly skips the real Lean cases. [Formal coverage and replay](../research/lean-add-zero/REPLAY.md).

The v0.2 review receipts are retained for historical checkout only. They correctly fail at the gate on v0.3 because the receipt identity includes verifier inputs and code. After reviewing the independence and scope of the two v0.3 receipts, these exact digests reproduce the gate decision:

~~~sh
python3 -B research.py gate search-handoff:C001 \
  --receipt reviews/v03/controlled-search-C001.json \
  --accept-review 301af512f4791b90d86761879c8bdddd560fac074716ad4a2073b3db5604264d \
  --receipt reviews/v03/search-handoff-C001.json \
  --accept-review 16ba6710306c4f25c461a12d4c602ac7fdbdd1cc3de7ac4fa8a42b3cc02154de
~~~

The source-only distribution does not contain generated papers, staging bundles, agent transcripts, or private data. The [offline drafting and DOI workflow](review-and-release.md) continues to require explicit acceptance, a pinned checkout and a human decision before any external deposit.
