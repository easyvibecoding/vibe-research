"""Read and append topic-local research rounds without running their contents."""

import json
import os
from pathlib import Path
import re
import tempfile

from research import bytes_at, folder, nonblank, question_ok, refs, require, shape, unique_object
from .registry import json_text


ROUND_NUMBER = re.compile(r"R(?:00[1-9]|0[1-9][0-9]|[1-9][0-9]{2,})")
MAX_RECORD_BYTES = 1024 * 1024
RESULT_KINDS = {
    "proved": {"proved", "formal"},
    "refuted": {"counterexample", "proved", "formal"},
}


def _number(slug, round_id):
    require(isinstance(round_id, str), "round ID must be text")
    owner, _, number = round_id.partition(":")
    require(owner == slug and ROUND_NUMBER.fullmatch(number), f"expected a round ID for {slug}: {round_id!r}")
    return int(number[1:])


def _goal(value, where):
    shape(value, "question scope stop_condition", where)
    question_ok(value["question"])
    for field in ("scope", "stop_condition"):
        nonblank(value[field], f"{where}.{field}")


def _validate(registry, slug, value, earlier, *, stored=False):
    fields = "schema_version id previous goal attempts outcome claims next"
    if stored and isinstance(value, dict) and "continuation" in value:
        from .continuation import validate_event

        validate_event(value)
        fields += " continuation"
    shape(value, fields, "round")
    require(type(value["schema_version"]) is int and value["schema_version"] == 1, "round schema_version must be 1")
    round_id = value["id"]
    number = _number(slug, round_id)
    previous = value["previous"]
    if previous is not None:
        require(_number(slug, previous) < number and previous in earlier,
                f"{round_id}: previous must be an existing earlier round: {previous}")
    _goal(value["goal"], "goal")
    if value["next"] is not None:
        _goal(value["next"], "next")
    attempts = value["attempts"]
    require(isinstance(attempts, list) and attempts, f"{round_id}: record at least one attempt")
    for attempt in attempts:
        fields = "method scope finding stop_reason"
        shape(attempt, fields, "attempt")
        for field in fields.split():
            nonblank(attempt[field], f"attempt.{field}")

    refs(value["claims"], "round claims")
    claims = {cid: registry.lookup(cid) for cid in value["claims"]}
    outcome = shape(value["outcome"], "status summary claim", "outcome")
    status, result = outcome["status"], outcome["claim"]
    require(isinstance(status, str) and (status == "unresolved" or status in RESULT_KINDS),
            f"{round_id}: expected proved, refuted, or unresolved")
    nonblank(outcome["summary"], "outcome.summary")
    if status == "unresolved":
        require(result is None, f"{round_id}: unresolved outcome must have a null result claim")
    else:
        require(isinstance(result, str) and result in claims and result.startswith(f"{slug}:")
                and claims[result]["kind"] in RESULT_KINDS[status],
                f"{round_id}: {status} outcome needs a cited result claim of an appropriate kind in {slug}")


def _directory(registry, slug):
    require(slug in registry.topics, f"unknown topic: {slug}")
    return registry.root / "research" / slug / "rounds"


def _decode(payload):
    require(len(payload) <= MAX_RECORD_BYTES, "round record exceeds the byte limit")
    return json.loads(payload.decode("utf-8"), object_pairs_hook=unique_object)


def _read(directory, name):
    return _decode(bytes_at(directory, name, MAX_RECORD_BYTES))


def _history(registry, slug, directory):
    history = {}
    if not directory.exists() and not directory.is_symlink():
        return history
    paths = sorted(folder(directory).glob("*.json"), key=lambda path: (len(path.stem), path.stem))
    for path in paths:
        row = _read(directory, path.name)
        _validate(registry, slug, row, history, stored=True)
        require(row["id"] == f"{slug}:{path.stem}", f"{path.name}: filename must match the round ID")
        history[row["id"]] = row
    return history


def record(registry, slug, source, *, continuation=None):
    directory = _directory(registry, slug)
    history = _history(registry, slug, directory)
    with source.open("rb") as handle:
        row = _decode(handle.read(MAX_RECORD_BYTES + 1))
    _validate(registry, slug, row, history)
    if continuation is not None:
        from .continuation import checkpoint

        checkpoint(registry, slug, history, row, continuation)
    name = row["id"].split(":")[1] + ".json"
    payload = json_text(row).encode("utf-8")
    require(len(payload) <= MAX_RECORD_BYTES, "round record exceeds the byte limit")
    directory.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder(directory), prefix=".round-") as staging:
        pending = Path(staging) / name
        pending.write_bytes(payload)
        try:
            # Publish the complete file atomically without replacing a concurrent writer's record.
            os.link(pending, directory / name)
            status = "recorded"
        except FileExistsError:
            require(_read(directory, name) == row, f"round already exists with different content: {row['id']}")
            status = "already-recorded"
    return {"id": row["id"], "status": status, "path": f"research/{slug}/rounds/{name}"}


def context(registry, slug):
    history = _history(registry, slug, _directory(registry, slug))
    topic = registry.topics[slug]
    claim_ids = set(topic.claims)
    claim_ids.update(cid for row in history.values() for cid in row["claims"])
    superseded = {row["previous"] for row in history.values()}
    next_steps = [{"from_round": row["id"], **row["next"]} for row in history.values()
                  if row["id"] not in superseded and row["next"] is not None]
    return {"schema_version": 1, "topic": slug, "question": topic.manifest["question"],
            "rounds": list(history.values()), "claims": {cid: registry.lookup(cid) for cid in sorted(claim_ids)},
            "next": next_steps}
