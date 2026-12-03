#!/usr/bin/env python3
"""Scaffold, check, and replay small, independently inspectable research topics."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import hmac
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from vibe import paging, runners


ROOT = Path(__file__).resolve().parent
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
CLAIM_ID = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*):C(?:00[1-9]|0[1-9][0-9]|[1-9][0-9]{2,})")
SEGMENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SHA256 = re.compile(r"[a-f0-9]{64}")
KINDS = {
    "conjecture", "counterexample", "observation", "derivation",
    "proved", "formal", "negative-result",
}


class Invalid(ValueError):
    """A contract, evidence integrity, or replay error."""


def require(ok, message):
    if not ok:
        raise Invalid(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def slug_ok(value):
    return isinstance(value, str) and len(value) <= 64 and SLUG.fullmatch(value)


def claim_id_ok(value):
    match = CLAIM_ID.fullmatch(value) if isinstance(value, str) else None
    return match and slug_ok(match[1])


def shape(value, fields, where):
    require(isinstance(value, dict) and set(value) == set(fields.split()),
            f"{where} must have exactly these fields: {fields}")
    return value


def nonblank(value, where):
    require(isinstance(value, str) and bool(value.strip()), f"{where} must be nonempty text")


def refs(value, where):
    require(isinstance(value, list) and all(isinstance(ref, str) for ref in value),
            f"{where} must be a list of strings")
    require(len(set(value)) == len(value), f"{where} contains duplicate references")


def question_ok(question):
    nonblank(question, "question")
    require(question.splitlines() == [question], "question must fit on one line")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def folder(path):
    require(not path.is_symlink() and path.is_dir(), f"not a regular directory: {path}")
    return path


def bytes_at(base, relative, max_bytes=None):
    require(isinstance(relative, str), "artifact path must be text")
    parts = relative.split("/")
    require(all(SEGMENT.fullmatch(part) for part in parts),
            f"expected a topic-relative path with simple segments: {relative!r}")
    path = base
    for part in parts[:-1]:
        path = folder(path / part)
    path = path / parts[-1]
    require(not path.is_symlink() and path.is_file(), f"not a regular file: {path}")
    if max_bytes is None:
        return path.read_bytes()
    with path.open("rb") as source:
        payload = source.read(max_bytes + 1)
    require(len(payload) <= max_bytes, f"{relative}: artifact exceeds the byte limit")
    return payload


@dataclass(frozen=True)
class Artifact:
    path: str
    digest: str
    data: bytes


@dataclass(frozen=True)
class Replay:
    entry: Artifact
    expected: Artifact
    inputs: tuple[Artifact, ...]
    digest: str
    runner: str = runners.HOST


@dataclass(frozen=True)
class Topic:
    claims: dict
    replay: Replay | None
    manifest: dict
    artifacts: dict[str, Artifact]


def read_evidence(topic_dir, manifest):
    artifacts = {}
    paths = set()
    recipe = manifest["replay"]
    data_recipe = isinstance(recipe, dict) and recipe.get("runner") == runners.PAGING
    for field in ("artifacts", "sources"):
        entries = manifest[field]
        require(isinstance(entries, dict), f"{field} must be an object")
        for key, entry in entries.items():
            require(SLUG.fullmatch(key), f"invalid evidence ID: {key!r}")
            if field == "sources":
                shape(entry, "url version locator", f"sources.{key}")
                for attr in ("url", "version", "locator"):
                    nonblank(entry[attr], f"sources.{key}.{attr}")
                url = urlsplit(entry["url"])
                require(url.scheme == "https" and bool(url.hostname) and url.username is None
                        and not any(ch.isspace() for ch in entry["url"]),
                        f"sources.{key}.url must be an HTTPS URL without credentials")
                require(key not in artifacts, f"duplicate evidence ID: {key}")
                continue
            shape(entry, "path sha256", f"artifacts.{key}")
            path, digest = entry["path"], entry["sha256"]
            require(isinstance(digest, str) and SHA256.fullmatch(digest),
                    f"artifacts.{key}.sha256 must be 64 lowercase hexadecimal digits")
            ceiling = None
            if data_recipe and recipe.get("request") == key:
                ceiling = paging.MAX_REQUEST_BYTES
            if data_recipe and recipe.get("expected") == key:
                ceiling = paging.MAX_RESULT_BYTES if ceiling is None else min(ceiling, paging.MAX_RESULT_BYTES)
            data = bytes_at(topic_dir, path, ceiling)
            portable_path = path.casefold()
            require(portable_path not in paths and portable_path not in {"claims.json", "readme.md", "replay.md"},
                    f"artifacts.{key} must use a distinct path outside the three contract files")
            require(sha(data) == digest, f"SHA-256 mismatch: {path}")
            paths.add(portable_path)
            artifacts[key] = Artifact(path, digest, data)
    return artifacts


def read_replay(slug, spec, artifacts):
    if spec is None:
        return None
    runner = runners.HOST
    if isinstance(spec, dict) and "runner" in spec:
        shape(spec, "runner request expected", "data replay")
        runner = spec["runner"]
        require(runner == runners.PAGING, "unsupported data replay runner (no host fallback)")
        keys = [spec["request"], spec["expected"]]
    else:
        shape(spec, "entry expected inputs", "replay")
        refs(spec["inputs"], "replay.inputs")
        keys = [spec["entry"], spec["expected"], *spec["inputs"]]
    refs(keys, "replay artifact IDs")
    require(all(key in artifacts for key in keys), "replay can only use pinned local artifacts")
    entry, expected, *inputs = (artifacts[key] for key in keys)
    if runner == runners.HOST:
        require(entry.path == "reproduce.py", "replay entry must be the topic's reproduce.py")
        require(not any(item.path.casefold().split("/")[0] == "reproduce.py" for item in inputs),
                "replay input cannot overlap the entry path")
    review_data = {
        "format": "vibe-research-replay-v1" if runner == runners.HOST else "vibe-research-data-replay-v1",
        "topic": slug,
        "recipe": spec,
        "files": [[key, artifacts[key].path, artifacts[key].digest] for key in keys],
    }
    digest = sha(json.dumps(review_data, sort_keys=True, separators=(",", ":")).encode("ascii"))
    return Replay(entry, expected, tuple(inputs), digest, runner)


def load_topic(base, slug, allow_draft=False):
    try:
        topic_dir = folder(base / slug)
        for name in ("README.md", "REPLAY.md"):
            nonblank(bytes_at(topic_dir, name).decode("utf-8"), name)
        manifest = json.loads(bytes_at(topic_dir, "claims.json", 1024 * 1024).decode("utf-8"),
                              object_pairs_hook=unique_object)
        shape(manifest, "schema_version topic question artifacts sources claims replay", "claims.json")
        require(type(manifest["schema_version"]) is int and manifest["schema_version"] == 1,
                "schema_version must be 1")
        require(manifest["topic"] == slug, "manifest topic must match the directory slug")
        question_ok(manifest["question"])
        artifacts = read_evidence(topic_dir, manifest)
        evidence_ids = set(artifacts) | set(manifest["sources"])
        claims = {}
        require(isinstance(manifest["claims"], list) and (manifest["claims"] or allow_draft),
                "draft: add at least one scoped claim before check can pass")
        for row in manifest["claims"]:
            shape(row, "id kind statement scope depends_on evidence", "claim")
            cid = row["id"]
            require(claim_id_ok(cid) and cid.split(":")[0] == slug, f"invalid claim ID: {cid!r}")
            require(cid not in claims, f"duplicate claim ID: {cid}")
            kind = row["kind"]
            require(isinstance(kind, str) and kind in KINDS, f"{cid}: invalid kind {kind!r}")
            for field in ("statement", "scope"):
                nonblank(row[field], f"{cid}.{field}")
            for field in ("depends_on", "evidence"):
                refs(row[field], f"{cid}.{field}")
            require(all(claim_id_ok(dep) for dep in row["depends_on"]), f"{cid}: invalid dependency ID")
            missing = set(row["evidence"]) - evidence_ids
            require(not missing, f"{cid}: unknown evidence: {', '.join(sorted(missing))}")
            require(kind == "conjecture" or bool(row["evidence"]), f"{cid}: {kind} needs evidence")
            claims[cid] = row
        return Topic(claims, read_replay(slug, manifest["replay"], artifacts), manifest, artifacts)
    except (ValueError, OSError) as exc:
        raise Invalid(f"research/{slug}: {exc}") from exc


def check_topics(root, selected, allow_drafts=False):
    base = folder(root / "research")
    slugs = sorted(path.name for path in base.iterdir() if path.is_dir() and not path.name.startswith("."))
    if selected is not None:
        slugs = [selected]
    require(bool(slugs), "no research topics found")
    cache = {}

    def get(slug):
        require(slug_ok(slug), f"invalid topic slug: {slug!r}")
        if slug not in cache:
            cache[slug] = load_topic(base, slug, allow_drafts)
        return cache[slug]

    finished, active = set(), set()

    def visit(cid):
        if cid in finished:
            return
        require(cid not in active, f"cyclic dependency at {cid}")
        active.add(cid)
        claim = get(cid.split(":")[0]).claims.get(cid)
        require(claim is not None, f"unknown dependency: {cid}")
        for dep in claim["depends_on"]:
            visit(dep)
        active.remove(cid)
        finished.add(cid)

    for slug in slugs:
        for cid in get(slug).claims:
            visit(cid)
    return {slug: get(slug) for slug in slugs}, len(finished)


def scaffold(root, slug, question, ui):
    require(slug_ok(slug), "slug must be at most 64 lowercase letters, digits, or hyphen-separated words")
    question_ok(question)
    base = root / "research"
    base.mkdir(exist_ok=True)
    topic_dir = folder(base) / slug
    try:
        topic_dir.mkdir()
    except FileExistsError as exc:
        raise Invalid(f"topic already exists: research/{slug}") from exc
    (topic_dir / "evidence").mkdir()
    manifest = {
        "schema_version": 1, "topic": slug, "question": question, "artifacts": {},
        "sources": {}, "claims": [], "replay": None,
    }
    files = {
        "README.md": (
            f"# {slug}\n\n## Question\n\n> {question}\n\n"
            "## First result and scope\n\nDraft. Define the testable claim, assumptions, and boundaries.\n\n"
            "## Evidence and independent review\n\nLink the evidence and describe what was checked or is still open.\n\n"
            "## Failed paths and next step\n\nKeep informative failures, limitations, and the next decision here.\n"
        ),
        "claims.json": json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        "REPLAY.md": (
            "# Replay\n\nDraft. Record prerequisites, fixed inputs, steps, expected result, "
            "and which claim IDs the run does and does not cover.\n\n"
            f"Inspect the machine replay plan with `python3 research.py replay {slug}` "
            "from the repository root after registering a replay recipe.\n"
        ),
    }
    for name, content in files.items():
        with (topic_dir / name).open("x", encoding="utf-8", newline="\n") as out:
            out.write(content)
    print(ui.text("scaffold", slug=slug))


def replay(root, slug, review_sha, ui, as_json=False, *, safe=False, trusted_host=False):
    topics, _ = check_topics(root, slug)
    plan = topics[slug].replay
    require(plan is not None, f"no machine replay for {slug}; see research/{slug}/REPLAY.md")
    is_data = plan.runner != runners.HOST
    if review_sha is None and not safe and not trusted_host:
        if as_json:
            def details(item):
                return {"path": item.path, "sha256": item.digest}
            payload = {"status": "plan-only", "topic": slug, "entry": details(plan.entry),
                       "inputs": [details(item) for item in plan.inputs],
                       "expected_stdout": details(plan.expected), "review_sha256": plan.digest}
            if is_data:
                payload["runner"] = plan.runner
            print(json.dumps(payload, indent=2))
            return
        print(ui.text("replay_plan", slug=slug))
        engine = plan.runner if is_data else "Python -I -S -B"
        print(f"  {engine} {plan.entry.path}  sha256={plan.entry.digest}")
        for item in plan.inputs:
            print(f"  {ui.text('input')} {item.path}  sha256={item.digest}")
        print(f"  {ui.text('expected')} {plan.expected.path}  sha256={plan.expected.digest}")
        print(f"  {ui.text('review_hash')}: {plan.digest}")
        print(ui.text("safe_mode" if is_data else "host_mode"))
        return
    if is_data:
        require(safe and not trusted_host and review_sha is None, ui.text("safe_mode"))
        stdout = runners.run_safe(plan.runner, plan.entry.data)
    else:
        require(trusted_host and not safe and review_sha is not None, ui.text("host_mode"))
        require(SHA256.fullmatch(review_sha) and hmac.compare_digest(review_sha, plan.digest),
                "review SHA-256 does not match the current plan; inspect the files and re-run plan mode")
        result = runners.run_trusted_python(plan.entry, plan.inputs)
        require(result.returncode == 0, f"{slug}: replay exited {result.returncode}: {result.stderr[:500]!r}")
        require(not result.stderr, f"{slug}: unexpected stderr: {result.stderr[:500]!r}")
        stdout = result.stdout
    require(stdout == plan.expected.data,
            f"{slug}: stdout mismatch (expected {plan.expected.digest}, got {sha(stdout)})")
    if as_json:
        payload = {"status": "pass", "topic": slug, "stdout_bytes": len(stdout),
                   "stdout_sha256": plan.expected.digest}
        if is_data:
            payload["runner"] = plan.runner
        print(json.dumps(payload, indent=2))
    else:
        print(ui.text("replay_pass", slug=slug, size=len(stdout), path=plan.expected.path))


def main():
    from vibe import VERSION
    from vibe.cli import add_commands, dispatch
    from vibe.i18n import choose, environment_record

    probe = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    probe.add_argument("--lang")
    ui = choose(probe.parse_known_args()[0].lang)
    parser = argparse.ArgumentParser(description=ui.text("app"), allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"vibe-research {VERSION}")
    parser.add_argument("--lang", metavar="LOCALE", help=ui.text("lang"))
    commands = parser.add_subparsers(dest="command", required=True)
    lang = commands.add_parser("locale", help=ui.text("locale"))
    lang.add_argument("--json", action="store_true")
    commands.add_parser("environment", help=ui.text("environment"))
    start = commands.add_parser("scaffold", help=ui.text("scaffold_help"))
    start.add_argument("slug")
    start.add_argument("question")
    check = commands.add_parser("check", help=ui.text("check_help"))
    check.add_argument("slug", nargs="?")
    check.add_argument("--json", action="store_true")
    run = commands.add_parser("replay", help=ui.text("replay_help"))
    run.add_argument("slug")
    run.add_argument("--run-reviewed", metavar="SHA256", help=ui.text("run_reviewed"))
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--safe", action="store_true", help=ui.text("safe_mode"))
    mode.add_argument("--trusted-host", action="store_true", help=ui.text("host_mode"))
    run.add_argument("--json", action="store_true")
    add_commands(commands, ui)
    args = parser.parse_args()
    try:
        if args.command == "locale":
            print(json.dumps({"language": ui.language, "source": ui.source}) if args.json
                  else ui.text("language", language=ui.language))
        elif args.command == "environment":
            print(json.dumps(environment_record(), indent=2))
        elif args.command == "scaffold":
            scaffold(ROOT, args.slug, args.question, ui)
        elif args.command == "check":
            topics, reachable = check_topics(ROOT, args.slug)
            claims = [row for topic in topics.values() for row in topic.claims.values()]
            supported = sum(bool(row["evidence"]) for row in claims)
            if args.json:
                print(json.dumps({"status": "pass", "scope": "structure-and-integrity-only",
                                  "topics": len(topics), "claims": len(claims), "citing_evidence": supported,
                                  "reachable_claims": reachable}, indent=2))
            else:
                print(ui.text("check", topics=len(topics), claims=len(claims), cited=supported, reachable=reachable))
        elif args.command == "replay":
            replay(ROOT, args.slug, args.run_reviewed, ui, args.json, safe=args.safe, trusted_host=args.trusted_host)
        else:
            return dispatch(ROOT, args, ui)
    except (ValueError, OSError, RecursionError) as exc:
        print(ui.text("error", detail=exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
