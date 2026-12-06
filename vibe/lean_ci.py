"""Plan and run Lean builds without issuing independent-review receipts."""

import json

from research import bytes_at, claim_id_ok, refs, require, shape, unique_object
from . import verify
from .registry import digest, json_text


def _data(directory, path):
    return json.loads(bytes_at(directory, path, 1024 * 1024).decode("utf-8"), object_pairs_hook=unique_object)


def _archive(registry, topic, relative):
    require(topic in registry.topics and isinstance(relative, str) and relative.startswith("evidence/"),
            f"{topic}: archive must point to local topic evidence")
    report = _data(registry.root / "research" / topic, relative)
    shape(report, "schema_version kind mode status toolchain results", f"{topic} Lean archive")
    require(type(report["schema_version"]) is int and report["schema_version"] == 1
            and report["kind"] == "lean-build" and report["mode"] == "one-off" and report["status"] == "passed",
            f"{topic}: archive needs a successful one-off Lean build report")
    entries = report["results"]
    require(isinstance(entries, list) and entries, f"{topic}: archive has no verified Lean declarations")
    claims = []
    for entry in entries:
        require(isinstance(entry, dict) and entry.get("status") == "passed" and claim_id_ok(entry.get("claim")),
                f"{topic}: archive includes an incomplete build result")
        claim = entry["claim"]
        require(claim in registry.topics[topic].claims and registry.lookup(claim)["kind"] == "formal",
                f"{topic}: invalid archived formal claim {claim}")
        pin, current = _entry(registry, claim)
        stored = entry.get("plan")
        result = entry.get("result")
        require(isinstance(stored, dict) and digest(stored) == entry.get("plan_sha256"),
                f"{claim}: archive plan digest mismatch")
        # Keep the verifier implementation that actually ran as historical evidence.
        require({k: v for k, v in stored.items() if k != "implementation"} ==
                {k: v for k, v in current.summary.items() if k != "implementation"},
                f"{claim}: archived proof inputs changed")
        require(isinstance(result, dict) and report["toolchain"] == result.get("toolchain") == pin
                and result.get("declaration") == current.spec["declaration"]
                and result.get("checked_type") == current.spec["expected_type"]
                and result.get("coverage") == current.spec["coverage"],
                f"{claim}: archive result does not match the Lean declaration")
        axioms = result.get("axioms")
        require(isinstance(axioms, list) and all(isinstance(axiom, str) for axiom in axioms)
                and set(axioms) <= set(current.spec["approved_axioms"]), f"{claim}: invalid archived axiom audit")
        claims.append(claim)
    refs(claims, "archived Lean claims")
    return {"report": f"research/{topic}/{relative}", "claims": claims}


def _catalog(registry):
    config = shape(_data(registry.root, "lean-ci.json"), "schema_version active archived", "Lean CI catalog")
    require(type(config["schema_version"]) is int and config["schema_version"] == 1, "Lean CI schema_version must be 1")
    active = config["active"]
    refs(active, "active Lean claims")
    require(all(claim_id_ok(cid) for cid in active), "active Lean claims must use exact claim IDs")
    archived = config["archived"]
    require(isinstance(archived, dict), "archived Lean topics must map topic IDs to reports")
    require(all(cid.split(":")[0] not in archived for cid in active), "an archived topic cannot be active in Lean CI")
    return sorted(active), {topic: _archive(registry, topic, archived[topic]) for topic in sorted(archived)}


def _entry(registry, claim):
    review = verify.review_plan(registry, claim)
    require(review.spec["profile"] == "lean4", f"{claim}: select a Lean 4 verification profile")
    pin = registry.artifact(claim, review.spec["toolchain"]).data.decode("ascii").strip()
    return pin, review


def plan(registry, claim=None):
    if claim is not None:
        pin, review = _entry(registry, claim)
        return {"claim": claim, "toolchain": pin, "plan_sha256": review.digest, "plan": review.summary}

    active, archived = _catalog(registry)
    jobs = {}
    for cid in active:
        pin, review = _entry(registry, cid)
        jobs.setdefault(pin, []).append({"claim": cid, "declaration": review.spec["declaration"],
                                        "coverage": review.spec["coverage"], "plan_sha256": review.digest})
    return {"schema_version": 1, "toolchains": sorted(jobs), "jobs": jobs, "archived": archived}


def run(registry, claim, toolchain, lean_bin, trusted_host, reviewed, output):
    require(trusted_host, "Lean CI compilation requires explicit --trusted-host permission")
    require(output is None or (output.parent.is_dir() and not output.exists() and not output.is_symlink()),
            "write a new build report in an existing directory")
    if claim is None:
        require(reviewed is None, "--run-reviewed applies only to a one-off --claim")
        schedule = plan(registry)
        require(toolchain in schedule["jobs"], "no active Lean CI claims for that exact toolchain")
        entries = schedule["jobs"][toolchain]
        mode = "ci"
    else:
        entry = plan(registry, claim)
        require(reviewed == entry["plan_sha256"], "one-off Lean compilation needs the reviewed plan digest")
        toolchain, entries, mode = entry["toolchain"], [entry], "one-off"

    results = []
    for entry in entries:
        cid = entry["claim"]
        _, review = _entry(registry, cid)
        require(review.digest == entry["plan_sha256"], f"{cid}: verification plan changed during build planning")
        row = {"claim": cid, "plan_sha256": review.digest, "plan": review.summary}
        try:
            result = verify.result_for(registry, cid, review, lean_bin, trusted_host=True)
        except (OSError, ValueError) as exc:
            row.update(status="failed", error=str(exc))
        else:
            row.update(status="passed", result=result)
        results.append(row)

    status = "passed" if all(row["status"] == "passed" for row in results) else "failed"
    report = {"schema_version": 1, "kind": "lean-build", "mode": mode, "status": status,
              "toolchain": toolchain, "results": results}
    if output is not None:
        with output.open("x", encoding="utf-8") as out:
            out.write(json_text(report))
    return report
