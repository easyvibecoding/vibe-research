"""Assemble a pinned research argument, then check a review of that exact manuscript."""

from dataclasses import dataclass
import json

from research import SLUG, bytes_at, nonblank, refs, require, sha, shape, unique_object
from . import verify
from .registry import digest, json_text, read_json


ROLES = {
    "argument": "Argument for the locked claim",
    "certificate": "Certificates for specified instances only",
    "finite": "Bounded cross-check only",
}
MAX_FILE = 1024 * 1024


@dataclass(frozen=True)
class Bundle:
    subject: dict
    text: bytes


def _order(stages):
    done, active, order = set(), set(), []

    def visit(key):
        require(key in stages, f"missing stage dependency: {key}")
        require(key not in active, f"stage dependency cycle at {key}")
        if key not in done:
            active.add(key)
            for dep in stages[key]["requires"]:
                visit(dep)
            active.remove(key)
            done.add(key)
            order.append(key)

    for key in stages:
        visit(key)
    return order


def _stages(registry, lock, rows):
    require(isinstance(rows, dict) and 1 <= len(rows) <= 64, "integration needs 1–64 named stages")
    main = lock["id"]
    producers, claims = {}, {}
    for key, row in rows.items():
        require(SLUG.fullmatch(key) and key != "manuscript", f"invalid integration stage: {key}")
        shape(row, "role claim scope requires inputs outputs section", f"stage {key}")
        role, cid = row["role"], row["claim"]
        require(isinstance(role, str) and role in ROLES, f"{key}: unknown stage role")
        require(isinstance(cid, str) and cid.split(":")[0] == main.split(":")[0],
                f"{key}: select a claim from the same topic")
        claim = claims[key] = registry.lookup(cid)
        if role == "argument":
            require(cid == main, f"{key}: argument must address the exact locked claim, not a branch")
        else:
            kinds = {"observation", "counterexample"} if role == "certificate" else {"observation"}
            require(cid != main and claim["kind"] in kinds,
                    f"{key}: instance or bounded evidence cannot stand in for the locked claim")
        nonblank(row["scope"], f"{key} evidence scope")
        for field in ("requires", "inputs", "outputs"):
            refs(row[field], f"{key}.{field}")
        section = row["section"]
        require(isinstance(section, str) and section in row["outputs"]
                and set(row["outputs"]) <= set(claim["evidence"]),
                f"{key}: manuscript section and other outputs must be cited by the stage claim")
        for art in row["inputs"] + row["outputs"]:
            registry.artifact(main, art)
        for art in row["outputs"]:
            require(art not in producers, f"multiple producers for artifact {art}")
            producers[art] = key
    require(any(row["role"] == "argument" for row in rows.values()), "no argument for the locked main claim")
    order = _order(rows)
    for key in order:
        row = rows[key]
        deps = {producers[art] for art in row["inputs"] if art in producers}
        require(deps == set(row["requires"]), f"{key}: direct stage dependencies must match consumed outputs")
        if row["role"] == "argument":
            require(all(rows[dep]["role"] == "argument" for dep in deps),
                    f"{key}: finite or instance evidence cannot be a general argument prerequisite")
    checks = {claims[key]["id"] for key in order if rows[key]["role"] != "argument"}
    require(not checks.intersection(registry.prerequisites([main])),
            "finite or instance claim cannot be a prerequisite of the locked general argument")
    return order, claims


