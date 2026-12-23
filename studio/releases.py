"""Local release plans. No platform credentials, requests, or scheduled callbacks."""
from contextlib import closing
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import unicodedata
from urllib.parse import urlsplit


VN = timezone(timedelta(hours=7))
CHANNELS = ("youtube", "facebook")
KINDS = ("mv", "short", "story", "video")
LIMITS = {"title": 250, "genre": 100, "description": 10000, "hashtags": 1000,
          "evidence": 1000, "schedule": 16, "url": 1000}
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS release_videos(
        id INTEGER PRIMARY KEY, export_id INTEGER UNIQUE REFERENCES exports(id),
        digest TEXT NOT NULL, info TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS release_log(
        video INTEGER NOT NULL REFERENCES release_videos(id),
        channel TEXT NOT NULL, revision INTEGER NOT NULL, state TEXT NOT NULL,
        saved TEXT NOT NULL, payload TEXT NOT NULL,
        PRIMARY KEY(video,channel,revision))""",
)


def ensure(ok, message="Thông tin phát hành không hợp lệ."):
    if not ok:
        raise ValueError(message)


def init(db):
    for sql in SCHEMA:
        db.execute(sql)


def fingerprint(path):
    path = Path(path)
    try:
        ensure(path.suffix.lower() == ".mp4" and path.is_file() and not path.is_symlink(),
               "Không tìm thấy MP4 gốc. Chọn lại đúng tệp.")
        digest = hashlib.sha256()
        with path.open("rb") as f:
            start = os.fstat(f.fileno())
            ensure(start.st_size, "MP4 rỗng.")
            for block in iter(lambda: f.read(1024*1024), b""):
                digest.update(block)
            end = path.stat()
        ensure(os.path.samestat(start, end) and start.st_size == end.st_size
               and start.st_mtime_ns == end.st_mtime_ns, "MP4 đang thay đổi. Vui lòng thử lại.")
        return digest.hexdigest()
    except OSError as exc:
        raise ValueError("Không đọc được MP4. Hãy chọn lại đúng tệp.") from exc


def attach(db, export_id, digest, info):
    ensure(isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest))
    init(db)
    return db.execute("INSERT INTO release_videos(export_id,digest,info) VALUES (?,?,?)",
                      (export_id, digest, json.dumps(info, ensure_ascii=False))).lastrowid


def valid_url(url, channel):
    try:
        parts = urlsplit(url)
        domains = ("youtube.com", "youtu.be") if channel == "youtube" else ("facebook.com", "fb.watch", "fb.com")
        host = parts.hostname or ""
        return (parts.scheme == "https" and not parts.username and not parts.password
                and parts.port in (None, 443) and bool(parts.path.strip("/"))
                and not re.search(r"[\s\\]", url)
                and any(host == name or host.endswith("." + name) for name in domains))
    except ValueError:
        return False


def normalize_tags(value):
    tags, seen = [], set()
    for item in re.split(r"[\s,，]+", value):
        if not item:
            continue
        tag = unicodedata.normalize("NFC", item.lstrip("#"))
        ensure(tag and any(c.isalnum() for c in tag) and
               all(c == "_" or c.isalnum() or unicodedata.category(c).startswith("M") for c in tag),
               "Hashtag chỉ dùng chữ, số và gạch dưới. Ngăn cách các thẻ bằng dấu cách.")
        if tag.casefold() not in seen:
            tags.append("#" + tag)
            seen.add(tag.casefold())
    result = " ".join(tags)
    ensure(len(result) <= LIMITS["hashtags"], "Danh sách hashtag quá dài.")
    return result


def clean(data, channel):
    ensure(isinstance(data, dict))
    out = {}
    for k, limit in LIMITS.items():
        value = data.get(k)
        ensure(isinstance(value, str) and len(value) <= limit and "\0" not in value)
        out[k] = value.strip()
        if k not in ("description", "evidence"):
            ensure(not re.search(r"[\r\n]", out[k]))
    for k in ("rights", "disclosure"):
        ensure(type(data.get(k)) is int and data[k] in (0, 1, 2))
        out[k] = data[k]
    ensure(data.get("kind") in KINDS)
    out["kind"] = data["kind"]
    out["hashtags"] = normalize_tags(out["hashtags"])
    if out["schedule"]:
        try:
            when = datetime.strptime(out["schedule"], "%Y-%m-%dT%H:%M")
            ensure(when.isoformat(timespec="minutes") == out["schedule"])
        except ValueError as exc:
            raise ValueError("Lịch đăng cần ngày và giờ hợp lệ theo giờ Việt Nam.") from exc
    if out["url"]:
        ensure(valid_url(out["url"], channel), "Nhập liên kết HTTPS của bài đăng đúng kênh.")
    return out


def initial(info):
    w, h = info["size"]
    return dict({k: "" for k in LIMITS}, title=info["title"][:250],
                kind="short" if h > w else "video", rights=0, disclosure=0)


def check_ready(data):
    ensure(data["title"] and data["description"], "Cần có tiêu đề và nội dung trước khi duyệt.")
    ensure(data["rights"] == 1, "Cần xác nhận quyền sử dụng nhạc và hình ảnh.")
    ensure(data["evidence"], "Cần ghi căn cứ sử dụng nhạc và hình ảnh.")
    ensure(data["disclosure"], "Cần đánh giá việc khai báo AI cho kênh này.")


def transition(previous, data, action):
    state, before = previous["state"], previous["data"]
    changed = any(data[k] != before[k] for k in data if k != "url")
    if action == "save":
        if state in ("approved", "posted") and (changed or (state == "posted" and before != data)):
            return "review"
        return state
    if action == "review":
        ensure(data["title"], "Cần tiêu đề để chuyển sang chờ duyệt.")
        return "review"
    if action == "draft":
        return "draft"
    ensure(action in ("approve", "post"))
    check_ready(data)
    ensure(not changed, "Nội dung đã đổi. Lưu và duyệt lại trước khi xác nhận.")
    if action == "approve":
        ensure(state == "review", "Hãy chuyển sang chờ duyệt trước.")
        return "approved"
    ensure(state == "approved", "Phiên bản này chưa được duyệt.")
    ensure(data["url"], "Cần liên kết bài đăng trước khi xác nhận đã đăng.")
    return "posted"


def ticket(key, channel):
    ensure(type(key) is int and 0 < key < 2**53 and channel in CHANNELS)
    return key, channel


class Planner:
    def __init__(self, root):
        self.file = Path(root) / "exports.sqlite3"

    def connect(self):
        db = sqlite3.connect(self.file, timeout=3)
        init(db)
        return db

    @staticmethod
    def asset(db, key):
        ticket(key, "youtube")
        row = db.execute("SELECT info,digest,export_id FROM release_videos WHERE id=?", (key,)).fetchone()
        ensure(row, "Không tìm thấy video trong lịch phát hành.")
        return dict(json.loads(row[0]), key=key, digest=row[1], exportId=row[2])

    @staticmethod
    def current(db, video, channel):
        row = db.execute("SELECT revision,state,payload,saved FROM release_log "
                         "WHERE video=? AND channel=? ORDER BY revision DESC LIMIT 1",
                         ticket(video["key"], channel)).fetchone()
        if row:
            return dict(revision=row[0], state=row[1], data=json.loads(row[2]), saved=row[3])
        return dict(revision=0, state="draft", data=initial(video), saved="")

    def details(self, key, channel, offset=0):
        ticket(key, channel)
        ensure(type(offset) is int and 0 <= offset <= 1000000)
        with closing(self.connect()) as db:
            video = self.asset(db, key)
            current = self.current(db, video, channel)
            events = [dict(revision=rev, state=state, saved=stamp, data=json.loads(raw))
                      for rev, state, stamp, raw in db.execute(
                          "SELECT revision,state,saved,payload FROM release_log "
                          "WHERE video=? AND channel=? ORDER BY revision DESC LIMIT 11 OFFSET ?",
                          (key, channel, offset))]
            return dict(video=video, channel=channel, events=events[:10], more=len(events)>10, **current)

    def board(self):
        with closing(self.connect()) as db:
            rows = []
            for key, raw, export_id in db.execute(
                    "SELECT id,info,export_id FROM release_videos ORDER BY id DESC"):
                info = json.loads(raw)
                item = dict(key=key, file=info["file"], title=info["title"], artist=info["artist"],
                            size=info["size"], exportId=export_id)
                for channel in CHANNELS:
                    plan = self.current(db, item, channel)
                    data = plan["data"]
                    item[channel] = dict(state=plan["state"], schedule=data["schedule"],
                                         title=data["title"], revision=plan["revision"])
                rows.append(item)
            return dict(rows=rows, now=datetime.now(VN).isoformat(timespec="minutes")[:16])

    def save(self, key, channel, revision, data, action):
        ticket(key, channel)
        ensure(type(revision) is int and revision >= 0)
        values = clean(data, channel)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            video = self.asset(db, key)
            previous = self.current(db, video, channel)
            ensure(revision == previous["revision"], "Đã có thay đổi mới. Mở lại hồ sơ trước khi lưu.")
            state = transition(previous, values, action)
            if action in ("approve", "post"):
                ensure(fingerprint(video["path"]) == video["digest"],
                       "MP4 đã thay đổi. Chọn lại đúng tệp hoặc thêm video mới để duyệt riêng.")
            if not revision or previous["data"] != values or previous["state"] != state:
                db.execute("INSERT INTO release_log(video,channel,revision,state,saved,payload) "
                           "VALUES(?,?,?,?,?,?)", (key, channel, revision+1, state,
                           datetime.now(VN).isoformat(timespec="seconds"),
                           json.dumps(values, ensure_ascii=False)))
        return self.details(key, channel)

    def add_file(self, path):
        path = Path(path)
        digest = fingerprint(path)
        with closing(self.connect()) as db, db:
            for key, raw in db.execute("SELECT id,info FROM release_videos WHERE digest=?", (digest,)):
                if Path(json.loads(raw)["path"]) == path:
                    return key
            try:
                result = subprocess.run([
                    "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
                    "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                    "-of", "json", str(path)], capture_output=True, check=True, timeout=45,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                info = json.loads(result.stdout)
                stream = info["streams"][0]
                size = [int(stream["width"]), int(stream["height"])]
                ensure(min(size) > 0 and float(info["format"]["duration"]) > 0)
            except (OSError, subprocess.SubprocessError, IndexError, TypeError, KeyError, ValueError) as exc:
                raise ValueError("Không đọc được video MP4. Kiểm tra tệp và FFprobe.") from exc
            return attach(db, None, digest, dict(path=str(path), file=path.name, size=size,
                          title=path.stem, artist="", project="", version="", song="", sourceId=""))

    def relink(self, key, path):
        path = Path(path)
        digest = fingerprint(path)
        with closing(self.connect()) as db, db:
            video = self.asset(db, key)
            ensure(video["digest"] == digest, "Tệp này khác video gốc. Dùng Thêm MP4 để tạo hồ sơ riêng.")
            raw = db.execute("SELECT info FROM release_videos WHERE id=?", (key,)).fetchone()[0]
            data = dict(json.loads(raw), path=str(path), file=path.name)
            db.execute("UPDATE release_videos SET info=? WHERE id=?",
                       (json.dumps(data, ensure_ascii=False), key))
        return key
