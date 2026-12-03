# Lean smoke: whole theorem versus supporting lemma

**lean-add-zero:C001.** For every natural number `n`, `n + 0 = n`. The whole Lean statement maps to `VibeExample.addition_zero` at the pinned release, with an empty axiom allowlist.

**lean-add-zero:C002.** The broader case is neutrality on both sides `n + 0 = n` and `0 + n = n` for natural numbers. The declared Lean check for this claim intentionally covers only `VibeExample.left_zero_support`, the left-zero half. Its successful compilation is supporting evidence and must not authorize a paper labeling the broader claim formally verified.

This is a self-contained fixture using the Lean standard library, not a novel result, mathlib, or a proof copied from the math repository. [Replay](REPLAY.md) explains the pinned compiler and distinct coverage.
