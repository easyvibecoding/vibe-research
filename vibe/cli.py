"""Additional subcommands for the shared Python entry point."""

from pathlib import Path

from research import Invalid, SHA256, require
from . import doi, handoff, lean_ci, release, rounds, verify
from .registry import Registry, digest, json_text, read_json


def output_json(data):
    print(json_text(data), end="")


def handoff_summary(ui, result):
    return ui.text("handoff_status", **{**result, "status": ui.text("handoff_" + result["status"])})


def round_context_summary(ui, report):
    print(ui.text("round_topic", topic=report["topic"], question=report["question"]))
    if not report["rounds"]:
        print(ui.text("round_empty"))
    for row in report["rounds"]:
        outcome = row["outcome"]
        print(ui.text("round_outcome", id=row["id"], status=ui.text("round_" + outcome["status"]),
                      summary=outcome["summary"]))
        for attempt in row["attempts"]:
            print(ui.text("round_attempt", **attempt))
    for claim in report["claims"].values():
        print(ui.text("round_claim", **claim))
        for evidence in claim["evidence"].values():
            print("  " + (evidence["path"] if evidence["type"] == "artifact" else evidence["url"]))
    for step in report["next"]:
        print(ui.text("round_next", **step))


def readiness(registry, targets, args):
    if args.via:
        return handoff.inspect(registry, args.via, args.receipt, args.accept_review, targets=targets)
    return verify.gate(registry, targets, args.receipt, args.accept_review), None


def approval_options(parser):
    parser.add_argument("--receipt", action="append", type=Path, default=[], metavar="JSON")
    parser.add_argument("--accept-review", action="append", default=[], metavar="RECEIPT_SHA256",
                        help="accept the exact receipt after checking verifier provenance and statement coverage")


