"""Reuse only an explicitly accepted, context-bound safe replay checkpoint."""

import json
import platform
import sys

from research import SHA256, bytes_at, claim_id_ok, nonblank, require, sha, shape, unique_object
from . import runners, verify
from .registry import digest, json_text, read_json


KIND = "safe-replay-checkpoint"
SNAPSHOT = ("research.py", "vibe/runners.py", "vibe/paging.py")


def _lock(root, path):
    raw = bytes_at(root, path, 1024 * 1024)
    value = shape(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object),
                  "schema_version dependencies", "dependency lock")
    require(type(value["schema_version"]) is int and value["schema_version"] == 1
            and isinstance(value["dependencies"], dict), "expected a version 1 dependency lock")
    dependencies = value["dependencies"]
    for name, expected in dependencies.items():
        require(isinstance(expected, str) and SHA256.fullmatch(expected), f"invalid locked SHA-256 for {name}")
        require(sha(bytes_at(root, name)) == expected, f"dependency lock mismatch: {name}")
    return {"path": path, "sha256": sha(raw), "dependencies": dependencies}


def _reviews(registry, cid, paths, accepted):
    provided = {}
    for path in paths:
        row = shape(read_json(path), "schema_version plan plan_sha256 reviewer result", "verification receipt")
        require(type(row["schema_version"]) is int and row["schema_version"] == 1
                and isinstance(row["plan"], dict) and isinstance(row["result"], dict), "invalid verification receipt")
        key = row["plan"].get("claim")
        require(claim_id_ok(key) and key not in provided, "invalid or duplicate receipt claim")
        provided[key] = row
    selected = {}
    for key in registry.prerequisites([cid]):
        plan = verify.review_plan(registry, key)
        receipt = provided.get(key)
        require(receipt is not None, f"{key}: existing independent verification receipt required")
        require(receipt["plan"] == plan.summary and receipt["plan_sha256"] == plan.digest,
                f"{key}: stale verification receipt")
        token = digest(receipt)
        require(token in accepted, f"{key}: verification receipt not explicitly accepted")
        reviewer = shape(receipt["reviewer"], "id provenance", "verification reviewer")
        verify.reviewer_valid(plan.summary["author"], reviewer["id"], reviewer["provenance"])
        selected[key] = {"plan_sha256": plan.digest, "receipt_sha256": token}
    return selected


def _context(registry, cid, lock, receipts, accepted):
    row = registry.lookup(cid)
    plan = registry.topic(cid).replay
    require(plan and row["replay"]["review_sha256"] == plan.digest and plan.runner == runners.PAGING
            and plan.runner in runners.SAFE_BACKENDS,
            "resume supports only claim-linked paging-data-v1 replay. Use the ordinary path for other kinds")
    reviews = _reviews(registry, cid, receipts, accepted)
    binding = {
        "claim": cid,
        "closure_sha256": row["closure_sha256"],
        "reviews": reviews,
        "replay": {"runner": plan.runner, "plan_sha256": plan.digest,
                   "implementation": {key: sha(bytes_at(registry.root, key)) for key in SNAPSHOT}},
        "lock": _lock(registry.root, lock),
        "tools": {"python": platform.python_version(), "implementation": sys.implementation.name,
                  "build": list(platform.python_build())},
        "environment": {"os": sys.platform, "kernel": platform.release(),
                        "architecture": platform.machine(), "byteorder": sys.byteorder},
    }
    expected = {"sha256": plan.expected.digest, "bytes": len(plan.expected.data)}
    return plan, binding, expected


def record(registry, cid, lock, receipts, accepted, path):
    require(not path.exists() and not path.is_symlink(), "checkpoint output must be new")
    plan, binding, expected = _context(registry, cid, lock, receipts, accepted)
    rows = verify.gate(registry, [cid], receipts, accepted)
    require(all(row["status"] == "ready"
                and row["receipt_sha256"] == binding["reviews"][row["claim"]]["receipt_sha256"] for row in rows),
            "existing independent claim gate did not pass for the exact bound receipts")
    require(runners.run_safe(plan.runner, plan.entry.data) == plan.expected.data, "safe replay output changed")
    receipt = {"schema_version": 1, "kind": KIND, "status": "pass", "binding": binding, "output": expected}
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json_text(receipt))
    return {"state": "recorded", "checkpoint_sha256": digest(receipt), "output": expected}


def inspect(registry, cid, lock, receipts, accepted, path):
    def stale(reason, **info):
        return {"state": "needs-replay", "reason": reason, **info}

    try:
        doc = read_json(path)
    except (ValueError, OSError):
        return stale("no-readable-checkpoint")
    fields = {"schema_version", "kind", "status", "binding", "output"}
    if not (isinstance(doc, dict) and set(doc) == fields and type(doc["schema_version"]) is int
            and doc["schema_version"] == 1 and doc["kind"] == KIND and doc["status"] == "pass"
            and isinstance(doc["binding"], dict)):
        return stale("legacy-or-unbound")
    try:
        _, now, expected = _context(registry, cid, lock, receipts, accepted)
    except (ValueError, OSError) as exc:
        return stale("current-inputs-not-verified", detail=str(exc))
    then = doc["binding"]
    changed = sorted(key for key in now.keys() | then.keys() if key not in now or key not in then or now[key] != then[key])
    if changed or doc["output"] != expected:
        return stale("binding-changed", changed=changed + ([] if doc["output"] == expected else ["output"]))
    token = digest(doc)
    if token not in accepted:
        return stale("checkpoint-not-accepted", checkpoint_sha256=token)
    return {"state": "reusable", "checkpoint_sha256": token, "output": expected}


def operation_intent(value):
    target = shape(value, "schema_version receiver operation_id intent_sha256", "operation")
    require(type(target["schema_version"]) is int and target["schema_version"] == 1, "expected version 1 operation")
    for key in ("receiver", "operation_id"):
        nonblank(target[key], key)
    token = target["intent_sha256"]
    require(isinstance(token, str) and SHA256.fullmatch(token), "invalid operation intent SHA-256")
    return target


def effect(operation, original_receipt, accepted):
    """Compare local data for the original intent; never query or call a receiver."""
    return intent_effect(read_json(operation), original_receipt, accepted)


def intent_effect(value, original_receipt, accepted):
    target = operation_intent(value)
    result = {"state": "unknown", "operation_id": target["operation_id"], "reason": "no-accepted-original-receipt"}
    if original_receipt is not None:
        try:
            doc = shape(read_json(original_receipt), "schema_version operation outcome receipt_id", "operation receipt")
            nonblank(doc["receipt_id"], "original receipt ID")
            if (type(doc["schema_version"]) is int and doc["schema_version"] == 1
                    and digest(doc["operation"]) == digest(target)
                    and doc["outcome"] == "applied" and digest(doc) in accepted):
                return {"state": "confirmed", "operation_id": target["operation_id"], "receipt_id": doc["receipt_id"]}
        except (ValueError, OSError):
            pass
    return result
