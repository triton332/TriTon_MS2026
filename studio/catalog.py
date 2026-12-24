"""Portable, typed records. Rebuild SQLite with local schema, never execute archived SQL."""
from contextlib import closing
from datetime import date, datetime
import hashlib
import json
import sqlite3

from .analytics import Analytics, number
from .mv import History
from .projects import HEX, ID, MAX_META, interval, unpack, validate_project
from .releases import CHANNELS, check_ready, clean, ensure

COLUMNS = {
    "exports": "id,record",
    "snapshots": "export_id,data,digest",
    "release_videos": "id,export_id,digest,info",
    "release_log": "video,channel,revision,state,saved,payload",
    "view_counts": "channel,url,revision,posted,h48,d7,d28,updated",
    "audience_goals": "channel,revision,baseline,current,target,deadline,updated",
}
MAX_LINE = MAX_META * 3
MAX_CATALOG = 4 * 1024**3
BAD = "Dữ liệu dự án, lịch sử hoặc thống kê không khớp."


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def positive(key):
    return interval(key, 1, 2**53-1)


def verified_snapshot(row):
    raw, digest = row
    ensure(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == digest, "Bản dựng bị hỏng.")
    doc = unpack(raw)
    ensure(len(doc["tracks"]) == 1 and doc["format"] in ("TriTon/2", "TriTon/3", "TriTon/4", "TriTon/5", "TriTon/6"), BAD)
    return doc


def export_catalog(root, output, cancel):
    """Read every existing table inside one transaction, including uncheckpointed WAL rows."""
    refs, videos = set(), {}
    path = root / "exports.sqlite3"
    with output.open("xb") as out:
        out.write(b'["TriTonCatalog/1"]\n')
        if not path.exists():
            return refs, videos
        ensure(path.is_file() and not path.is_symlink() and path.stat().st_size,
               "Kho dữ liệu không đọc được.")
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            ensure(tables <= COLUMNS.keys(), "Kho có bảng mới. Hãy sao lưu bằng phiên bản tương thích.")
            ensure(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), BAD)
            for name, cols in COLUMNS.items():
                if name not in tables:
                    continue
                ensure([r[1] for r in db.execute(f"PRAGMA table_info({name})")] == cols.split(","), BAD)
                for row in db.execute(f"SELECT {cols} FROM {name} ORDER BY rowid"):
                    cancel()
                    values = list(row)
                    if name == "snapshots":
                        refs.update(validate_project(verified_snapshot(row[1:])))
                        values[1] = row[1].decode("utf-8")
                    if name in ("exports", "release_videos"):
                        info = json.loads(row[-1])
                        if name == "release_videos":
                            ensure(HEX.fullmatch(row[2]), BAD)
                            videos.setdefault(row[2], []).append((info["path"], info["file"]))
                        # Absolute paths are machine-local. Only internal destinations are restored.
                        info["path"] = ""
                        values[-1] = encode(info)
                    line = (encode([name, values]) + "\n").encode()
                    ensure(len(line) <= MAX_LINE and out.tell()+len(line) <= MAX_CATALOG,
                           "Lịch sử vượt giới hạn sao lưu.")
                    out.write(line)
    return refs, videos


def valid_info(info):
    ensure(all(isinstance(info[k], str) for k in ("file", "title", "path")) and not info["path"], BAD)
    ensure(len(info["size"]) == 2 and all(positive(n) for n in info["size"]), BAD)


