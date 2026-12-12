"""Optional, data-only cross-agent views over the existing round store."""

from time import time_ns

from research import SHA256, nonblank, refs, require, shape
from . import resume, verify
from .registry import digest, json_text, read_json


def _binding(registry, slug, cid):
    require(isinstance(cid, str) and cid in registry.topics[slug].claims, "pin a local claim")
    plans = {key: verify.review_plan(registry, key).digest for key in registry.prerequisites([cid])}
    return {"schema_version": 1, "claim": cid, "closure_sha256": registry.lookup(cid)["closure_sha256"],
            "verifiers": plans}


def _lock(registry, slug, path):
    lock = shape(read_json(path), "schema_version claim closure_sha256 verifiers started_ns deadline_ns", "lock")
    start, end = lock["started_ns"], lock["deadline_ns"]
    require(type(start) is int and type(end) is int and 0 < start < end, "invalid research window")
    expected = _binding(registry, slug, lock["claim"])
    require(digest(lock) == digest(dict(expected, started_ns=start, deadline_ns=end)),
            "stale original claim, scope, evidence or verifier")
    return lock


def _event_hash(row):
    event = row["continuation"]
    return digest({**row, "continuation": {k: v for k, v in event.items() if k != "sha256"}})


def validate_event(row):
    event = shape(row["continuation"],
                  "lock_sha256 previous_sha256 recorded_ns by untouched stopped operation closures sha256",
                  "continuation")
    nonblank(event["by"], "checkpoint sender")
    refs(event["untouched"], "untouched")
    for branch in event["untouched"]:
        nonblank(branch, "untouched branch")
    require(type(event["recorded_ns"]) is int and type(event["stopped"]) is bool,
            "invalid checkpoint time or state")
    if event["operation"] is not None:
        resume.operation_intent(event["operation"])
    require(_event_hash(row) == event["sha256"], "round checkpoint content changed")


def _chain(registry, history, tip, lock):
    """Walk only the selected branch. Unrelated exploration remains unrestricted."""
    chain = []
    while tip is not None:
        require(tip in history and "continuation" in history[tip], "expected a pinned earlier round")
        row = history[tip]
        event = row["continuation"]
        require(event["lock_sha256"] == digest(lock), "different continuation lock")
        require(lock["started_ns"] <= event["recorded_ns"] < lock["deadline_ns"],
                "checkpoint outside the research budget")
        require(event["closures"] == {cid: registry.lookup(cid)["closure_sha256"] for cid in row["claims"]},
                "stale cited evidence")
        if chain:
            successor = chain[-1]["continuation"]
            require(successor["previous_sha256"] == event["sha256"]
                    and successor["recorded_ns"] >= event["recorded_ns"], "stale previous checkpoint")
        chain.append(row)
        tip = row["previous"]
    return list(reversed(chain))


def checkpoint(registry, slug, history, row, args):
    lock = _lock(registry, slug, args.continuation)
    chain = _chain(registry, history, row["previous"], lock)
    # Retrying the same local write preserves the first timestamp, even after expiry.
    old = history.get(row["id"], {}).get("continuation")
    stamp = old["recorded_ns"] if old else time_ns()
    previous = chain[-1]["continuation"] if chain else None
    require(lock["started_ns"] <= stamp < lock["deadline_ns"], "research budget exhausted or clock moved back")
    require(not previous or previous["recorded_ns"] <= stamp, "checkpoint clock moved back")
    event = {"lock_sha256": digest(lock), "recorded_ns": stamp, "by": args.by,
             "previous_sha256": previous["sha256"] if previous else None,
             "untouched": args.untouched, "stopped": args.stopped,
             "operation": resume.operation_intent(read_json(args.operation)) if args.operation else None,
             "closures": {cid: registry.lookup(cid)["closure_sha256"] for cid in row["claims"]}}
    row["continuation"] = event
    event["sha256"] = _event_hash(row)
    validate_event(row)


def context(registry, report, args):
    slug = report["topic"]
    if args.pin is not None:
        require(args.out and args.budget_seconds is not None and args.budget_seconds > 0
                and not (args.continuation or args.after is not None or args.receiver is not None
                         or args.original_receipt or args.receipt or args.accept_review),
                "use --pin CLAIM --budget-seconds POSITIVE_INTEGER --out NEW_LOCK by itself")
        lock = _binding(registry, slug, args.pin)
        start = time_ns()
        lock.update(started_ns=start, deadline_ns=start + args.budget_seconds * 10**9)
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(json_text(lock))
        return {"lock": lock, "lock_sha256": digest(lock), "original": report["claims"][args.pin]}

    require(args.continuation and args.after and not args.out and args.budget_seconds is None,
            "use --continuation LOCK --after ROUND_ID --receiver NAME")
    nonblank(args.receiver, "receiver")
    require(all(SHA256.fullmatch(t) for t in args.accept_review), "accepted review must be a SHA-256")
    lock = _lock(registry, slug, args.continuation)
    history = {row["id"]: row for row in report["rounds"]}
    require(not any(row["previous"] == args.after for row in history.values()), "superseded checkpoint")
    chain = _chain(registry, history, args.after, lock)
    latest = chain[-1]
    cited = sorted({cid for row in chain for cid in row["claims"]})
    checks = verify.gate(registry, cited, args.receipt, args.accept_review)
    verified = {check["claim"]: report["claims"][check["claim"]] for check in checks
                if check["status"] == "ready" and check["claim"] in cited}
    original = lock["claim"]
    # A reviewed background citation need not be this round's answer.
    answered = any(row["outcome"]["claim"] == original for row in chain)
    accepted = answered and original in verified
    dispatches = []
    for row in chain:
        event = row["continuation"]
        operation = event["operation"]
        if operation or event["stopped"]:
            effect = (resume.intent_effect(operation, args.original_receipt, args.accept_review)
                      if operation else {"state": "unknown"})
            dispatches.append({"from_round": row["id"], "stopped": event["stopped"],
                               "operation": operation, "effect": effect, "auto_retry": False})
    require(not args.original_receipt or any(row["continuation"]["operation"] for row in chain),
            "original receipt requires a tracked operation")
    now = time_ns()
    require(now >= latest["continuation"]["recorded_ns"], "clock moved back")
    exhausted = now >= lock["deadline_ns"]
    return {"schema_version": 1, "lock_sha256": digest(lock), "after": args.after,
            "sender": latest["continuation"]["by"], "receiver": args.receiver,
            "original": report["claims"][original], "original_answered": answered, "original_accepted": accepted,
            "checks": checks, "verified": verified,
            "references": {cid: report["claims"][cid] for cid in cited if cid not in verified},
            "reported_attempts": [{"from_round": row["id"], **attempt}
                                  for row in chain for attempt in row["attempts"]],
            "untouched": latest["continuation"]["untouched"], "dispatches": dispatches,
            "deadline_ns": lock["deadline_ns"], "budget": "exhausted" if exhausted else "active",
            "next_check": None if exhausted or accepted else latest["next"]}
