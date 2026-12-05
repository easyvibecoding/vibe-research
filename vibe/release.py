"""Create local, evidence-pinned notes and PDF-only deposit candidates."""

import os
from pathlib import Path
import re
import shutil
import subprocess

from research import Invalid, nonblank, require
from . import doi
from .registry import digest, json_text


REPO_URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)" r"(?:\.git)?/?")


def git(root, *args):
    try:
        p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False, timeout=10)
    except subprocess.TimeoutExpired as exc:
        raise Invalid("Git read-back timed out") from exc
    require(p.returncode == 0, f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


def pin(root, sha_arg, release_inputs):
    require(isinstance(sha_arg, str) and re.fullmatch(r"[0-9a-f]{40}", sha_arg),
            "paper draft or pinned note requires --commit with the full source commit SHA")
    require(git(root, "rev-parse", "HEAD") == sha_arg, "pinned draft must run in a checkout at --commit")
    require(not git(root, "status", "--porcelain", "--untracked-files=all"),
            "pinned draft requires a clean checkout; keep generated output outside it")
    for path in release_inputs:
        try:
            relative = path.resolve().relative_to(root.resolve())
        except ValueError as exc:
            raise Invalid("paper receipts and supplemental PDFs must be tracked inside the pinned checkout") from exc
        git(root, "ls-files", "--error-unmatch", "--", relative.as_posix())
    origin = git(root, "remote", "get-url", "origin")
    match = REPO_URL.fullmatch(origin)
    require(match, "pinned draft needs an HTTPS GitHub origin to label the fixed source and evidence")
    return f"https://github.com/{match[1]}/{match[2]}/tree/{sha_arg}", git(root, "show", "-s", "--format=%ct", sha_arg)


TEX = {c: v for c, v in zip(
    "\\{}#$%&_^~",
    (r"\textbackslash{}", r"\{", r"\}", r"\#", r"\$", r"\%", r"\&", r"\_", r"\textasciicircum{}", r"\textasciitilde{}"),
)}
TEX.update({
    "<": r"\textless{}", ">": r"\textgreater{}",
    "∀": r"\ensuremath{\forall}", "∃": r"\ensuremath{\exists}",
    "≤": r"\ensuremath{\leq}", "≥": r"\ensuremath{\geq}", "≠": r"\ensuremath{\neq}",
    "→": r"\ensuremath{\to}", "∧": r"\ensuremath{\land}", "∨": r"\ensuremath{\lor}",
    "∈": r"\ensuremath{\in}", "ℕ": r"\ensuremath{\mathbb{N}}",
})


def tex(value):
    return "".join(TEX.get(c, c) for c in " ".join(str(value).split()))


def results_text(result):
    coverage = result["coverage"]
    if coverage == "exact-witness":
        return (f"Premises: {result['premises']}. Medians are {result['median_of_group_medians']} "
                f"and {result['pooled_median']}. Refuted equality: {result['violated']}.")
    if coverage == "pinned-seeded-fixture":
        return (f"Seeds {result['seeds']}. Baseline {result['baseline']} and candidate {result['candidate']} "
                f"character comparisons. {result['limits']} Environment: {result['environment'].rstrip('.')}.")
    if coverage == "pinned-fixture-budget-only":
        return (f"Comparison budget {result['maximum_comparisons']}. Candidate {result['candidate']}, "
                f"baseline {result['baseline']}. Applies only to the upstream pinned fixture.")
    if coverage == "finite-paging-enumeration":
        rows = "; ".join(
            f"k={row['capacity']}: no win in range" if row["length"] is None
            else f"k={row['capacity']}: length {row['length']}, {row['count']} relabeling classes"
            for row in result["shortest"]
        )
        return (f"Independent bounded search over {result['canonical_traces']} canonical traces, with "
                f"k at most {result['max_capacity']} and length at most {result['max_length']}. {rows}. "
                "This is a finite result, not the general proof.")
    return (f"Lean {result['toolchain']}, declaration {result['declaration']}. Checked type: "
            f"{result['checked_type']}. Axioms used: {', '.join(result['axioms']) or 'none'}. "
            f"Coverage: {coverage}.")


def source_tex(registry, slug, claims, report, format_name, source, handoff=None, *, abstract=None):
    question = registry.topics[slug].manifest["question"]
    status = "LOCAL PAPER DRAFT / NOT PUBLISHED" if format_name == "paper" else "SHORT RESEARCH NOTE / NOT A PAPER"
    if format_name == "paper" and abstract is None:
        status = "EARLY MANUSCRIPT REVIEW / ABSTRACT NOT SET"
    report_by_id = {item["claim"]: item for item in report}
    content = [
        r"\documentclass[11pt]{article}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage{lmodern}",
        r"\usepackage{amssymb}",
        r"\usepackage[margin=0.82in]{geometry}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\ifdefined\pdfgentounicode\input{glyphtounicode}\pdfgentounicode=1\fi",
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{0.55em}",
        r"\begin{document}",
        r"\begin{center}{\LARGE\textbf{" + tex(question) + r"}}\par\medskip"
        r"\small\textbf{" + tex(status) + r"}\end{center}",
    ]
    if abstract is not None:
        content.extend([r"\begin{abstract}", tex(abstract), r"\end{abstract}"])
    content.append(r"\section*{Result and applicability}")
    if not claims:
        content.append("No scoped claim has been recorded yet. The question is open and no evidence is asserted.")
    for cid in claims:
        claim = registry.lookup(cid)
        row = report_by_id[cid]
        content.extend([
            r"\textbf{" + tex(cid + " / " + claim["kind"]) + r"} " + tex(claim["statement"]),
            r"\par\textit{Scope.} " + tex(claim["scope"]),
            r"\par\textit{Verification.} " + tex(results_text(row["result"]) if row["status"] == "ready"
                                                  else f"Not paper-ready: {row['reason']}"),
        ])
    content.append(r"\section*{Evidence and replay}")
    for cid in claims:
        claim = registry.lookup(cid)
        for key, item in claim["evidence"].items():
            detail = item["path"] if item["type"] == "artifact" else f"{item['url']} ({item['version']}, {item['locator']})"
            content.append(r"\textbf{" + tex(key) + r".} " + tex(detail))
        content.append(r"\par Replay guide: " + tex(claim["replay"]["guide"]))
    content.append(r"\par Fixed source and evidence: " + (
        r"\href{" + source + r"}{Git commit} \texttt{" + tex(source.rsplit("/", 1)[1]) + "}"
        if source else "not pinned in this note."
    ))
    if handoff:
        content.append(r"\section*{Relationship to adjacent work}")
        content.append(tex(f"{handoff['source']} -> {handoff['target']} via {handoff['bridge']}. "
                           f"Relationship: {handoff['relation']}. Decision: {handoff['status']}."))
        if handoff["argument"]:
            content.append(tex("Transfer argument: " + handoff["argument"]["path"] + "."))
        content.append("This mapping applies only to the named target. Checking a bridge does not prove "
                       "its premise, establish other claims, or replace a claim's own review.")
    if any(item["claim"] not in claims for item in report):
        content.append(r"\section*{Supporting claims}")
        for item in report:
            if item["claim"] not in claims:
                text = results_text(item["result"]) if item["status"] == "ready" else item["reason"]
                content.append(r"\textbf{" + tex(item["claim"]) + r".} " + tex(text))
    content.extend([
        r"\section*{Disclosures and limits}",
        "This text was assembled by a research workflow from the scoped claim and evidence records. "
        "Confirm human authorship, contributions, any AI assistance, rights and deposit metadata before sharing. "
        "Independent checks cover only the reported evidence and stated scope.",
    ])
    for item in report:
        if item["status"] == "ready":
            reviewer = item["reviewer"]
            ref = item["receipt_sha256"][:12]
            content.append(tex(f"Review of {item['claim']} by {reviewer['id']}. "
                               f"Receipt {ref} records the method and provenance."))
    return "\n\n".join([*content, r"\end{document}", ""])


def compile_pdf(output, filename, compiler, epoch):
    binary = shutil.which(compiler)
    if binary is None:
        return None, f"{compiler} not available; only TeX was produced"
    env = {"PATH": str(Path(binary).parent) + os.pathsep + os.defpath, "HOME": str(output.absolute()),
           "LANG": "C", "openout_any": "p", "openin_any": "p"}
    if epoch:
        env["SOURCE_DATE_EPOCH"] = epoch
        env["FORCE_SOURCE_DATE"] = "1"
    try:
        p = subprocess.run([binary, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", filename],
                           cwd=output, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=45, check=False)
    except subprocess.TimeoutExpired:
        return None, f"{compiler} timed out; only TeX was verified"
    pdf = output / Path(filename).with_suffix(".pdf")
    if p.returncode or not pdf.is_file() or not pdf.read_bytes().startswith(b"%PDF-"):
        (output / "compile.txt").write_bytes(p.stdout + p.stderr)
        return None, f"{compiler} did not produce a valid PDF; see {output / 'compile.txt'}"
    for suffix in (".aux", ".log", ".out"):
        output.joinpath(Path(filename).with_suffix(suffix)).unlink(missing_ok=True)
    return pdf, None


def write_draft(args, text, source, report, handoff, stages=None):
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    filename = f"{args.kind}.tex"
    (output / filename).write_text(text, encoding="utf-8")
    (output / "readiness.json").write_text(json_text({"kind": args.kind, "source_commit": args.commit,
                                                     "source": source, "checks": report,
                                                     **({"handoff": handoff} if handoff else {}),
                                                     **({"paper_review": stages} if stages else {})}), encoding="utf-8")
    return output, filename


def compile_draft(args, output, filename, epoch):
    return (None, "TeX only requested") if args.tex_only else compile_pdf(output, filename, args.compiler, epoch)


def write_packet(registry, slug, claims, output, commit, source, pdfs):
    deposit = output / "zenodo"
    files = deposit / "files"
    files.mkdir(parents=True)
    for name, data in pdfs.items():
        (files / name).write_bytes(data)
    upload = doi.files_on_disk(files, "paper")
    (deposit / "manifest.json").write_text(json_text({"kind": "paper", "topic": slug, "files": upload}),
                                          encoding="utf-8")
    meta = {
        "state": "local-draft-not-published",
        "resource_type": "publication-preprint",
        "title": registry.topics[slug].manifest["question"],
        "description": "\n\n".join(registry.lookup(cid)["statement"] + " Scope: " + registry.lookup(cid)["scope"]
                                   for cid in claims),
        "creators": [],
        "human_review_required": ["Verify creators, contributions and AI disclosure",
                                  "Confirm rights and access choice", "Check for an existing record or version",
                                  "Ensure the fixed source link has the intended reader access"],
        "fixed_source": {"commit": commit, "url": source},
        "upload_files": upload,
    }
    (deposit / "metadata.json").write_text(json_text(meta), encoding="utf-8")


def paper_draft(registry, slug, claims, report, args, handoff):
    from . import paper_review, verify

    stage = args.paper_stage or "outline"
    blocked = [f"{row['claim']}: {row['reason']}" for row in report if row["status"] != "ready"]
    require(not blocked, "paper gate blocked: " + " | ".join(blocked))
    source, epoch = pin(registry.root, args.commit, [*args.receipt, *args.supplement_pdf])
    extra = paper_review.supplements(args.supplement_pdf)
    outline = source_tex(registry, slug, claims, report, "paper", source, handoff)
    subject = paper_review.outline_subject(registry, slug, claims, args.commit, outline)
    stages = {"stage": stage}
    early = final = None
    text = outline
    if stage == "outline":
        require(not args.early_review and not args.abstract_file, "outline is reviewed before setting the abstract")
    else:
        authors = {verify.verification_file(registry, row["claim"])[0] for row in report}
        early = paper_review.early_review(args.early_review, subject, authors, args.accept_review)
        stages["early_review_sha256"] = digest(early)
        abstract = (args.abstract_file.read_text(encoding="utf-8").strip() if args.abstract_file else
                    " ".join(registry.lookup(cid)["statement"] + " " + registry.lookup(cid)["scope"] for cid in claims))
        nonblank(abstract, "abstract")
        text = source_tex(registry, slug, claims, report, "paper", source, handoff, abstract=abstract)
    if stage == "package":
        require(args.candidate_pdf and not args.tex_only, "package requires the exact --candidate-pdf and not --tex-only")
        pdfs = {paper_review.MAIN_PDF: paper_review.pdf_bytes(args.candidate_pdf), **extra}
        expected = paper_review.final_subject(subject, early, text, pdfs)
        final = paper_review.final_review(args.final_review, expected, claims[0], authors, args.accept_review)
        stages["final_review_sha256"] = digest(final)
    else:
        require(not args.final_review and not args.candidate_pdf, "final review and --candidate-pdf apply only to package")
    output, filename = write_draft(args, text, source, report, handoff, stages)
    if early:
        (output / "early-review.json").write_text(json_text(early), encoding="utf-8")
    if final:
        (output / "final-review.json").write_text(json_text(final), encoding="utf-8")
        pdf = output / paper_review.MAIN_PDF
        pdf.write_bytes(pdfs[paper_review.MAIN_PDF])
        write_packet(registry, slug, claims, output, args.commit, source, pdfs)
        return output, pdf, None
    pdf, limitation = compile_draft(args, output, filename, epoch)
    if stage == "outline":
        request = paper_review.template("outline", subject)
    elif pdf:
        pdfs = {paper_review.MAIN_PDF: paper_review.pdf_bytes(pdf), **extra}
        request = paper_review.template("final", paper_review.final_subject(subject, early, text, pdfs))
        for name, data in extra.items():
            (output / name).write_bytes(data)
    else:
        request = None
    if request:
        (output / "review-request.json").write_text(json_text(request), encoding="utf-8")
    return output, pdf, limitation


def draft(registry, slug, claims, report, args, *, handoff=None):
    if args.kind == "paper":
        return paper_draft(registry, slug, claims, report, args, handoff)
    require(not any((args.paper_stage, args.supplement_pdf, args.early_review, args.final_review,
                     args.candidate_pdf, args.abstract_file)), "manuscript review options apply only to papers")
    source, epoch = pin(registry.root, args.commit, args.receipt) if args.commit else (None, None)
    text = source_tex(registry, slug, claims, report, "note", source, handoff)
    output, filename = write_draft(args, text, source, report, handoff)
    pdf, limitation = compile_draft(args, output, filename, epoch)
    return output, pdf, limitation