def validate_row(name, values, seen):
    ensure(name in COLUMNS and type(values) is list and len(values) == len(COLUMNS[name].split(",")), BAD)
    if name == "exports":
        key, raw = values
        obj = json.loads(raw)
        valid_info(obj)
        ensure(positive(key) and ID.fullmatch(obj["id"]) and ID.fullmatch(obj["song"]) and
               HEX.fullmatch(obj["audio"]) and interval(obj["aspect"], 0, 2), BAD)
        ensure(all(isinstance(obj[k], str) for k in ("project", "source", "version", "preset", "created")), BAD)
        seen["exports"][key] = obj
    elif name == "snapshots":
        key, raw, digest = values
        ensure(positive(key), BAD)
        values[1] = raw.encode()
        doc = verified_snapshot((values[1], digest))
        t = doc["tracks"][0]
        rec = seen["exports"][key]
        ensure(all(t[k] == rec[k] for k in ("id", "audio", "song")) and
               t["settings"]["aspect"] == rec["aspect"], BAD)
        seen["refs"].update(validate_project(doc))
    elif name == "release_videos":
        key, link, digest, raw = values
        info = json.loads(raw)
        valid_info(info)
        ensure(positive(key) and HEX.fullmatch(digest), BAD)
        ensure(all(isinstance(info[k], str) for k in ("artist", "version", "song", "sourceId", "project")), BAD)
        if link is not None:
            ensure(positive(link) and link in seen["exports"], BAD)
            rec = seen["exports"][link]
            ensure(rec["id"] == info["sourceId"] and rec["song"] == info["song"] and
                   rec["size"] == info["size"], BAD)
        seen["videos"].add(digest)
    elif name == "release_log":
        video, channel, revision, state, saved, raw = values
        key = (video, channel)
        ensure(positive(video) and channel in CHANNELS and positive(revision)
               and revision == seen["revisions"].get(key, 0)+1, BAD)
        ensure(state in ("draft", "review", "approved", "posted") and datetime.fromisoformat(saved), BAD)
        data = json.loads(raw)
        ensure(clean(data, channel) == data, BAD)
        if state in ("approved", "posted"):
            check_ready(data)
        if state == "posted":
            ensure(data["url"], BAD)
            seen["links"].add((channel, data["url"]))
        seen["revisions"][key] = revision
    elif name == "view_counts":
        channel, url, rev, posted, h48, d7, d28, updated = values
        ensure((channel, url) in seen["links"] and positive(rev), BAD)
        ensure(datetime.fromisoformat(posted) and datetime.fromisoformat(updated), BAD)
        counts = [number(x) for x in (h48, d7, d28) if x is not None]
        ensure(counts == sorted(counts), BAD)
    elif name == "audience_goals":
        channel, rev, base, current, target, deadline, updated = values
        ensure(channel in CHANNELS and positive(rev) and number(target) > number(base), BAD)
        number(current)
        ensure(date.fromisoformat(deadline) and datetime.fromisoformat(updated), BAD)


def import_catalog(file, stage, cancel):
    # The temporary database is entirely separate from all existing libraries.
    with closing(History(stage).connect()):
        pass
    counts = dict.fromkeys(COLUMNS, 0)
    seen = dict(exports={}, refs=set(), videos=set(), revisions={}, links=set())
    with closing(Analytics(stage).connect()) as db, db, file.open("rb") as src:
        db.execute("PRAGMA foreign_keys=ON")
        ensure(src.readline(64) == b'["TriTonCatalog/1"]\n', BAD)
        while True:
            line = src.readline(MAX_LINE+1)
            if not line:
                break
            cancel()
            ensure(len(line) <= MAX_LINE and line.endswith(b"\n"), BAD)
            name, row = json.loads(line)
            validate_row(name, row, seen)
            cols = COLUMNS[name]
            marks = ",".join("?" for _ in row)
            db.execute(f"INSERT INTO {name}({cols}) VALUES({marks})", row)
            counts[name] += 1
        ensure(db.execute("PRAGMA foreign_key_check").fetchone() is None, BAD)
        ensure(db.execute("PRAGMA integrity_check").fetchone() == ("ok",), BAD)
    return counts, seen["refs"], seen["videos"]


def bind_videos(stage, destination, included):
    if not included:
        return
    with closing(History(stage).connect()) as db, db:
        for key, link, digest, record in db.execute(
                "SELECT id,export_id,digest,info FROM release_videos").fetchall():
            path = str(destination / "Videos" / (digest + ".mp4"))
            db.execute("UPDATE release_videos SET info=? WHERE id=?",
                       (encode(dict(json.loads(record), path=path)), key))
            if link is not None:
                row = db.execute("SELECT record FROM exports WHERE id=?", (link,)).fetchone()
                db.execute("UPDATE exports SET record=? WHERE id=?",
                           (encode(dict(json.loads(row[0]), path=path)), link))
