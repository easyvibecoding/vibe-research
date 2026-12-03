"""Offline registration of already-published, operator-verified Zenodo versions."""

from datetime import date
import os
from pathlib import Path
import re
import tempfile

from research import nonblank, require, shape, sha, slug_ok
from .registry import json_text, read_json


DOI = re.compile(r"10\.5281/zenodo\.([0-9]+)")
FIELDS = ("topic version version_doi concept_doi commit pdf_sha256 title record_url "
          "record_state verified_on verified_by")


def validated(row, *, fixture=False):
    shape(row, FIELDS, "published version receipt")
    for key in set(FIELDS.split()) - {"concept_doi"}:
        nonblank(row[key], key)
    require(slug_ok(row["topic"]), "invalid DOI topic slug")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", row["version"]), "invalid version label")
    match = DOI.fullmatch(row["version_doi"])
    require(match, "use the specific Zenodo version DOI")
    concept = row["concept_doi"]
    require(concept is None or (isinstance(concept, str) and DOI.fullmatch(concept) and concept != row["version_doi"]),
            "concept DOI must be null or a different Zenodo DOI")
    require(row["record_state"] == "published", "an unpublished or reserved DOI cannot enter the published index")
    host = "sandbox.zenodo.org" if fixture else "zenodo.org"
    require(row["record_url"] == f"https://{host}/records/{match[1]}", "verified version DOI and record URL disagree")
    require(re.fullmatch(r"[0-9a-f]{40}", row["commit"]), "use a full Git source commit hash")
    require(re.fullmatch(r"[0-9a-f]{64}", row["pdf_sha256"]), "use the published PDF SHA-256")
    require(date.fromisoformat(row["verified_on"]).isoformat() == row["verified_on"], "verified_on must be YYYY-MM-DD")
    return row


def rows(path, fixture=False):
    doc = shape(read_json(path), "schema_version records", "DOI index")
    require(type(doc["schema_version"]) is int and doc["schema_version"] == 1 and isinstance(doc["records"], list),
            "invalid DOI index format")
    checked = []
    for row in doc["records"]:
        require(add(checked, validated(row, fixture=fixture)), "duplicate entry in DOI index")
        checked.append(row)
    return checked


def add(old, new):
    for row in old:
        if row == new:
            return False
        require(row["version_doi"] != new["version_doi"], "version DOI already recorded with different metadata")
        if row["topic"] != new["topic"]:
            continue
        require(row["version"] != new["version"], "this topic version already has a record")
        require(row["pdf_sha256"] != new["pdf_sha256"], "identical PDF already recorded for this topic")
        require(not (row["concept_doi"] and new["concept_doi"] and row["concept_doi"] != new["concept_doi"]),
                "known concept DOI differs; check the existing record/version family before registering")
    return True


def markdown(records):
    def cell(s):
        return " ".join(s.replace("|", r"\|").split())
    header = "# Published paper versions\n\nOnly operator-verified published versions belong here.\n\n"
    if not records:
        return header + "No published versions have been recorded.\n"
    lines = ["| Topic and version | Version DOI | Concept DOI | Fixed commit | PDF SHA-256 |",
             "| --- | --- | --- | --- | --- |"]
    for row in sorted(records, key=lambda r: (r["topic"], r["version"])):
        doi = row["version_doi"]
        lines.append(f"| {row['topic']} {cell(row['version'])} | [{doi}]({row['record_url']}) | "
                     f"{row['concept_doi'] or 'not known'} | `{row['commit']}` | `{row['pdf_sha256']}` |")
    return header + "\n".join(lines) + "\n"


def write_atomic(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            temp.write(text)
            temp.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def record(index, production_index, evidence, pdf, fixture, output_md):
    require(not fixture or (index.resolve() != production_index.resolve() and
                            (output_md is None or output_md.resolve() != production_index.with_suffix(".md").resolve())),
            "sandbox fixtures cannot update the production index")
    existing = rows(index, fixture)
    new = validated(read_json(evidence), fixture=fixture)
    payload = pdf.read_bytes()
    require(payload.startswith(b"%PDF-") and sha(payload) == new["pdf_sha256"],
            "downloaded published PDF does not match the recorded SHA-256")
    inserted = add(existing, new)
    if inserted:
        existing.append(new)
        write_atomic(index, json_text({"schema_version": 1, "records": existing}))
    if output_md:
        write_atomic(output_md, markdown(existing))
    return inserted
