"""A read-only cross-project view and a single-save import for the active store."""
from collections import defaultdict
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import unicodedata

from .projects import HEX, ID, Library, check, validate_project
from .releases import CHANNELS


def title_key(text):
    value = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return " ".join("".join(c for c in value if not unicodedata.combining(c)).split())


def display(title, filename):
    return title.strip() or Path(filename).stem or filename


def _videos(path):
    # Older stores can lack some or all of the release and retention tables.
    if not path.exists():
        return
    if path.is_symlink():
        raise ValueError("Tệp lịch sử không hợp lệ.")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "exports" not in tables:
            return
        kept = {r[0] for r in db.execute("SELECT export_id FROM snapshots")} if "snapshots" in tables else set()
        linked, logs = {}, defaultdict(dict)
        if "release_videos" in tables:
            for export, key, raw in db.execute(
                    "SELECT export_id,id,info FROM release_videos WHERE export_id IS NOT NULL"):
                try:
                    info = json.loads(raw)
                    check(isinstance(info, dict) and isinstance(info.get("artist", ""), str))
                    linked[export] = key, info.get("artist", "")
                except (TypeError, ValueError, RecursionError):
                    yield None
            if "release_log" in tables:
                # Only the last state and the audit length. Never send evidence, paths or private notes.
                for key, channel, revision, state in db.execute(
                        "SELECT video,channel,revision,state FROM release_log ORDER BY video,channel,revision"):
                    if channel in CHANNELS and state in ("draft", "review", "approved", "posted"):
                        logs[key][channel] = dict(revision=revision, state=state)
        for key, record in db.execute("SELECT id,record FROM exports ORDER BY id DESC"):
            try:
                r = json.loads(record)
                check(ID.fullmatch(r["song"]) and ID.fullmatch(r["id"]) and HEX.fullmatch(r["audio"]))
                check(all(type(r[k]) is str for k in ("source", "title", "file", "version", "project", "created")))
                check(type(r["aspect"]) is int and r["aspect"] in (0, 1, 2))
                video, artist = linked.get(key, (None, ""))
                yield dict(song=r["song"], id=r["id"], audio=r["audio"], key=key, kept=key in kept,
                           title=display(r["title"], r["source"]), artist=artist, filename=r["source"],
                           file=r["file"], label=r["version"], project=r["project"], aspect=r["aspect"],
                           created=r["created"], linked=video is not None, logs=logs.get(video, {}))
            except (KeyError, TypeError, ValueError, RecursionError):
                yield None


def scan(library):
    """Group by stable IDs. A shared name or file is a review hint, never a join key."""
    songs, titles, files = {}, defaultdict(set), defaultdict(set)
    result = dict(active=library.active, projects=0, skipped=0, fallback=0, historyWarning=False)

    def add(kind, row):
        song = row["song"]
        group = songs.setdefault(song, dict(song=song, versions=[], videos=[]))
        group[kind].append(row)
        token = title_key(row["title"])
        if token:
            titles[token].add(song)
        files[row["audio"]].add((song, row["id"]))

    drafts = []
    for path in library.drafts.glob("*.json"):
        try:
            drafts.append((path.stem == library.active, path.stat().st_mtime_ns, path.stem))
        except OSError:
            result["skipped"] += 1
    # Retain summaries only. Full manifests can contain thousands of caption cues.
    for current, _, key in sorted(drafts, reverse=True):
        try:
            doc, used = library.snapshot(key)
            fallback = used.suffix == ".bak"
        except (ValueError, TypeError, OSError, KeyError, RecursionError):
            result["skipped"] += 1
            continue
        result["projects"] += 1
        result["fallback"] += int(fallback)
        for t in sorted(doc["tracks"], key=lambda t: not t["master"]):
            add("versions", dict(key=key, current=current, backup=fallback,
                                 project=doc["name"], id=t["id"], song=t["song"],
                                 title=display(t["title"], t["filename"]), artist=t["artist"],
                                 filename=t["filename"], audio=t["audio"], label=t["label"],
                                 master=t["master"], states=[c["state"] for c in t["channels"]]))
    try:
        for video in _videos(library.root.parent / "exports.sqlite3"):
            if video:
                add("videos", video)
            else:
                result["skipped"] += 1
    except (sqlite3.Error, OSError, ValueError, TypeError, AttributeError, RecursionError):
        result["historyWarning"] = True

    for group in songs.values():
        rows = group["versions"] + group["videos"]
        group["count"] = len({t["id"] for t in rows})
        for row in rows:
            row["sameFile"] = len(files[row["audio"]]) > 1
            row["sameTitle"] = len(titles[title_key(row["title"])]) > 1
    result["songs"] = list(songs.values())
    return result


def locate(library, target):
    """Recheck the occurrence before switching, even when a draft was replaced."""
    doc, _ = library.snapshot(target["key"])
    for track in doc["tracks"]:
        if all(track[k] == target[k] for k in ("song", "id", "audio")):
            doc.update(selected=track["id"], millis=0)
            return doc
    raise ValueError("Bản nháp đã thay đổi. Hãy mở lại Toàn kho.")


def commit(library, request):
    """Validate all additions before a single atomic draft write. Never edit another draft."""
    doc, append = request["doc"], request["append"]
    check(request["active"] == library.active and type(append) is bool)
    validate_project(doc)
    start = 0
    if append:
        previous, used = library.snapshot(library.active)
        start = len(previous["tracks"])
        if (used.suffix != ".json" or previous["name"] != doc["name"]
                or previous["tracks"] != doc["tracks"][:start]):
            raise ValueError("Dự án đã thay đổi. Hãy mở lại Toàn kho trước khi nhập.")
    additions = doc["tracks"][start:]
    check(additions and doc["selected"] == additions[0]["id"])
    labels = {(r["song"], title_key(r["label"])) for r in doc["tracks"][:start]}
    for track in additions:
        pair = (track["song"], title_key(track["label"]))
        check(pair[1] and pair not in labels)
        labels.add(pair)
        check(not track["notes"] and not track.get("design", {}).get("cues"))
        check(all(c == dict(rights=0, state=0, url="") for c in track["channels"]))
    target = library if append else Library(library.root)
    target.autosave(doc)
    library.active = target.active
    return len(additions)
