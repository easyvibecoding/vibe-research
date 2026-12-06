# Lean verification in the project template

The [Lean workflow](../.github/workflows/lean-ci.yml) runs active Lean claims on the repository's default branch and retains one JSON report per exact Lean version. On pull requests, [Core tests](../.github/workflows/ci.yml) validate the catalog and claim specifications. The compile job uses the merged or manually selected default-branch checkout as its trust boundary.

## Enroll an experiment

1. Inside the topic, register `VibeProof.lean` and a `lean-toolchain` containing an exact stable Lean 4 release. Cite both files in the formal claim's `evidence`. Use [the `lean-add-zero` example](../research/lean-add-zero/REPLAY.md) as the starting point.
2. In the topic's `verification.json`, register a `lean4` profile with the exact qualified declaration, expected Lean proposition, claim coverage, and allowed axioms. Pin any compatible offline `.olean` dependencies according to the [Lean verifier guide](review-and-release.md#3-optional-lean-4-proof-verification).
3. Add the claim ID to `active` in [lean-ci.json](../lean-ci.json). Multiple topics can share a version. The planner groups claims by their registered release pins, and the workflow downloads each matching official Linux release and verifies the archive against GitHub's release-asset SHA-256 digest. [Lean releases](https://github.com/leanprover/lean4/releases).

```sh
python3 -B research.py lean-ci plan
python3 -B research.py lean-ci run --toolchain leanprover/lean4:v4.26.0 \
  --lean-bin /path/to/the/installed/bin/lean --trusted-host --out /tmp/lean-build.json
```

Use a trusted checkout and the real matching Lean executable. The runner stages registered inputs, compiles the proof module, elaborates the expected proposition separately, and audits axioms. A failed claim makes the build fail and is recorded in the report. The build checks declarations and their registered scope. Use the existing independent-review workflow for provenance, formal-to-informal correspondence, and paper readiness.

## Archive a one-off experiment

Inspect the exact proof source and plan in a trusted checkout. Copy the plan digest into the one-off compile command.

```sh
python3 -B research.py lean-ci plan --claim my-topic:C001
python3 -B research.py lean-ci run --claim my-topic:C001 \
  --lean-bin /path/to/the/installed/bin/lean --trusted-host \
  --run-reviewed PLAN_SHA256 --out research/my-topic/evidence/lean-archive.json
```

After a successful readback, remove that topic's claims from `active` and map its slug to `evidence/lean-archive.json` under `archived`. The CI planner preserves the archived declaration and checks its recorded proof inputs against the registry without launching Lean for that topic. For a topic using rounds, record an archival round with `next: null`. The earlier goals and evidence remain available in the round history.