def add_commands(commands, ui):
    search = commands.add_parser("focus", help="bounded local research context and evidence search")
    search.add_argument("topic")
    search.add_argument("--related", action="append", default=[])
    search.add_argument("--query", default="")
    search.add_argument("--kind", choices=("all", "attempt", "round", "claim", "note", "source"), default="all")
    search.add_argument("--limit", type=int, default=8)
    search.add_argument("--bytes", type=int, default=12000, dest="byte_budget")
    cache = commands.add_parser("source-cache", allow_abbrev=False, help="reuse versioned public arXiv PDFs locally")
    cache.add_argument("topic")
    cache.add_argument("--id", dest="source_id")
    cache.add_argument("--fetch", action="store_true", help="explicitly download missing supported papers")
    registry = commands.add_parser("registry", help=ui.text("registry_help"))
    registry.add_argument("claim", nargs="?")
    registry.add_argument("--json", action="store_true", help="emit a snapshot suitable for impact --baseline")
    impact = commands.add_parser("impact", help=ui.text("impact_help"))
    impact.add_argument("claim")
    impact.add_argument("--baseline", type=Path, help="earlier registry --json snapshot")
    impact.add_argument("--json", action="store_true")
    verify_cmd = commands.add_parser("verify", help=ui.text("verify_help"))
    verify_cmd.add_argument("claim")
    verify_cmd.add_argument("--run-reviewed", metavar="PLAN_SHA256")
    verify_cmd.add_argument("--by", help="identity of the independent reviewer or process")
    verify_cmd.add_argument("--provenance", help="how review was performed and kept independent")
    verify_cmd.add_argument("--out", type=Path, help="new receipt path, will not overwrite")
    verify_cmd.add_argument("--lean-bin", help="direct path to the already available pinned Lean binary")
    verify_cmd.add_argument("--trusted-host", action="store_true", help=ui.text("host_mode"))
    lean_cmd = commands.add_parser("lean-ci", help=ui.text("lean_ci_help"))
    lean_actions = lean_cmd.add_subparsers(dest="lean_action", required=True)
    lean_plan = lean_actions.add_parser("plan", help=ui.text("lean_ci_plan"))
    lean_plan.add_argument("--claim")
    lean_build = lean_actions.add_parser("run", help=ui.text("lean_ci_run"))
    lean_target = lean_build.add_mutually_exclusive_group(required=True)
    lean_target.add_argument("--toolchain")
    lean_target.add_argument("--claim")
    lean_build.add_argument("--lean-bin", required=True)
    lean_build.add_argument("--trusted-host", action="store_true")
    lean_build.add_argument("--run-reviewed", metavar="PLAN_SHA256")
    lean_build.add_argument("--out", type=Path, metavar="NEW_JSON")
    resume = commands.add_parser("resume", help=ui.text("resume_help"))
    resume.add_argument("claim")
    resume.add_argument("--dependency-lock", required=True, metavar="REPO_RELATIVE_JSON")
    checkpoint = resume.add_mutually_exclusive_group(required=True)
    checkpoint.add_argument("--record", type=Path, metavar="NEW_CHECKPOINT_JSON")
    checkpoint.add_argument("--checkpoint", type=Path, metavar="EXISTING_CHECKPOINT_JSON")
    resume.add_argument("--operation", type=Path, metavar="LOCAL_OPERATION_JSON")
    resume.add_argument("--original-receipt", type=Path, metavar="LOCAL_RECEIPT_JSON")
    approval_options(resume)
    round_parser = commands.add_parser("round", help=ui.text("round_help"))
    round_actions = round_parser.add_subparsers(dest="round_action", required=True)
    record_round = round_actions.add_parser("record", help=ui.text("round_record_help"))
    record_round.add_argument("--from", dest="source", type=Path, required=True, metavar="JSON")
    context_round = round_actions.add_parser("context", help=ui.text("round_context_help"))
    for action in (record_round, context_round):
        action.add_argument("--continuation", type=Path, metavar="LOCK", help=ui.text("continuation_help"))
    record_round.add_argument("--by", metavar="SENDER")
    record_round.add_argument("--untouched", action="append", default=[], metavar="BRANCH")
    record_round.add_argument("--operation", type=Path, metavar="LOCAL_OPERATION_JSON")
    record_round.add_argument("--stopped", action="store_true", help=ui.text("stopped_help"))
    context_round.add_argument("--pin", metavar="CLAIM", help=ui.text("pin_help"))
    context_round.add_argument("--budget-seconds", type=int)
    context_round.add_argument("--out", type=Path, metavar="NEW_LOCK")
    context_round.add_argument("--after", metavar="ROUND_ID")
    context_round.add_argument("--receiver")
    context_round.add_argument("--original-receipt", type=Path, metavar="LOCAL_RECEIPT_JSON")
    approval_options(context_round)
    assemble_round = round_actions.add_parser("assemble", help=ui.text("round_assemble_help"))
    assemble_round.add_argument("--output", type=Path, metavar="NEW_DIRECTORY")
    accept_round = round_actions.add_parser("accept", help=ui.text("round_accept_help"))
    accept_round.add_argument("--manuscript", type=Path, required=True)
    accept_round.add_argument("--review", type=Path, required=True)
    accept_round.add_argument("--accept-review", required=True, metavar="REVIEW_SHA256")
    for action in (record_round, context_round, assemble_round, accept_round):
        action.add_argument("topic")
        action.add_argument("--json", action="store_true")
    link = commands.add_parser("handoff", help=ui.text("handoff_help"))
    link.add_argument("bridge")
    link.add_argument("--json", action="store_true")
    approval_options(link)
    gate = commands.add_parser("gate", help=ui.text("gate_help"))
    gate.add_argument("claims", nargs="+")
    gate.add_argument("--json", action="store_true")
    gate.add_argument("--via", metavar="BRIDGE_CLAIM", help=ui.text("via_help"))
    approval_options(gate)
    draft = commands.add_parser("draft", help=ui.text("draft_help"))
    draft.add_argument("topic")
    draft.add_argument("--claim", action="append", default=[], help="select a claim in this topic")
    draft.add_argument("--kind", choices=("note", "paper"), required=True)
    draft.add_argument("--commit", help="full pinned Git commit, required for a paper")
    draft.add_argument("--output", type=Path, required=True, help="new output directory")
    draft.add_argument("--compiler", default="pdflatex", choices=("pdflatex", "xelatex", "lualatex"))
    draft.add_argument("--tex-only", action="store_true")
    draft.add_argument("--via", metavar="BRIDGE_CLAIM", help=ui.text("via_help"))
    draft.add_argument("--supplement-pdf", action="append", default=[], type=Path,
                       help="additional reviewed PDF tracked in the fixed paper commit")
    draft.add_argument("--paper-stage", choices=("outline", "candidate", "package"), help=ui.text("paper_stage"))
    draft.add_argument("--early-review", type=Path, metavar="REVIEW_JSON")
    draft.add_argument("--final-review", type=Path, metavar="REVIEW_JSON")
    draft.add_argument("--candidate-pdf", type=Path, metavar="REVIEWED_PDF")
    draft.add_argument("--abstract-file", type=Path, metavar="PLAIN_TEXT")
    approval_options(draft)
    doi_parser = commands.add_parser("doi", help=ui.text("doi_help"))
    actions = doi_parser.add_subparsers(dest="doi_action", required=True)
    manifest = actions.add_parser("manifest", help="hash every file in one local intended upload directory")
    manifest.add_argument("--kind", choices=doi.KINDS, required=True)
    manifest.add_argument("--files-dir", type=Path, required=True)
    compare = actions.add_parser("compare", help="dry-run a version change using complete manifests")
    compare.add_argument("--previous", type=Path, required=True, help="verified previous full manifest or version receipt")
    compare.add_argument("--intended", type=Path, required=True, help="intended manifest, compared to actual local bytes")
    compare.add_argument("--files-dir", type=Path, required=True)
    for action in ("check", "render", "record"):
        action_parser = actions.add_parser(action)
        action_parser.add_argument("--index", type=Path)
        action_parser.add_argument("--fixture", action="store_true", help="only accept sandbox records in a separate index")
        if action == "record":
            action_parser.add_argument("--evidence", type=Path, required=True)
            action_parser.add_argument("--files-dir", type=Path, required=True, help="directory of all downloaded published files")
            action_parser.add_argument("--confirm-published", action="store_true",
                                       help="affirm that you checked the live record, download, and versions")
            action_parser.add_argument("--markdown", type=Path, help="also update this index view")