def build(registry, topic):
    require(topic in registry.topics, f"unknown topic: {topic}")
    raw = bytes_at(registry.root / "research" / topic, "integration.json", MAX_FILE)
    spec = shape(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object),
                 "schema_version author main_claim stages", "integration.json")
    require(type(spec["schema_version"]) is int and spec["schema_version"] == 1, "integration schema_version must be 1")
    nonblank(spec["author"], "integration author")
    lock = shape(spec["main_claim"], "id closure_sha256", "main claim lock")
    main = lock["id"]
    require(isinstance(main, str) and main in registry.topics[topic].claims, "locked claim must belong to this topic")
    row = registry.lookup(main)
    require(row["closure_sha256"] == lock["closure_sha256"], f"{main}: locked main claim changed")
    stages = spec["stages"]
    order, claims = _stages(registry, lock, stages)
    bindings, sections = {}, {}

    def files(keys):
        return {key: {"path": art.path, "sha256": art.digest} for key in keys
                for art in (registry.artifact(main, key),)}

    for key in order:
        stage, claim = stages[key], claims[key]
        art = registry.artifact(main, stage["section"])
        section = art.data.decode("utf-8").strip()
        require(art.path.endswith(".md") and section, f"{key}: section must be a nonempty Markdown artifact")
        sections[key] = section
        current = {"role": stage["role"], "claim": claim["id"], "claim_closure_sha256": claim["closure_sha256"],
                   "scope": stage["scope"], "inputs": files(stage["inputs"]), "outputs": files(stage["outputs"]),
                   "dependencies": {dep: bindings[dep]["stage_sha256"] for dep in stage["requires"]}}
        bindings[key] = {**current, "stage_sha256": digest(current)}

    # Put the exact argument first, regardless of the independent checks' execution order.
    reading = sorted(order, key=lambda key: stages[key]["role"] != "argument")
    parts = [f"# {registry.topics[topic].manifest['question']}", "## Locked claim",
             f"**{main}** · {row['statement']}", f"**Scope.** {row['scope']}",
             "This is a local manuscript for review, not paper readiness or formal verification. "
             "Instance certificates and finite checks are not evidence of the unrestricted theorem."]
    for key in reading:
        role = stages[key]["role"]
        parts.extend((f"## {ROLES[role]}", f"**Stage `{key}`.** {stages[key]['scope']}", sections[key]))
    text = ("\n\n".join(parts) + "\n").encode("utf-8")
    require(len(text) <= MAX_FILE, "assembled manuscript exceeds the byte limit")
    subject = {"topic": topic, "author": spec["author"], "main_claim": lock, "integration_sha256": sha(raw),
               "stage_order": order, "stages": bindings, "manuscript_sha256": sha(text)}
    return Bundle(subject, text)


def assemble(registry, topic, output):
    bundle = build(registry, topic)
    if output is not None:
        output.mkdir(parents=True, exist_ok=False)
        (output / "manuscript.md").write_bytes(bundle.text)
        request = {"schema_version": 1, "kind": "integration-review", "subject": bundle.subject,
                   "reviewer": {"id": "", "provenance": ""}, "verdict": "pending",
                   "checks": {key: {"verdict": "pending", "finding": ""}
                              for key in (*bundle.subject["stage_order"], "manuscript")}}
        (output / "review-request.json").write_text(json_text(request), encoding="utf-8")
    return {"status": "assembled" if output is not None else "plan-only", "subject": bundle.subject}


def accept(registry, topic, manuscript, review_path, accepted):
    bundle = build(registry, topic)
    require(bytes_at(manuscript.parent, manuscript.name, MAX_FILE) == bundle.text,
            "stale manuscript: reassemble before reviewing")
    review = shape(read_json(review_path), "schema_version kind subject reviewer verdict checks", "integration review")
    require(type(review["schema_version"]) is int and review["schema_version"] == 1
            and review["kind"] == "integration-review", "expected a version 1 integration review")
    require(review["subject"] == bundle.subject, "stale integration review: stage versions or manuscript changed")
    by = shape(review["reviewer"], "id provenance", "integration reviewer")
    verify.reviewer_valid(bundle.subject["author"], by["id"], by["provenance"])
    require(digest(review) == accepted, "explicitly accept the exact review after checking its independence and scope")
    checks = review["checks"]
    require(isinstance(checks, dict) and set(checks) == set(bundle.subject["stage_order"]) | {"manuscript"},
            "integration review must address each stage and the finished manuscript")
    blockers = []
    for key, value in checks.items():
        item = shape(value, "verdict finding", f"review of {key}")
        nonblank(item["finding"], f"review of {key} finding")
        require(item["verdict"] in ("pass", "block"), f"{key}: review verdict must be pass or block")
        if item["verdict"] == "block":
            blockers.append(f"{key}: {item['finding']}")
    require(review["verdict"] == "pass" and not blockers, "integration review blocked " + " | ".join(blockers))
    return {"status": "accepted-scoped-integration", "subject": bundle.subject,
            "review_sha256": accepted, "reviewer": by, "paper_gate": "not-run"}
