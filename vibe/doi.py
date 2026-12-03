"""Offline deposit manifests, version comparison, and published DOI index."""

from datetime import date
import hashlib
import os
from pathlib import Path
import re
import tempfile

from research import nonblank, require, shape, slug_ok
from .registry import json_text, read_json


DOI = re.compile(r"10\.5281/zenodo\.([0-9]+)")
KINDS = ("paper", "software", "dataset")
FILENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,126}")
FIELDS = ("topic kind version version_doi concept_doi commit files title record_url "
          "record_state verified_on verified_by")


def file_list(kind, files, *, intended=False):
    require(kind in KINDS, "deposit kind must be paper, software, or dataset")
    require(isinstance(files, list) and files, "manifest must list at least one upload file")
    seen = set()
    for row in files:
        shape(row, "filename sha256", "manifest file")
        name, value = row["filename"], row["sha256"]
        require(isinstance(name, str) and FILENAME.fullmatch(name), "manifest filenames must be flat safe names")
        lower = name.casefold()
        require(lower not in seen, f"duplicate manifest filename: {name}")
        seen.add(lower)
        require(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value), f"invalid SHA-256 for {name}")
        if intended and kind == "paper":
            require(lower.endswith(".pdf"), f"paper upload must contain only PDFs: {name}")
        if intended and kind == "software":
            require(lower.endswith(".zip"), f"stage software ZIPs separately: {name}")
    return sorted(files, key=lambda r: r["filename"])


def files_on_disk(directory, kind, *, intended=True):
    require(directory.is_dir() and not directory.is_symlink(), "upload directory must be a real directory")
    files = []
    for path in sorted(directory.iterdir()):
        require(path.is_file() and not path.is_symlink() and FILENAME.fullmatch(path.name),
                f"upload directory contains a non-regular or invalid file: {path.name}")
        checksum = hashlib.sha256()
        with path.open("rb") as inp:
            if kind == "paper" and path.suffix.casefold() == ".pdf":
                require(inp.read(5) == b"%PDF-", f"not a PDF header: {path.name}")
                inp.seek(0)
            for block in iter(lambda: inp.read(1024 * 1024), b""):
                checksum.update(block)
        files.append({"filename": path.name, "sha256": checksum.hexdigest()})
    return file_list(kind, files, intended=intended)


def compare(previous, intended, directory):
    for row in (previous, intended):
        require(isinstance(row, dict) and {"kind", "files"} <= set(row), "expected a kind and complete file manifest")
    # The historical version may contain non-PDF files; the new paper plan may not.
    old_files = file_list(previous["kind"], previous["files"])
    new_files = file_list(intended["kind"], intended["files"], intended=True)
    require(new_files == files_on_disk(directory, intended["kind"]), "intended filenames and hashes do not match the full upload directory")
    old = {item["filename"]: item["sha256"] for item in old_files}
    new = {item["filename"]: item["sha256"] for item in new_files}
    common = set(old) & set(new)
    same_family = previous["kind"] == intended["kind"] and (
        not previous.get("topic") or not intended.get("topic") or previous["topic"] == intended["topic"]
    )
    decision = ("separate-record" if not same_family else
                ("reuse-existing-version" if old == new else "new-version-in-same-family"))
    return {"status": "local-dry-run-only", "decision": decision,
            "added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "modified": sorted(name for name in common if old[name] != new[name]),
            "unchanged": sorted(name for name in common if old[name] == new[name])}


def validated(row, *, fixture=False):
    shape(row, FIELDS, "published version receipt")
    for key in set(FIELDS.split()) - {"concept_doi", "files"}:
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
    require(date.fromisoformat(row["verified_on"]).isoformat() == row["verified_on"], "verified_on must be YYYY-MM-DD")
    return {**row, "files": file_list(row["kind"], row["files"])}


def rows(path, fixture=False):
    doc = shape(read_json(path), "schema_version records", "DOI index")
    require(type(doc["schema_version"]) is int and doc["schema_version"] == 2 and isinstance(doc["records"], list),
            "invalid DOI index format")
    checked = []
    for row in doc["records"]:
        row = validated(row, fixture=fixture)
        require(add(checked, row), "duplicate entry in DOI index")
        checked.append(row)
    return checked


def add(old, new):
    for row in old:
        if row == new:
            return False
        require(row["version_doi"] != new["version_doi"], "version DOI already recorded with different metadata")
        if (row["topic"], row["kind"]) != (new["topic"], new["kind"]):
            require(not (row["concept_doi"] and row["concept_doi"] == new["concept_doi"]),
                    "different resources must use separate record families")
            continue
        require(row["version"] != new["version"], "this resource version already has a record")
        require(row["files"] != new["files"], "identical filename and checksum manifest already recorded")
        require(not (row["concept_doi"] and new["concept_doi"] and row["concept_doi"] != new["concept_doi"]),
                "known concept DOI differs; check the existing record/version family before registering")
    return True


def markdown(records):
    header = "# Published resource versions\n\nOnly operator-verified published versions belong here.\n\n"
    if not records:
        return header + "No published versions have been recorded.\n"
    lines = ["| Topic, kind and version | Version DOI | Concept DOI | Fixed commit | Files and SHA-256 |",
             "| --- | --- | --- | --- | --- |"]
    for row in sorted(records, key=lambda r: (r["topic"], r["kind"], r["version"])):
        doi = row["version_doi"]
        files = "<br>".join(f"`{f['filename']}` `{f['sha256']}`" for f in row["files"])
        lines.append(f"| {row['topic']} {row['kind']} {row['version']} | [{doi}]({row['record_url']}) | "
                     f"{row['concept_doi'] or 'not known'} | `{row['commit']}` | {files} |")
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


def record(index, production_index, evidence, directory, fixture, output_md):
    require(not fixture or (index.resolve() != production_index.resolve() and
                            (output_md is None or output_md.resolve() != production_index.with_suffix(".md").resolve())),
            "sandbox fixtures cannot update the production index")
    existing = rows(index, fixture)
    new = validated(read_json(evidence), fixture=fixture)
    require(files_on_disk(directory, new["kind"], intended=False) == new["files"],
            "downloaded files do not match the complete published manifest")
    inserted = add(existing, new)
    if inserted:
        existing.append(new)
        write_atomic(index, json_text({"schema_version": 2, "records": existing}))
    if output_md:
        write_atomic(output_md, markdown(existing))
    return inserted
