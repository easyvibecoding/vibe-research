"""Read-only repository view and content-addressed claim dependency graph."""

import json
from collections import defaultdict

from research import Invalid, bytes_at, check_topics, sha, unique_object


def canonical(value):
    """Canonical bytes used for identities, not signatures."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return sha(canonical(value))


def json_text(value):
    return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (ValueError, OSError) as exc:
        raise Invalid(f"{path}: {exc}") from exc


class Registry:
    def __init__(self, root):
        self.root = root
        self.topics, _ = check_topics(root, None, allow_drafts=True)
        self.claims = {cid: row for topic in self.topics.values() for cid, row in topic.claims.items()}
        self.index = {}
        self.reverse = defaultdict(set)
        for cid, row in self.claims.items():
            for dep in row["depends_on"]:
                self.reverse[dep].add(cid)
        for cid in sorted(self.claims):
            self.lookup(cid)

    def topic(self, cid):
        if cid not in self.claims:
            raise Invalid(f"unknown claim: {cid}")
        return self.topics[cid.split(":")[0]]

    def lookup(self, cid):
        if cid not in self.index:
            topic = self.topic(cid)
            row = self.claims[cid]
            slug = cid.split(":")[0]
            evidence = {}
            for key in sorted(row["evidence"]):
                if key in topic.artifacts:
                    a = topic.artifacts[key]
                    evidence[key] = {"type": "artifact", "path": f"research/{slug}/{a.path}", "sha256": a.digest}
                else:
                    evidence[key] = {"type": "source", **topic.manifest["sources"][key]}
            plan = topic.manifest["replay"]
            if plan and "runner" in plan:
                replay_artifacts = [plan["request"], plan["expected"]]
            else:
                replay_artifacts = [plan["entry"], plan["expected"], *plan["inputs"]] if plan else []
            executed = set(row["evidence"]).intersection(replay_artifacts)
            replay = {"guide": f"research/{slug}/REPLAY.md",
                      "review_sha256": topic.replay.digest if executed else None}
            if plan and "runner" in plan:
                replay["runner"] = plan["runner"]
            facts = {
                "id": cid, "kind": row["kind"], "statement": row["statement"], "scope": row["scope"],
                "depends_on": sorted(row["depends_on"]), "evidence": evidence, "replay": replay,
            }
            local = digest(facts)
            inputs = {dep: self.lookup(dep)["closure_sha256"] for dep in facts["depends_on"]}
            self.index[cid] = {**facts, "claim_sha256": local, "inputs": inputs,
                               "closure_sha256": digest({"claim": local, "inputs": inputs})}
        return self.index[cid]

    def artifact(self, cid, key):
        topic = self.topic(cid)
        if not isinstance(key, str) or key not in topic.artifacts:
            raise Invalid(f"{cid}: verification needs a registered local artifact for {key!r}")
        return topic.artifacts[key]

    def local_json(self, cid, name):
        self.topic(cid)
        topic_dir = self.root / "research" / cid.split(":")[0]
        path = topic_dir / name
        if not path.exists() and not path.is_symlink():
            return None
        return json.loads(bytes_at(topic_dir, name).decode("utf-8"), object_pairs_hook=unique_object)

    def snapshot(self):
        return {"schema_version": 1, "claims": {k: self.index[k] for k in sorted(self.index)}}

    def affected(self, cid):
        self.lookup(cid)
        direct = self.reverse[cid]
        pending = list(direct)
        downstream = set()
        while pending:
            current = pending.pop()
            if current not in downstream:
                downstream.add(current)
                pending.extend(self.reverse[current])
        return sorted(direct), sorted(downstream - direct)

    def prerequisites(self, ids):
        seen = set()
        pending = list(ids)
        while pending:
            cid = pending.pop()
            if cid not in seen:
                seen.add(cid)
                pending.extend(self.lookup(cid)["depends_on"])
        return sorted(seen)