def impact_data(registry, cid, baseline):
    direct, indirect = registry.affected(cid)
    result = {"claim": cid, "direct": direct, "transitive": indirect}
    if baseline:
        old = read_json(baseline)
        require(isinstance(old, dict) and old.get("schema_version") == 1 and isinstance(old.get("claims"), dict),
                "expected a version 1 registry --json snapshot")
        changes = {}
        for target in [cid, *direct, *indirect]:
            now = registry.lookup(target)
            before = old["claims"].get(target)
            if before is None:
                changes[target] = "new"
            elif isinstance(before, dict) and before.get("claim_sha256") != now["claim_sha256"]:
                changes[target] = "claim/evidence changed"
            elif isinstance(before, dict) and before.get("closure_sha256") != now["closure_sha256"]:
                changes[target] = "dependency changed"
            elif isinstance(before, dict):
                changes[target] = "unchanged"
            else:
                raise Invalid(f"invalid baseline claim record: {target}")
        result["changes"] = changes
    return result


def doi_dispatch(root, args, ui):
    if args.doi_action == "manifest":
        output_json({"kind": args.kind, "files": doi.files_on_disk(args.files_dir, args.kind)})
        return
    if args.doi_action == "compare":
        output_json(doi.compare(read_json(args.previous), read_json(args.intended), args.files_dir))
        return
    production = root / "docs" / "doi-index.json"
    index = args.index or production
    require(not args.fixture or index.resolve() != production.resolve(), "sandbox fixtures require a separate index")
    if args.doi_action == "record":
        require(args.confirm_published, "record only after verifying the live published record and its PDF")
        md = args.markdown or (production.with_suffix(".md") if index == production else None)
        inserted = doi.record(index, production, args.evidence, args.files_dir, args.fixture, md)
        print(ui.text("doi_added" if inserted else "doi_duplicate"))
    else:
        rows = doi.rows(index, args.fixture)
        print(doi.markdown(rows) if args.doi_action == "render" else ui.text("doi_pass", count=len(rows)))


