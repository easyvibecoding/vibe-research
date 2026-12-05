"""Manuscript review records for a scoped outline and exact candidate PDF bytes."""

from research import nonblank, refs, require, sha, shape
from . import doi, verify
from .registry import digest, read_json


MAIN_PDF = "paper.pdf"
MAIN_AREAS = ("abstract", "main-result", "evidence", "scope")


def pdf_bytes(path):
    require(path.is_file() and not path.is_symlink(), f"expected a regular PDF: {path.name}")
    data = path.read_bytes()
    require(data.startswith(b"%PDF-"), f"not a PDF: {path.name}")
    return data


def supplements(paths):
    files = {}
    used = {MAIN_PDF}
    for path in paths:
        name = path.name
        require(doi.FILENAME.fullmatch(name) and name.lower().endswith(".pdf") and name.casefold() not in used,
                "supplements need distinct PDF filenames")
        files[name] = pdf_bytes(path)
        used.add(name.casefold())
    return files


def outline_subject(registry, topic, claims, commit, text):
    row = registry.lookup(claims[0])
    return {"topic": topic, "source_commit": commit,
            "claims": {cid: registry.lookup(cid)["closure_sha256"] for cid in claims},
            "main_claim": {key: row[key] for key in ("id", "statement", "scope")},
            "outline_tex_sha256": sha(text.encode("utf-8"))}


def final_subject(outline, early, text, pdfs):
    return {"outline_sha256": digest(outline), "early_review_sha256": digest(early),
            "candidate_tex_sha256": sha(text.encode("utf-8")), "claims": list(outline["claims"]),
            "pdfs": {name: {"sha256": sha(data), "bytes": len(data)} for name, data in sorted(pdfs.items())}}


def template(stage, subject):
    if stage == "outline":
        body = {"main_result": "", "fragile_step": "", "boundary_case": ""}
    else:
        body = {name: [{"area": area, "pages": [], "claims": [], "decision": "pending", "note": ""}
                       for area in (MAIN_AREAS if name == MAIN_PDF else ("supplement",))]
                for name in subject["pdfs"]}
    return {"schema_version": 1, "stage": stage, "subject": subject, "reviewer": {"id": "", "provenance": ""},
            "verdict": "pending", "review": body}


def _receipt(path, stage, subject, authors, accepted):
    require(path is not None, f"{stage} manuscript review is required")
    doc = shape(read_json(path), "schema_version stage subject reviewer verdict review", f"{stage} review")
    require(type(doc["schema_version"]) is int and doc["schema_version"] == 1 and doc["stage"] == stage,
            f"expected a version 1 {stage} review")
    require(doc["subject"] == subject, f"stale {stage} review: exact manuscript inputs changed")
    by = shape(doc["reviewer"], "id provenance", "manuscript reviewer")
    for author in authors:
        verify.reviewer_valid(author, by["id"], by["provenance"])
    require(doc["verdict"] in ("pass", "block"), f"{stage} review needs a pass or block verdict")
    token = digest(doc)
    require(token in accepted, f"{stage} review not explicitly accepted. After checking provenance use --accept-review {token}")
    return doc


def early_review(path, subject, authors, accepted):
    doc = _receipt(path, "outline", subject, authors, accepted)
    checks = shape(doc["review"], "main_result fragile_step boundary_case", "early manuscript review")
    for key, note in checks.items():
        nonblank(note, f"early manuscript review {key}")
    require(doc["verdict"] == "pass", "outline review blocked: revise the body and obtain a new early review")
    return doc


def final_review(path, subject, main_claim, authors, accepted):
    doc = _receipt(path, "final", subject, authors, accepted)
    listed = doc["review"]
    require(isinstance(listed, dict) and set(listed) == set(subject["pdfs"]),
            "final review must cover the main PDF and every formal supplement")
    all_claims = set(subject["claims"])
    blocked = []
    for name, rows in listed.items():
        areas = MAIN_AREAS if name == MAIN_PDF else ("supplement",)
        require(isinstance(rows, list) and len(rows) == len(areas), f"final review lacks required areas for {name}")
        seen = set()
        for row in rows:
            shape(row, "area pages claims decision note", f"final review of {name}")
            area, pages = row["area"], row["pages"]
            require(isinstance(area, str) and area in areas and area not in seen, f"invalid or duplicate area in {name}")
            seen.add(area)
            require(isinstance(pages, list) and pages and all(type(page) is int and page > 0 for page in pages)
                    and pages == sorted(set(pages)), f"{name} {area} needs explicit 1-based page numbers")
            refs(row["claims"], f"{name} {area} claim coverage")
            scope = set(row["claims"])
            needed = {main_claim} if area == "abstract" else all_claims if name == MAIN_PDF else set()
            require(scope and needed <= scope <= all_claims, f"incomplete or unknown claim coverage in {name} {area}")
            nonblank(row["note"], f"{name} {area} coverage note")
            require(row["decision"] in ("pass", "block"), f"{name} {area} needs a pass or block decision")
            if row["decision"] == "block":
                blocked.append(f"{name} {area} pp. {', '.join(map(str, pages))}: {row['note']}")
    require(doc["verdict"] == "pass" and not blocked,
            "final PDF review blocked" + (": " + " | ".join(blocked) if blocked else " by the reviewer"))
    return doc
