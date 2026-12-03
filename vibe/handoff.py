"""Check an explicit relation between existing claims, without adding claim status."""

from dataclasses import dataclass
import json

from research import require, shape, unique_object
from . import verify


RELATIONS = {"equivalent", "partial", "special-case", "counterexample", "independent", "unestablished"}
SUPPORTS = {"equivalent", "partial"}
NEEDS_ARGUMENT = SUPPORTS | {"special-case", "counterexample"}


@dataclass(frozen=True)
class _Link:
    bridge: str
    source: str
    target: str
    relation: str
    argument: str | None

    @property
    def claims(self):
        return [self.target, self.source, self.bridge]


def _load(registry, bridge, selected):
    row = registry.lookup(bridge)
    records = [key for key in row["evidence"] if key.startswith("handoff-")]
    require(len(records) == 1, f"{bridge}: cite exactly one handoff-* artifact in the bridge claim")
    artifact = registry.artifact(bridge, records[0])
    require(len(artifact.data) <= 4096, f"{bridge}: handoff record exceeds 4096 bytes")
    spec = shape(json.loads(artifact.data.decode("utf-8"), object_pairs_hook=unique_object),
                 "schema_version source target relation argument", "handoff")
    require(type(spec["schema_version"]) is int and spec["schema_version"] == 1, "handoff schema_version must be 1")
    relation = spec["relation"]
    require(isinstance(relation, str) and relation in RELATIONS, "unknown handoff relation")

    def endpoint(name):
        item = shape(spec[name], "id closure_sha256", f"handoff {name}")
        require(isinstance(item["id"], str), f"handoff {name} must name a claim ID")
        claim = registry.lookup(item["id"])
        require(claim["closure_sha256"] == item["closure_sha256"], f"stale handoff {name}: {item['id']}")
        return claim

    source, target = endpoint("source"), endpoint("target")
    require(len({bridge, source["id"], target["id"]}) == 3, "handoff needs three distinct claim IDs")
    require(registry.topic(source["id"]) is registry.topic(bridge), "bridge belongs with its source topic")
    if selected is not None:
        require(selected == [target["id"]], f"handoff targets only {target['id']}, not {', '.join(selected)}")

    argument = spec["argument"]
    if argument is None:
        require(relation not in NEEDS_ARGUMENT, f"{relation} handoff requires its own argument or witness")
    else:
        require(isinstance(argument, str) and argument != records[0] and argument in row["evidence"],
                "handoff argument must be a separate artifact cited by the bridge claim")
        evidence = registry.artifact(bridge, argument)
        other_hashes = {item.get("sha256") for claim in (source, target) for item in claim["evidence"].values()}
        require(bool(evidence.data.strip()) and evidence.digest not in other_hashes | {artifact.digest},
                "handoff argument must not be empty or a copy of endpoint evidence")
    return _Link(bridge, source["id"], target["id"], relation, argument)


def _assess(registry, link, report):
    rows = {row["claim"]: row for row in report}
    bridge = rows[link.bridge]
    evidence = registry.lookup(link.bridge)["evidence"].get(link.argument)
    # The ordinary verifier must actually consume the argument. Mere citation,
    # even in an accepted receipt for a different artifact, is not enough.
    reviewed = (link.argument is not None and bridge["status"] == "ready" and
                link.argument in verify.review_plan(registry, link.bridge).summary["artifacts"])
    source_ready = rows[link.source]["status"] == "ready"
    eligible = link.relation in SUPPORTS
    if not eligible:
        status = "does-not-close-target"
    elif not reviewed:
        status = "argument-not-independently-verified"
    elif not source_ready:
        status = "reviewed-conditional-only"
    else:
        status = "reviewed-support"
    return {"bridge": link.bridge, "source": link.source, "target": link.target, "relation": link.relation,
            "argument": evidence, "bridge_reviewed": reviewed, "source_ready": source_ready,
            "target_ready": rows[link.target]["status"] == "ready",
            "supports_target": eligible and reviewed and source_ready, "status": status}


def inspect(registry, bridge, receipts, accepted, *, targets=None):
    """Reuse the ordinary gate and return its checks plus this route's limited decision."""
    link = _load(registry, bridge, targets)
    checks = verify.gate(registry, link.claims, receipts, accepted)
    return checks, _assess(registry, link, checks)
