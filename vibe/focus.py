"""Local discovery only. The SQLite index is disposable and never authorizes a claim."""

import json
import os
import re
import sqlite3
from contextlib import closing
from itertools import zip_longest
from pathlib import Path

from research import Invalid, bytes_at, folder, require, slug_ok, unique_object

MAX_FILE = 8 * 1024 * 1024
MAX_CHUNK = 1800
ID = re.compile(r"(?:[a-z0-9-]+:)?[a-z]\d{3,}")


def encode(report):
    return (json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _compact(text, limit=650):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _chunks(text):
    buf = []
    start = 1
    size = 0
    heading = ""
    for n, line in enumerate(text.splitlines(), 1):
        if buf and (line.startswith("#") or size + len(line) > MAX_CHUNK):
            yield start, n - 1, heading, "\n".join(buf)
            buf = []
            size = 0
        if line.startswith("#"):
            heading = line.lstrip("#").strip()[:240]
        if len(line) > MAX_CHUNK:
            for i in range(0, len(line), MAX_CHUNK):
                yield n, n, heading, line[i : i + MAX_CHUNK]
            continue
        if not buf:
            start = n
        buf.append(line)
        size += len(line) + 1
    if buf:
        yield start, n, heading, "\n".join(buf)


def _read(path):
    return json.loads(
        bytes_at(path.parent, path.name, MAX_FILE).decode(),
        object_pairs_hook=unique_object,
    )


def _records(path, topic):
    if path.suffix == ".md":
        for start, end, title, body in _chunks(bytes_at(path.parent, path.name, MAX_FILE).decode()):
            if body.strip():
                yield ("note", title, start, end, body)
        return
    row = _read(path)
    if path.name == "claims.json":
        require(row["topic"] == topic and isinstance(row["claims"], list), "invalid claims")
        for sid, source in row["sources"].items():
            yield ("source", sid, 0, 0, " ".join([sid, source["url"], source["version"], source["locator"]]))
        for c in row["claims"]:
            cid = c["id"]
            yield (
                "claim",
                cid,
                0,
                0,
                " ".join([cid, c["kind"], c["statement"], c["scope"], *c["evidence"]]),
            )
        return
    rid = row["id"]
    require(
        rid == f"{topic}:{path.stem}" and isinstance(row["attempts"], list),
        "invalid round",
    )
    goal = row["goal"]["question"]
    for i, a in enumerate(row["attempts"], 1):
        yield (
            "attempt",
            rid,
            0,
            0,
            " ".join(
                [
                    rid,
                    f"#{i}",
                    goal,
                    a["method"],
                    a["scope"],
                    a["finding"],
                    a["stop_reason"],
                ]
            ),
        )
    out = row["outcome"]
    yield (
        "round",
        rid,
        0,
        0,
        " ".join(
            [
                rid,
                goal,
                row["goal"]["scope"],
                out["status"],
                out["summary"],
                *row["claims"],
            ]
        ),
    )


def _index(db):
    try:
        db.execute("CREATE VIRTUAL TABLE temp.probe USING fts5(t,tokenize='trigram')")
        fts = True
    except sqlite3.OperationalError:
        fts = False
    db.execute("BEGIN IMMEDIATE")
    db.execute(
        "CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY,topic TEXT,size INT,mtime INT,ctime INT)"
    )
    db.execute(
        "CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY,path TEXT,topic TEXT,kind TEXT,label TEXT,start INT,end INT,body TEXT,norm TEXT)"
    )
    db.execute("CREATE INDEX IF NOT EXISTS docs_path ON docs(path)")
    db.execute("CREATE INDEX IF NOT EXISTS docs_topic ON docs(topic,kind)")
    if fts:
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(norm,tokenize='trigram')")
        # A non-FTS interpreter may have refreshed the same checkout.
        if db.execute("PRAGMA user_version").fetchone()[0] != 1:
            db.execute("DELETE FROM search")
            db.execute("INSERT INTO search(rowid,norm) SELECT id,norm FROM docs")
            db.execute("PRAGMA user_version=1")
    else:
        db.execute("PRAGMA user_version=0")
    return fts


def _refresh(db, fts, root, topic, errors):
    base = root / "research" / topic
    old = {
        p: (s, m, c)
        for p, s, m, c in db.execute("SELECT path,size,mtime,ctime FROM files WHERE topic=?", (topic,))
    }

    def remove(path):
        if fts:
            db.execute(
                "DELETE FROM search WHERE rowid IN (SELECT id FROM docs WHERE path=?)",
                (path,),
            )
        db.execute("DELETE FROM docs WHERE path=?", (path,))
        db.execute("DELETE FROM files WHERE path=?", (path,))

    changes = 0
    for name, dirs, files in os.walk(base, onerror=lambda e: errors.append(str(e))):
        parent = Path(name)
        dirs[:] = [
            d for d in dirs if not d.startswith(".") and d != "__pycache__" and not (parent / d).is_symlink()
        ]
        for f in files:
            if f.startswith(".") or not (
                f.endswith(".md")
                or (parent == base and f == "claims.json")
                or (parent == base / "rounds" and f.endswith(".json"))
            ):
                continue
            p = parent / f
            path = p.relative_to(root).as_posix()
            previous = old.pop(path, None)
            try:
                st = p.lstat()
                stamp = st.st_size, st.st_mtime_ns, st.st_ctime_ns
                if previous == stamp:
                    continue
                rows = list(_records(p, topic))
            except (
                ValueError,
                TypeError,
                AttributeError,
                KeyError,
                OSError,
                RecursionError,
            ) as exc:
                errors.append(f"{path} {exc}")
                rows = None
            changes += 1
            if previous:
                remove(path)
            if rows is None:
                continue
            for kind, label, start, end, body in rows:
                norm = (label + " " + path + " " + body).casefold()
                cur = db.execute(
                    "INSERT INTO docs(path,topic,kind,label,start,end,body,norm) VALUES(?,?,?,?,?,?,?,?)",
                    (path, topic, kind, label, start, end, body, norm),
                )
                if fts:
                    db.execute(
                        "INSERT INTO search(rowid,norm) VALUES(?,?)",
                        (cur.lastrowid, norm),
                    )
            db.execute("INSERT INTO files VALUES(?,?,?,?,?)", (path, topic, *stamp))
    for path in old:
        remove(path)
    return changes + len(old)


def _frontier(base, limit, errors):
    rows = []
    directory = base / "rounds"
    if directory.exists() or directory.is_symlink():
        folder(directory)
    for p in sorted(directory.glob("*.json"), key=lambda p: (len(p.stem), p.stem)):
        try:
            row = _read(p)
            require(
                row["id"] == f"{base.name}:{p.stem}"
                and isinstance(row["attempts"], list)
                and row["attempts"],
                "invalid round",
            )
            nxt = row["next"]
            if nxt is not None:
                nxt = {k: _compact(nxt[k], 260) for k in ("question", "scope", "stop_condition")}
            rows.append(
                (
                    row["previous"],
                    {
                        "id": row["id"],
                        "status": row["outcome"]["status"],
                        "summary": _compact(row["outcome"]["summary"], 260),
                        "next": nxt,
                    },
                )
            )
        except (
            ValueError,
            TypeError,
            AttributeError,
            KeyError,
            OSError,
            RecursionError,
        ) as exc:
            errors.append(f"research/{base.name}/rounds/{p.name} {exc}")
    parents = {parent for parent, _ in rows if isinstance(parent, str)}
    leaves = [r for _, r in reversed(rows) if r["id"] not in parents and r["next"]]
    return len(rows), len(leaves), leaves[:limit]


def _results(db, fts, topics, words, kind, limit):
    # Check ID boundaries after FTS. Chinese characters adjacent to an ID are allowed.
    ids = [w for w in words if ID.fullmatch(w)]
    patterns = [re.compile(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])") for w in ids]
    db.create_function("ids_ok", 1, lambda s: all(p.search(s) for p in patterns))
    db.create_function(
        "priority",
        2,
        lambda k, l: (
            0
            if k in ("claim", "round") and (l.casefold() in ids or l.casefold().split(":")[-1] in ids)
            else 1
            if any(p.match(l.casefold()) for p in patterns)
            else 2
            if k == "claim"
            else 3
        ),
    )
    params = []
    clauses = ["d.topic=?"]
    if kind != "all":
        clauses.append("d.kind=?")
        params.append(kind)
    for w in words:
        clauses.append("instr(d.norm,?)>0")
        params.append(w)
    if ids:
        clauses.append("ids_ok(d.norm)")
    table = "docs d"
    order = ""
    long = [w for w in words if len(w) >= 3]
    if fts and long:
        table += " JOIN search ON search.rowid=d.id"
        clauses.append("search MATCH ?")
        params.append(" AND ".join('"' + w.replace('"', '""') + '"' for w in long))
        order = "bm25(search),"
    where = " FROM " + table + " WHERE " + " AND ".join(clauses)
    sql = (
        "SELECT d.kind,d.label,d.path,d.start,d.end,d.body,priority(d.kind,d.label) AS tier"
        + where
        + " ORDER BY tier,"
        + order
        + "d.path,d.start,d.id LIMIT ?"
    )
    total = 0
    groups = []
    for topic in topics:
        args = [topic, *params]
        total += db.execute("SELECT count(*)" + where, args).fetchone()[0]
        groups.append(db.execute(sql, [*args, limit]).fetchall())
    # Interleave topics so that one long notebook cannot bury a related topic.
    ranked = [r for batch in zip_longest(*groups) for r in batch if r]
    ranked.sort(key=lambda x: min(2, x[-1]))
    out = []
    for k, l, p, a, b, body, _ in ranked[:limit]:
        pos = body.casefold().find(words[0])
        start = max(0, pos - 100)
        out.append(
            {
                "kind": k,
                "id_or_heading": _compact(l, 100),
                "path": p,
                "lines": [a, b] if a else None,
                "preview": _compact(body[start : start + 850], 550),
            }
        )
    return total, out


def _pack(report, matches, frontier):
    budget = report["byte_budget"]

    def fits():
        return len(encode(report)) <= budget

    for key, rows in (("matches", matches), ("frontier", frontier)):
        for item in rows:
            report[key].append(item)
            report["omitted_" + key] -= 1
            if fits():
                continue
            if len(report[key]) == 1 and (key == "matches" or not report["matches"]):
                for size in (120, 64, 24, 12):
                    report["question"] = _compact(report["question"], size)
                    if key == "matches":
                        item["preview"] = _compact(item["preview"], size)
                        item["id_or_heading"] = _compact(item["id_or_heading"], max(70, size))
                    else:
                        item["summary"] = _compact(item["summary"], size)
                        item["next"] = {k: _compact(v, size) for k, v in item["next"].items()}
                    if fits():
                        break
                if fits():
                    break
            report[key].pop()
            report["omitted_" + key] += 1
            break
    if not fits():
        report["question"] = _compact(report["question"], 24)
    if not fits():
        report.pop("first_error", None)
    require(fits(), "metadata exceeds byte budget")
    return report


def focus(root, topic, related=(), query="", kind="all", limit=8, budget=12000):
    require(1 <= limit <= 30, "limit must be 1..30")
    require(1000 <= budget <= 40000, "byte budget must be 1000..40000")
    topics = list(dict.fromkeys([topic, *related]))
    require(len(topics) <= 5, "at most five selected topics")
    words = query.casefold().split()
    require(
        len(words) <= 12 and len(query) <= 400 and "\0" not in query,
        "invalid query (max 12 words / 400 characters)",
    )
    require(
        words or (not query and kind == "all" and not related),
        "supply a nonempty --query",
    )
    base = folder(root / "research")
    for t in topics:
        require(slug_ok(t), "invalid topic slug")
        manifest = _read(folder(base / t) / "claims.json")
        require(
            isinstance(manifest, dict)
            and manifest.get("topic") == t
            and isinstance(manifest.get("claims"), list)
            and isinstance(manifest.get("question"), str),
            f"invalid claims manifest for {t}",
        )
        if t == topic:
            question = _compact(manifest["question"], 240)
    errors = []
    changed = 0
    count = 0
    matches = []
    retrieval = "frontier-only"
    if words:
        output = root / "output"
        output.mkdir(exist_ok=True)
        index = folder(output) / "research-index"
        index.mkdir(exist_ok=True)
        path = folder(index) / "focus-v3.sqlite3"
        require(not path.is_symlink(), "symlink in index")
        try:
            with closing(sqlite3.connect(path, timeout=30)) as db:
                fts = _index(db)
                changed = sum(_refresh(db, fts, root, t, errors) for t in topics)
                db.commit()
                db.execute("BEGIN")
                count, matches = _results(db, fts, topics, words, kind, limit)
                retrieval = "trigram+exact" if fts and any(len(w) >= 3 for w in words) else "exact-scan"
        except sqlite3.Error as exc:
            raise Invalid(f"local search index {path}: {exc}") from exc
    n, leaves, frontier = _frontier(base / topic, limit, errors)
    report = {
        "topic": topic,
        "question": question,
        "lookup_only": True,
        "rounds": n,
        "frontier_total": leaves,
        "frontier": [],
        "matches_total": count,
        "matches": [],
        "changed_files": changed,
        "read_errors": len(set(errors)),
        "retrieval": retrieval,
        "byte_budget": budget,
        "omitted_matches": count,
        "omitted_frontier": leaves,
    }
    if errors:
        report["first_error"] = _compact(errors[0], 100)
    return _pack(report, matches, frontier)
