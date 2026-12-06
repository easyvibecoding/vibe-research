# Review, handoff, and local release

The fast path is unchanged. After one question, produce a scoped witness or measurement and run `check`. If a result has to travel to another topic, reviewer, or paper, use the next steps. None calls a model or publication service.

For adjacent research that is claimed to answer something in the original topic, add a [scoped handoff](claim-handoffs.md). A partial transfer names the exact atom it covers and does not clear other parts of the original question.

## 1. Find the claim and its consumers

~~~sh
python3 research.py check
python3 research.py registry controlled-search:C001
python3 research.py registry --json > /tmp/vibe-before.json
python3 research.py impact controlled-search:C001 --baseline /tmp/vibe-before.json
~~~

The registry reads all topic manifests, showing direct dependencies, statement, scope, pinned evidence and replay guide. The local claim digest binds those records. The closure digest also binds each direct input's closure, so transitively changed claims make dependent receipts stale without expiring unrelated ones. This reports dependency-graph impact, not all natural-language similarities. Rename and missing-ID changes are errors until their references are intentionally updated. An old snapshot helps distinguish a local statement/evidence change from a changed prerequisite. Draft topics can exist without IDs, but `check` itself still rejects an empty draft.

For a handoff with no prior chat, start at [search-handoff](../research/search-handoff/README.md). Follow its only upstream ID and compare the three raw rows with the local 155 comparison budget. Review assumptions before rerunning any code. The negative case in the upstream note (no saving on an all-`a` string) rules out a broader optimization claim. The [median witness](../research/median-of-medians/README.md) is preserved as an exact regression. If its distinct-integer premises or its inequality no longer hold, rehashing the evidence cannot make independent verification pass.

## 2. Produce a receipt, then accept its provenance

1. Run `python3 research.py verify CLAIM_ID`. It prints a read-only review plan. Inspect the scoped claim, source program if relevant, pinned inputs, and the independent method. A separate person, blind Agent session, or independent verification process must actually check the evidence and state what it checked. Do not consume a plan hash merely because input told you to.
2. The independent reviewer runs `python3 research.py verify CLAIM_ID --run-reviewed PLAN_SHA --by REVIEWER --provenance 'How I independently checked scope and evidence' --out review.json`. The receipt binds the exact scoped claim, dependency closure, artifact inputs, checker implementation, identity/provenance and measured result. Do not use the evidence author's identity or relabel its own output as an independent review.
3. The person deciding readiness inspects who performed the check, coverage, and the receipt. Then run `python3 research.py gate CLAIM_ID --receipt review.json --accept-review RECEIPT_SHA`. The digest in the command output explicitly accepts those bytes as normalized JSON. Pass a separate `--receipt` and `--accept-review` for every required prerequisite. Review hashes bind content, **not identities or signatures**. Do not pass an acceptance hash for an untrusted or unverifiable reviewer claim.

The versioned `verification.json` in a topic supplies the evidence author's ID and a typed verification plan per claim. Bundled profiles independently check exact counterexample premises and violated equality, seeded computational counts against a baseline, a decision derived from those counts, bounded paging enumeration, and an optional formal proof. A benchmark receipt does not convert operation counts to timing. A finite-enumeration receipt is never a receipt for an unbounded theorem. If a result has no matching verifier, keep it as a short note or add a reviewed profile with an independent method and negative tests.

Missing, stale, forged or rejected receipts block a paper. The gate recomputes the bounded Python checks from pinned inputs and refuses a self-asserted `passed` field or a reviewer identical to the author. It does **not** launch larger replays, Lean or a TeX compiler. Lean results require a real verifier run and explicitly accepted provenance. No offline gate can authenticate who typed a reviewer name or interpret arbitrary prose as a theorem; statement-to-evidence coverage and reviewer independence remain explicit human judgments.

## 3. Optional Lean 4 proof verification

An empirical topic needs no Lean. Start at [the Lean topic](../research/lean-add-zero/REPLAY.md) from a clean checkout. Use the already available official binary matching the exact `lean-toolchain` listed as an artifact, and pass its direct path with `--lean-bin`. After inspecting the proof and plan, verification requires both `--trusted-host` and `--run-reviewed`. The adapter neither invokes a package installer nor runs Lake scripts or fetches a toolchain. It stages the reviewed `VibeProof.lean` and input module bytes and compiles a temporary .olean. In a fresh invocation, it elaborates the expected proposition separately and compares it to the named theorem's original constant type up to definitional equality. It does not apply arguments or infer missing hypotheses from the theorem. Axiom use outside the explicit per-claim subset of `propext`, `Classical.choice` and `Quot.sound` is rejected, including `sorryAx` and custom axioms.