def dispatch(root, args, ui):
    command = args.command
    if command == "doi":
        doi_dispatch(root, args, ui)
        return 0
    if command == "focus":
        import sys

        from . import focus

        result = focus.focus(root, args.topic, args.related, args.query, args.kind, args.limit, args.byte_budget)
        sys.stdout.buffer.write(focus.encode(result))
        return int(bool(result["read_errors"]))
    if command == "source-cache":
        from . import source_cache

        result = source_cache.cache(root, args.topic, args.source_id, args.fetch)
        output_json(result)
        stats = result["stats"]
        return int(bool(stats["errors"] or stats["invalid"] or stats["missing"] or stats["text_unavailable"]
                        or (args.source_id and stats["unsupported"])))
    r = Registry(root)
    if command == "lean-ci":
        if args.lean_action == "plan":
            output_json(lean_ci.plan(r, args.claim))
            return 0
        report = lean_ci.run(r, args.claim, args.toolchain, args.lean_bin, args.trusted_host,
                             args.run_reviewed, args.out)
        output_json(report)
        return int(report["status"] != "passed")
    if command == "round":
        if args.round_action == "record":
            require(args.continuation or not (args.by is not None or args.untouched or args.operation or args.stopped),
                    "checkpoint options require --continuation")
            result = rounds.record(r, args.topic, args.source, continuation=args if args.continuation else None)
            if args.json:
                output_json(result)
            else:
                print(ui.text("round_" + result["status"], **result))
        elif args.round_action == "context":
            report = rounds.context(r, args.topic)
            if (args.pin is not None or args.continuation or args.budget_seconds is not None or args.out
                    or args.after is not None or args.receiver is not None or args.original_receipt
                    or args.receipt or args.accept_review):
                from . import continuation

                output_json(continuation.context(r, report, args))
            elif args.json:
                output_json(report)
            else:
                round_context_summary(ui, report)
        else:
            from . import integration

            if args.round_action == "assemble":
                result = integration.assemble(r, args.topic, args.output)
            else:
                require(SHA256.fullmatch(args.accept_review), "accepted review must be a SHA-256")
                result = integration.accept(r, args.topic, args.manuscript, args.review, args.accept_review)
            if args.json:
                output_json(result)
            else:
                print(ui.text("round_" + result["status"], **result["subject"]))
        return 0
    if command == "registry":
        if args.claim:
            output_json(r.lookup(args.claim))
        elif args.json:
            output_json(r.snapshot())
        else:
            for cid in sorted(r.index):
                row = r.lookup(cid)
                print(f"{cid}  {row['kind']:14}  {row['scope']}")
        return 0
    if command == "impact":
        result = impact_data(r, args.claim, args.baseline)
        if args.json:
            output_json(result)
        else:
            print(f"{args.claim}: direct [{', '.join(result['direct'])}], transitive [{', '.join(result['transitive'])}]")
            for cid, change in result.get("changes", {}).items():
                print(f"{cid}: {change}")
        return 0
    if command == "verify":
        plan = verify.review_plan(r, args.claim)
        if args.run_reviewed is None:
            require(args.out is None and not args.trusted_host,
                    "--out and --trusted-host require explicit --run-reviewed plan approval")
            output_json({"status": "plan only", "review_sha256": plan.digest, "plan": plan.summary})
        else:
            require(args.out is not None and not args.out.exists(), "provide a new --out receipt path")
            require(not args.trusted_host or plan.spec["profile"] == "lean4",
                    "--trusted-host is not accepted for the built-in data verifiers")
            receipt = verify.write_receipt(r, args.claim, plan, args.out, args.run_reviewed,
                                           args.by, args.provenance, args.lean_bin, trusted_host=args.trusted_host)
            output_json({"receipt": str(args.out), "receipt_sha256": digest(receipt), "result": receipt["result"]})
        return 0
    require(all(SHA256.fullmatch(s) for s in args.accept_review), "accepted review must be a SHA-256")
    if command == "resume":
        from . import resume

        require(not args.original_receipt or args.operation, "--original-receipt requires --operation")
        effect = resume.effect(args.operation, args.original_receipt, args.accept_review) if args.operation else None
        reader = resume.record if args.record else resume.inspect
        result = reader(r, args.claim, args.dependency_lock, args.receipt, args.accept_review,
                        args.record or args.checkpoint)
        output_json({**result, **({"external": effect} if effect is not None else {})})
        return int(result["state"] == "needs-replay")
    if command == "handoff":
        report, result = handoff.inspect(r, args.bridge, args.receipt, args.accept_review)
        if args.json:
            output_json({**result, "checks": report})
        else:
            print(handoff_summary(ui, result))
        return 0
    if command == "gate":
        report, result = readiness(r, args.claims, args)
        ready = all(row["status"] == "ready" for row in report) and (result is None or result["supports_target"])
        if args.json:
            output_json({"ready": ready, "checks": report, **({"handoff": result} if result else {})})
        else:
            for row in report:
                print(f"{row['claim']} {ui.text(row['status'])}: {row.get('reason', row.get('coverage', ''))}")
            if result:
                print(handoff_summary(ui, result))
            print(ui.text("gate_ready" if ready else "gate_blocked"))
        return 0 if ready else 1
    require(args.topic in r.topics, "unknown topic")
    claims = args.claim or sorted(r.topics[args.topic].claims)
    require(claims or args.kind == "note", "paper needs at least one scoped claim")
    require(len(set(claims)) == len(claims) and all(cid in r.topics[args.topic].claims for cid in claims),
            "draft requires distinct claim IDs belonging to the selected topic")
    report, result = readiness(r, claims, args)
    if args.kind == "paper" and result is not None:
        require(result["supports_target"], f"paper gate blocked: handoff has no verified support ({result['status']})")
    output, pdf, limitation = release.draft(r, args.topic, claims, report, args, handoff=result)
    print(ui.text("draft_" + args.kind, output=output))
    if pdf:
        print(f"PDF: {pdf}")
        if args.paper_stage == "package":
            print(ui.text("draft_package"))
    else:
        print(ui.text("draft_no_package", detail=limitation))
    if args.kind == "paper" and (output / "review-request.json").is_file():
        print(ui.text("draft_review_request", file=output / "review-request.json"))
    return int(args.kind == "paper" and not pdf and limitation != "TeX only requested")
