"""Typed independent verification requests, receipts, and readiness."""

from dataclasses import dataclass
import json
from pathlib import Path
import random

from research import Invalid, claim_id_ok, nonblank, require, shape, sha
from . import lean, paging, paging_review, runners
from .registry import digest, json_text, read_json


def data(registry, cid, key):
    return json.loads(registry.artifact(cid, key).data.decode("utf-8"))


def verification_file(registry, cid):
    config = registry.local_json(cid, "verification.json")
    require(config is not None, f"{cid}: no verification.json; use a short note or register an independent verifier")
    shape(config, "schema_version author claims", f"{cid} verification.json")
    require(type(config["schema_version"]) is int and config["schema_version"] == 1,
            "verification.json schema_version must be 1")
    nonblank(config["author"], "evidence author")
    require(isinstance(config["claims"], dict), "verification claims must be an object")
    require(all(key in registry.topic(cid).claims for key in config["claims"]),
            "verification.json contains a claim not in this topic")
    spec = config["claims"].get(cid)
    require(isinstance(spec, dict) and isinstance(spec.get("profile"), str),
            f"{cid}: no typed verifier configured")
    return config["author"], spec


@dataclass(frozen=True)
class Review:
    summary: dict
    spec: dict

    @property
    def digest(self):
        return digest(self.summary)


def review_plan(registry, cid, stack=()):
    require(cid not in stack, f"cyclic verification configuration at {cid}")
    row = registry.lookup(cid)
    author, spec = verification_file(registry, cid)
    profile = spec["profile"]
    upstream = None
    if profile == "exact-median-counterexample":
        shape(spec, "profile witness expected", cid)
        require(row["kind"] == "counterexample", f"{cid}: profile requires a counterexample claim")
        needed = [spec["witness"], spec["expected"]]
    elif profile == "controlled-prefix-benchmark":
        shape(spec, "profile fixture raw protocol", cid)
        require(row["kind"] == "observation", f"{cid}: profile requires an observation claim")
        needed = [spec["fixture"], spec["raw"], spec["protocol"]]
    elif profile == "bounded-adoption":
        shape(spec, "profile benchmark policy", cid)
        require(row["kind"] == "observation" and spec["benchmark"] in row["depends_on"],
                f"{cid}: adoption requires a direct benchmark dependency")
        dependency = review_plan(registry, spec["benchmark"], (*stack, cid))
        require(dependency.spec["profile"] == "controlled-prefix-benchmark", f"{cid}: wrong benchmark profile")
        upstream = dependency.digest
        needed = [spec["policy"]]
    elif profile == "paging-shortest-finite":
        shape(spec, "profile request expected", cid)
        require(row["kind"] == "observation", f"{cid}: paging profile is finite observation only")
        require(registry.topic(cid).manifest["replay"] ==
                {"runner": runners.PAGING, "request": spec["request"], "expected": spec["expected"]},
                f"{cid}: verification and restricted replay must cite the same request and expected result")
        needed = [spec["request"], spec["expected"]]
    elif profile == "lean4":
        needed = sorted(lean.validate(registry, cid, spec))
    else:
        raise Invalid(f"{cid}: unknown verifier profile {profile!r}")
    artifacts = {}
    for key in needed:
        a = registry.artifact(cid, key)
        require(key in row["evidence"], f"{cid}: verifier input {key} is not cited as claim evidence")
        artifacts[key] = {"path": a.path, "sha256": a.digest}
    runner = Path(__file__)
    modules = [runner, runner.with_name("registry.py"), registry.root / "research.py"]
    if profile == "lean4":
        modules.extend([Path(lean.__file__), Path(runners.__file__)])
    elif profile == "paging-shortest-finite":
        modules.extend([Path(paging.__file__), Path(paging_review.__file__), Path(runners.__file__)])
    summary = {
        "schema_version": 1, "claim": cid, "profile": profile, "author": author,
        "claim_sha256": row["claim_sha256"], "closure_sha256": row["closure_sha256"],
        "dependency_inputs": row["inputs"], "verifier_spec": spec, "verifier_dependency": upstream,
        "artifacts": artifacts, "implementation": {path.name: sha(path.read_bytes()) for path in modules},
    }
    return Review(summary, spec)


