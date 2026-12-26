"""Private cache of public, versioned arXiv sources. No network by default."""

import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from research import SHA256, bytes_at, folder, nonblank, require, slug_ok, unique_object

ARXIV = re.compile(
    r"https://arxiv\.org/(?:pdf|abs)/([0-9]{4}\.[0-9]{4,5}v[1-9][0-9]*)(?:\.pdf)?(?:[?#][^\s]*)?"
)


def _sha(p):
    digest = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _dir(p):
    p.mkdir(mode=0o700, exist_ok=True)
    return folder(p)


@contextmanager
def _lock(p):
    require(not p.is_symlink(), "symlink in cache lock")
    with p.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _load(idx):
    require(not idx.is_symlink(), "symlink in cache index")
    if not idx.exists():
        return {"papers": {}, "other_sources": []}
    index = json.loads(idx.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    require(
        isinstance(index, dict) and isinstance(index.get("papers"), dict),
        "invalid cache index",
    )
    return index


def _atomic(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".index-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _download(url, target):
    subprocess.run(
        [
            "curl",
            "-q",
            "--fail",
            "--silent",
            "--show-error",
            "--proto",
            "=https",
            "--max-time",
            "45",
            "--max-filesize",
            "30000000",
            "--output",
            str(target),
            url,
        ],
        check=True,
        timeout=60,
    )
    with target.open("rb") as f:
        require(f.read(5) == b"%PDF-" and target.stat().st_size <= 30000000, "invalid PDF")
    if shutil.which("pdfinfo"):
        subprocess.run(
            ["pdfinfo", str(target)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=30,
        )


def _extract(pdf, target):
    if not shutil.which("pdftotext"):
        return False
    subprocess.run(["pdftotext", "-layout", str(pdf), str(target)], check=True, timeout=60)
    return bool(target.read_bytes().strip())


def _ensure(row, pdf, txt, fetch, stats):
    require(
        all(not p.is_symlink() and (not p.exists() or p.is_file()) for p in (pdf, txt)),
        "invalid cache path",
    )
    for key in ("sha256", "text_sha256"):
        if key in row:
            require(
                isinstance(row[key], str) and SHA256.fullmatch(row[key]),
                "invalid cache digest",
            )
    for path, key, status in (
        (pdf, "sha256", "hash_mismatch"),
        (txt, "text_sha256", "text_hash_mismatch"),
    ):
        if path.exists() and (key not in row or row[key] != _sha(path)):
            return status
    if not pdf.exists():
        if not fetch:
            return "missing"
        with tempfile.TemporaryDirectory(dir=pdf.parent) as tmp:
            stage = Path(tmp) / "paper.pdf"
            _download(row["url"], stage)
            stats["downloads"] += 1
            digest = _sha(stage)
            if row.get("sha256", digest) != digest:
                return "hash_mismatch"
            os.replace(stage, pdf)
            row.update(
                sha256=digest,
                retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            )
    else:
        stats["hits"] += 1
    row["bytes"] = pdf.stat().st_size
    if not txt.exists():
        with tempfile.TemporaryDirectory(dir=txt.parent) as tmp:
            stage = Path(tmp) / "paper.txt"
            if not _extract(pdf, stage):
                return "text_unavailable"
            digest = _sha(stage)
            if row.get("text_sha256", digest) != digest:
                return "text_hash_mismatch"
            os.replace(stage, txt)
            row["text_sha256"] = digest
    return "cached"


def _paper(root, cache_dir, aid, refs, fetch, stats):
    sub = _dir(_dir(cache_dir / "arxiv") / aid)
    pdf = sub / "paper.pdf"
    txt = sub / "paper.txt"
    idx = cache_dir / "index.json"
    # Serialize this version, including a possible miss. Other versions can proceed.
    with _lock(sub / ".lock"):
        old = _load(idx)["papers"].get(aid, {})
        require(
            isinstance(old, dict) and isinstance(old.get("references", []), list),
            "invalid cache entry",
        )
        allrefs = {}
        for ref in [*old.get("references", []), *refs]:
            require(
                isinstance(ref, dict) and slug_ok(ref.get("topic")) and isinstance(ref.get("source_id"), str),
                "invalid source reference",
            )
            allrefs[ref["topic"], ref["source_id"]] = ref
        row = {
            **old,
            "url": "https://arxiv.org/pdf/" + aid,
            "version": "arXiv:" + aid,
            "references": list(allrefs.values()),
            "pdf": str(pdf.relative_to(cache_dir)),
            "text": str(txt.relative_to(cache_dir)),
        }
        row.pop("error", None)
        try:
            status = _ensure(row, pdf, txt, fetch, stats)
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            status = "error"
            row["error"] = str(exc)
        row["status"] = status
        if row != old:
            with _lock(cache_dir / ".lock"):
                index = _load(idx)
                require(
                    index["papers"].get(aid, {}) == old,
                    "cache entry changed concurrently",
                )
                index["papers"][aid] = row
                _atomic(idx, index)
    result = {
        "source_ids": [r["source_id"] for r in refs],
        "references": refs,
        "version": aid,
        "status": status,
    }
    if status in ("cached", "text_unavailable"):
        result.update(
            pdf=str(pdf.relative_to(root)),
            sha256=row["sha256"],
            retrieved_at=row.get("retrieved_at"),
        )
    if status == "cached":
        result.update(text=str(txt.relative_to(root)), text_sha256=row["text_sha256"])
    elif status == "error":
        result["error"] = row["error"]
        stats["errors"] += 1
    elif status.endswith("mismatch"):
        stats["invalid"] += 1
    else:
        stats[status] += 1
    return result


def cache(root, topic, source_id=None, fetch=False):
    require(slug_ok(topic), "invalid topic slug")
    top = folder(folder(root / "research") / topic)
    data = json.loads(bytes_at(top, "claims.json", 8 * 1024 * 1024), object_pairs_hook=unique_object)
    require(
        isinstance(data, dict) and data.get("topic") == topic and isinstance(data.get("sources"), dict),
        "invalid sources manifest",
    )
    sources = data["sources"]
    if source_id is not None:
        require(source_id in sources, "unknown source ID")
        sources = {source_id: sources[source_id]}
    direct = {}
    report = []
    stats = {
        "hits": 0,
        "downloads": 0,
        "missing": 0,
        "invalid": 0,
        "errors": 0,
        "unsupported": 0,
        "text_unavailable": 0,
    }
    for sid, row in sources.items():
        require(isinstance(row, dict), f"invalid source {sid}")
        for field in ("url", "version", "locator"):
            nonblank(row.get(field), f"{sid}.{field}")
        ref = {
            "topic": topic,
            "source_id": sid,
            **{k: row[k] for k in ("url", "version", "locator")},
        }
        m = ARXIV.fullmatch(row["url"])
        if not m:
            report.append({**ref, "status": "not_versioned_arxiv"})
            stats["unsupported"] += 1
            continue
        aid = m[1]
        pins = re.findall(r"\b[0-9]{4}\.[0-9]{4,5}v[0-9]+\b", row["version"])
        versions = re.findall(r"\bv([0-9]+)\b", row["version"], re.IGNORECASE)
        require(
            all(pin == aid for pin in pins) and all(aid.endswith("v" + v) for v in versions),
            f"{sid}: conflicting version",
        )
        direct.setdefault(aid, []).append(ref)
    if direct:
        cache_dir = _dir(_dir(root / "output") / "literature-cache")
        for aid, refs in direct.items():
            report.append(_paper(root, cache_dir, aid, refs, fetch, stats))
    return {"topic": topic, "network_allowed": fetch, "stats": stats, "sources": report}
