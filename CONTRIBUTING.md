# Contributing

You can contribute in English, Traditional Chinese, or Spanish. Describe the actual problem, the smallest shareable reproduction, and what you observed. English is the canonical technical reference; translations should follow it without translating IDs, option names, data, or exact replay output. See [localization](docs/localization.md).

- For framework edits, run `python3 -B -m unittest discover -s tests -v` and `python3 -B research.py check` from the root. For a changed evidence boundary, include a negative case. When changing the Lean adapter, exercise the optional real-Lean tests using `VIBE_TEST_LEAN`. Document a missing runtime rather than claiming a pass.
- For research examples, prefer tiny synthetic or lawfully shareable inputs. State limits, pin exact artifacts, and do not imply independent review when only replayed. A checksum does not establish scientific correctness.
- Avoid opaque dependencies and automatic publishing. Describe what the patch changes and what it leaves manual. No real credentials, private logs, transcripts, user data or unpublished research in issues or PRs.
- By contributing material to this repo, you are offering it under the repository's [MIT license](LICENSE). Include attribution for work you are allowed to share, and flag incompatible material before including it.

Be respectful and specific. Critique claims and code rather than the contributor. Harassment, discriminatory remarks and deliberate disclosure of someone's private information are not welcome. Use GitHub's reporting controls for abusive content. For a security concern use [private reporting](SECURITY.md), not a public issue.