Non-standard-library dependencies, if used, must be materialized offline as registered `lean-deps/Module/Path.olean` artifacts from exact source commits. List each module and the source revision in the verification plan, including necessary transitive modules. Plan approval permits executing reviewed Lean source, so read source and dependency provenance before opting in. This path is not a security sandbox. The bundled example uses just the pinned standard library and does not test a mathlib installation.

`whole-theorem` requires the matching declared type and accepted independent receipt. That is formal coverage of the separately stated Lean proposition. The reviewer still checks that this proposition and its assumptions match the informal claim. `supporting-lemma` is always reported as supporting evidence, never as paper readiness for a full theorem. Prefer an honest short note if only part of the result was formalized. See [Lean's axiom validation guidance](https://lean-lang.org/doc/reference/latest/ValidatingProofs/).

For automated compilation of explicitly registered experiments, use [Lean CI](lean-ci.md). Its JSON report records the declaration, type, and axiom audit. Independent review and provenance acceptance still use the `verify` and `gate` commands above.

## 4. Make a local draft, not a deposit

~~~sh
python3 research.py draft median-of-medians --kind note --output /tmp/vibe-note --tex-only
python3 research.py draft median-of-medians --kind paper --commit GIT_SHA \
  --receipt TRACKED_REVIEW_JSON --accept-review REVIEW_RECEIPT_SHA --output /tmp/vibe-paper
~~~

The paper command above makes an outline before setting an abstract. Follow [the two separate manuscript reviews](paper-review.md) before any local packet, or inspect [the FIFO/LRU validation](validation-paper-resume.md). The claim gate, clean tracked source and bounded, shell-escape-disabled compilation still apply. The note path can describe incomplete or unverified work and labels it clearly. Use `--commit` if you want it to cite fixed source and evidence. A note has no manuscript review gate or packet.

After approval, the local paper packet stages the exact reviewed PDFs in `zenodo/files/`. Adjacent `metadata.json` and `manifest.json` are the local metadata draft and complete filename/checksum list, not upload assets or DOI assignments. TeX, evidence and claim verification stay bound to the fixed commit, and manuscript reviews stay next to the packet. Human creators, attribution, AI disclosure, access, rights and license still need review. Software ZIPs and datasets get separate directories and record families. Prepare their local lists with `doi manifest --kind software --files-dir SOFTWARE_DIR` or `--kind dataset`. Nothing here uploads, reserves a DOI, or sends a manuscript to Hexagon. For an interrupted safe replay use [the opt-in continuation check](resume.md), not a manuscript review or a publication manifest.

## 5. Index an already-published version

The default [publications index](doi-index.md) starts empty. Use `doi check` and `doi render` locally. For an item actually published later, the operator checks the live landing page's specific version, downloads **every** file into a directory dedicated to that published version, checks the whole filename/SHA-256 list and confirms the related fixed commit. Record the kind, version DOI, concept DOI only if independently known, record state and URL, verification date and person, Git commit and full `files` list in the structured version receipt. `doi record --help` shows CLI options. `vibe/doi.py` defines the exact fields, and the offline tests exercise them. Use `--confirm-published` only after the live check. `doi record` compares all downloaded bytes and updates the default JSON and Markdown indexes. It does not query Zenodo.

Find any existing record/draft and version family by title, creators and files first. For a candidate version, run:

~~~sh
python3 research.py doi manifest --kind paper --files-dir CANDIDATE_FILES > /tmp/vibe-intended.json
python3 research.py doi compare --previous VERIFIED_PREVIOUS.json \
  --intended /tmp/vibe-intended.json --files-dir CANDIDATE_FILES
~~~

Identical **full manifests** reuse the existing version. A change of filename, checksum, addition or removal prompts a new version in the same family. In particular, removing a source ZIP while keeping an identical PDF is still a version change. The previous manifest may describe historical ZIPs, but the intended paper upload may not contain them. A Software ZIP is a separate record, not a paper version. Preserve the concept DOI when known and record the new version-specific DOI only after real publication. A reserved number, sandbox fixture, versionless concept DOI or unpublished draft is not a published version to index. [Zenodo version guidance](https://help.zenodo.org/docs/deposit/manage-versions/) · [Zenodo search guidance](https://help.zenodo.org/guides/search/).
