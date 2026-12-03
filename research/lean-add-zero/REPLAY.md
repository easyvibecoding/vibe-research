# Replay whole theorem and supporting lemma

Read [the proof](VibeProof.lean), [the expected types and coverage](verification.json), and the [pinned toolchain](lean-toolchain). Use the existing official Lean 4.26.0 binary, not an installer or shim. The adapter will refuse the wrong version.

~~~sh
python3 research.py verify lean-add-zero:C001
python3 research.py verify lean-add-zero:C002
~~~

After checking the plan, explicitly opt in with `--trusted-host`, `--run-reviewed` and its digest, the direct `--lean-bin` path, independent reviewer and provenance, and a new receipt path. The audit compiles the proof to an .olean and compares the named theorem's raw type with the separately elaborated expected proposition up to definitional equality. No arguments or hypotheses may be silently applied or solved. It also inspects the transitive axiom list in the fresh audit invocation. C001 covers a whole theorem. C002 remains blocked from paper readiness because it checks only a supporting lemma. Test-only mutated copies demonstrate rejection for `sorryAx`, a custom axiom, an extra hypothesis, and a weaker proposition, even under the right name.