def exact_median(registry, cid, spec):
    witness = data(registry, cid, spec["witness"])
    require(isinstance(witness, list) and len(witness) == 3
            and all(isinstance(row, list) and len(row) == 3 for row in witness), "witness is not three triples")
    items = [n for row in witness for n in row]
    require(all(type(n) is int for n in items) and len(set(items)) == 9, "premise needs nine distinct integers")

    def by_rank(nums):
        return next(n for n in nums if sum(x < n for x in nums) == len(nums) // 2)

    middle = [by_rank(row) for row in witness]
    local, pooled = by_rank(middle), by_rank(items)
    require(local != pooled, "witness satisfies the premises but does not violate equality")
    raw = (f"group_medians={','.join(map(str, middle))}\n"
           f"median_of_group_medians={local}\npooled_median={pooled}\n").encode()
    require(raw == registry.artifact(cid, spec["expected"]).data, "independent computation disagrees with pinned output")
    return {"coverage": "exact-witness", "premises": "three triples of distinct integers",
            "group_medians": middle, "median_of_group_medians": local, "pooled_median": pooled,
            "violated": "median of group medians equals pooled median"}


def benchmark(registry, cid, spec):
    fixture = shape(data(registry, cid, spec["fixture"]), "pattern length cases", "benchmark fixture")
    protocol = shape(data(registry, cid, spec["protocol"]),
                     "metric baseline candidate generator environment limitations", "benchmark protocol")
    for key in ("baseline", "candidate", "environment", "limitations"):
        nonblank(protocol[key], f"benchmark protocol {key}")
    require(protocol["metric"] == "character-comparisons" and protocol["generator"] == "python-random-threshold-v1",
            "unsupported benchmark metric or generator")
    require(fixture["pattern"] == "aa" and type(fixture["length"]) is int and 2 <= fixture["length"] <= 4096,
            "benchmark uses pattern aa and lengths 2–4096")
    cases = fixture["cases"]
    require(isinstance(cases, list) and 1 <= len(cases) <= 64, "benchmark needs 1–64 fixture rows")
    seen = set()
    expected = []
    for row in cases:
        shape(row, "seed text", "fixture row")
        seed = row["seed"]
        require(type(seed) is int and seed not in seen, "fixture seeds must be distinct integers")
        seen.add(seed)
        rng = random.Random(seed)
        text = "".join("a" if rng.random() < 0.5 else "b" for _ in range(fixture["length"]))
        require(text == row["text"], f"seed {seed} did not reproduce its pinned text")
        windows = len(text) - 1
        # Independent closed count, not the benchmark code's instrumented window loop.
        expected.append({"seed": seed, "matches": sum(text.startswith("aa", i) for i in range(windows)),
                         "baseline": 2 * windows, "candidate": windows + text[:-1].count("a")})
    require(data(registry, cid, spec["raw"]) == expected, "independent benchmark counts disagree with pinned raw rows")
    return {"coverage": "pinned-seeded-fixture", "metric": protocol["metric"], "seeds": [r["seed"] for r in expected],
            "raw_rows": expected, "baseline": sum(r["baseline"] for r in expected),
            "candidate": sum(r["candidate"] for r in expected), "limits": protocol["limitations"],
            "environment": protocol["environment"], "wall_clock_claim": False}


def result_for(registry, cid, review, lean_bin=None, *, trusted_host=False):
    spec = review.spec
    profile = spec["profile"]
    if profile == "lean4":
        require(trusted_host, "Lean verification needs explicit --trusted-host; it is not isolated")
        return lean.run(registry, cid, spec, lean_bin)
    if profile == "exact-median-counterexample":
        return exact_median(registry, cid, spec)
    if profile == "controlled-prefix-benchmark":
        return benchmark(registry, cid, spec)
    if profile == "paging-shortest-finite":
        return paging_review.check(registry.artifact(cid, spec["request"]).data,
                                   registry.artifact(cid, spec["expected"]).data)
    policy = shape(data(registry, cid, spec["policy"]), "maximum_comparisons", "adoption policy")
    limit = policy["maximum_comparisons"]
    require(type(limit) is int and limit > 0, "adoption comparison budget must be a positive integer")
    benchmark_id = spec["benchmark"]
    source = review_plan(registry, benchmark_id)
    result = benchmark(registry, benchmark_id, source.spec)
    require(result["candidate"] <= limit < result["baseline"], "adoption budget does not distinguish the two methods")
    return {"coverage": "pinned-fixture-budget-only", "depends_on": benchmark_id,
            "maximum_comparisons": limit, "candidate": result["candidate"], "baseline": result["baseline"]}


def reviewer_valid(author, by, provenance):
    nonblank(by, "reviewer identity")
    nonblank(provenance, "reviewer provenance")
    require(by.strip().casefold() != author.strip().casefold(), "evidence author cannot be its own independent reviewer")


def write_receipt(registry, cid, review, path, approved, by, provenance, lean_bin, *, trusted_host=False):
    require(approved == review.digest, "verification plan hash changed or was not reviewed")
    reviewer_valid(review.summary["author"], by, provenance)
    result = result_for(registry, cid, review, lean_bin, trusted_host=trusted_host)
    receipt = {"schema_version": 1, "plan": review.summary, "plan_sha256": review.digest,
               "reviewer": {"id": by, "provenance": provenance}, "result": result}
    with path.open("x", encoding="utf-8") as out:
        out.write(json_text(receipt))
    return receipt


def gate(registry, targets, paths, accepted):
    """A receipt isn't trustworthy just because it says pass. Acceptance binds explicit review."""
    found = {}
    for path in paths:
        receipt = read_json(path)
        shape(receipt, "schema_version plan plan_sha256 reviewer result", "receipt")
        require(type(receipt["schema_version"]) is int and receipt["schema_version"] == 1
                and isinstance(receipt["plan"], dict) and isinstance(receipt["result"], dict),
                "invalid receipt version or shape")
        cid = receipt["plan"].get("claim")
        require(claim_id_ok(cid) and cid not in found, "missing, malformed, or duplicate receipt claim")
        found[cid] = receipt
    rows = []
    for cid in registry.prerequisites(targets):
        row = {"claim": cid, "status": "blocked"}
        try:
            plan = review_plan(registry, cid)
            receipt = found.get(cid)
            require(receipt is not None, "no independent receipt")
            require(receipt["plan"] == plan.summary and receipt["plan_sha256"] == plan.digest,
                    "stale receipt: claim, dependency, evidence, or verifier inputs changed")
            receipt_sha = digest(receipt)
            row["receipt_sha256"] = receipt_sha
            reviewer = shape(receipt["reviewer"], "id provenance", "receipt.reviewer")
            reviewer_valid(plan.summary["author"], reviewer["id"], reviewer["provenance"])
            value = receipt["result"]
            if plan.spec["profile"] == "lean4":
                shape(value, "coverage declaration checked_type toolchain axioms approved_axioms dependency_revisions",
                      "Lean receipt result")
                row["coverage"] = value["coverage"]
                require(value["declaration"] == plan.spec["declaration"]
                        and value["checked_type"] == plan.spec["expected_type"]
                        and value["coverage"] == plan.spec["coverage"]
                        and value["toolchain"] == registry.artifact(cid, plan.spec["toolchain"]).data.decode("ascii").strip()
                        and value["dependency_revisions"] == {k: d["revision"] for k, d in plan.spec["dependencies"].items()}
                        and value["approved_axioms"] == sorted(plan.spec["approved_axioms"]),
                        "Lean receipt does not match declaration, type, coverage, or locked toolchain")
                require(isinstance(value["axioms"], list) and all(isinstance(a, str) for a in value["axioms"])
                        and set(value["axioms"]) <= set(plan.spec["approved_axioms"]),
                        "unsafe Lean result, including sorryAx or an unapproved axiom")
                require(value["coverage"] == "whole-theorem", "only a supporting lemma is checked; main theorem not ready")
            else:
                require(value == result_for(registry, cid, plan),
                        "receipt results do not match the independent computation")
                row["coverage"] = value["coverage"]
            require(receipt_sha in accepted, "independent provenance and statement/evidence mapping have not been explicitly accepted")
            row.update(status="ready", reviewer=reviewer, result=value)
        except (ValueError, KeyError, TypeError) as exc:
            row["reason"] = str(exc)
        rows.append(row)
    failed = {row["claim"] for row in rows if row["status"] != "ready"}
    for row in rows:
        prereqs = sorted((set(registry.prerequisites([row["claim"]])) - {row["claim"]}) & failed)
        if row["status"] == "ready" and prereqs:
            row.update(status="blocked", reason="prerequisites not ready: " + ", ".join(prereqs))
    return rows
