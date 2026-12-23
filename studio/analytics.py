"""Offline performance data. The append-only release log stays authoritative."""
from contextlib import closing
from datetime import date, datetime, timedelta
import json

from studio.releases import CHANNELS, KINDS, VN, Planner, ensure

WINDOWS = {"48h": 2, "7d": 7, "28d": 28}
LABELS = {"48h": "48 giờ", "7d": "7 ngày", "28d": "28 ngày"}
FORMATS = {"mv": "MV", "short": "Video ngắn", "story": "Music Stories", "video": "Video"}
NETWORKS = {"youtube": "YouTube", "facebook": "Facebook"}
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS view_counts(
        channel TEXT NOT NULL, url TEXT NOT NULL, revision INTEGER NOT NULL,
        posted TEXT NOT NULL, h48 INTEGER, d7 INTEGER, d28 INTEGER, updated TEXT NOT NULL,
        PRIMARY KEY(channel,url))""",
    """CREATE TABLE IF NOT EXISTS audience_goals(
        channel TEXT PRIMARY KEY, revision INTEGER NOT NULL, baseline INTEGER NOT NULL,
        current INTEGER NOT NULL, target INTEGER NOT NULL, deadline TEXT NOT NULL,
        updated TEXT NOT NULL)""",
)


def number(value):
    ensure(type(value) is int and 0 <= value <= 999999999999,
           "Chỉ nhập số nguyên từ 0 đến 999.999.999.999.")
    return value


def minute(value):
    return value.astimezone(VN).isoformat(timespec="minutes")[:16]


def post_time(value, now):
    try:
        when = datetime.strptime(value, "%Y-%m-%dT%H:%M").replace(tzinfo=VN)
        ensure(minute(when) == value and when.year >= 1900 and when <= now)
        return when
    except (ValueError, TypeError) as exc:
        raise ValueError("Kiểm tra giờ đăng thực tế theo giờ Việt Nam. Không chọn thời điểm tương lai.") from exc


def publications(db):
    # The same link can be confirmed again, even for another copy of an MP4.
    # Keep the original confirmation time and the most recent confirmed metadata.
    posts = {}
    for channel, saved, payload, raw, key in db.execute(
            "SELECT l.channel,l.saved,l.payload,v.info,v.id FROM release_log l "
            "JOIN release_videos v ON v.id=l.video WHERE l.state='posted' "
            "ORDER BY l.saved,l.rowid"):
        data, info = json.loads(payload), json.loads(raw)
        link = channel, data["url"]
        confirmed = posts[link]["confirmed"] if link in posts else saved[:16]
        posts[link] = dict(channel=channel, url=data["url"], confirmed=confirmed,
                           title=data["title"], kind=data["kind"], video=key,
                           song=info.get("song", ""), name=info["title"] or data["title"], artist=info["artist"])
    return posts


def metrics(db, now):
    saved = {(c, url): (rev, posted, [v1, v2, v3], updated)
             for c, url, rev, posted, v1, v2, v3, updated in db.execute(
                 "SELECT channel,url,revision,posted,h48,d7,d28,updated FROM view_counts")}
    rows = []
    for key, post in publications(db).items():
        rev, posted, values, updated = saved.get(key, (0, post["confirmed"], [None]*3, ""))
        origin = datetime.fromisoformat(posted).replace(tzinfo=VN)
        due = {k: minute(origin+timedelta(days=d)) for k, d in WINDOWS.items()}
        rows.append(dict(post, posted=posted, revision=rev, updated=updated,
                         due=due, views=dict(zip(WINDOWS, values))))
    goals = {}
    for c, rev, base, current, target, deadline, updated in db.execute(
            "SELECT channel,revision,baseline,current,target,deadline,updated FROM audience_goals"):
        goals[c] = dict(channel=c, revision=rev, baseline=base, current=current, target=target,
                        deadline=deadline, updated=updated, progress=(current-base)/(target-base),
                        remaining=max(0, target-current))
    return dict(rows=sorted(rows, key=lambda r: r["posted"], reverse=True),
                goals=goals, now=minute(now))


def summary(rows, window, now):
    measured = [r["views"][window] for r in rows if r["views"][window] is not None]
    due = sum(r["views"][window] is None and r["due"][window] <= now for r in rows)
    return dict(count=len(rows), measured=len(measured), due=due,
                total=sum(measured) if measured else None,
                average=sum(measured)/len(measured) if measured else None)


def ranking(rows, window, songs):
    """Only rank measured posts from a single format, platform and checkpoint."""
    result = {}
    for row in rows:
        value = row["views"][window]
        if value is None:
            continue
        key = row["song"] if songs else row["url"]
        if not key:  # Imported MP4s have no trusted SongID.
            continue
        item = result.setdefault(key, dict(title=row["name"] if songs else row["title"],
                                           id=key, artist=row["artist"], count=0, total=0))
        item["total"] += value
        item["count"] += 1
    ordered = sorted(result.values(), key=lambda r: (-r["total"], r["title"].casefold(), r["id"]))
    for i, row in enumerate(ordered):
        tied = i and row["total"] == ordered[i-1]["total"]
        row["rank"] = ordered[i-1]["rank"] if tied else i+1
    return ordered


def worklist(data):
    # Keep the next action visible even if the current channel has no due posts.
    pending = [(r["due"][w], r["channel"], r["kind"], w, r["url"])
               for r in data["rows"] for w in WINDOWS if r["views"][w] is None]
    if not pending:
        return None
    due, channel, kind, window, url = min(pending)
    return dict(count=sum(p[0] <= data["now"] for p in pending), due=due, url=url,
                filters=dict(channel=channel, kind=kind, window=window))


def dashboard(data, kind=None, window="7d", channel=None):
    if kind is None:
        kind = data["rows"][0]["kind"] if data["rows"] else "mv"
    ensure(kind in KINDS and window in WINDOWS, "Bộ lọc thống kê không hợp lệ.")
    rows = [r for r in data["rows"] if r["kind"] == kind]
    if channel is None:
        channel = rows[0]["channel"] if rows else "youtube"
    ensure(channel in CHANNELS)
    groups = {c: [r for r in rows if r["channel"] == c] for c in CHANNELS}
    selected = groups[channel]
    stats = {c: summary(group, window, data["now"]) for c, group in groups.items()}
    counts = {k: sum(r["kind"] == k for r in data["rows"]) for k in KINDS}
    return dict(data, queue=worklist(data), rows=selected, kind=kind, channel=channel, window=window, counts=counts,
                stats=stats, posts=ranking(selected, window, False), songs=ranking(selected, window, True))


def check_revision(db, data, channel, url=None):
    if url is None:
        result = db.execute("SELECT revision FROM audience_goals WHERE channel=?", (channel,))
    else:
        result = db.execute("SELECT revision FROM view_counts WHERE channel=? AND url=?", (channel, url))
    rev = (result.fetchone() or (0,))[0]
    ensure(type(data.get("revision")) is int and data["revision"] == rev,
           "Số liệu đã thay đổi. Hãy mở lại thống kê.")
    return rev+1


class Analytics:
    def __init__(self, root):
        self.planner = Planner(root)

    def connect(self):
        db = self.planner.connect()
        try:
            for sql in SCHEMA:
                db.execute(sql)
            return db
        except Exception:
            db.close()
            raise

    def read(self):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN")
            return metrics(db, datetime.now(VN))

    def save_views(self, data):
        now = datetime.now(VN)
        c, url = data.get("channel"), data.get("url")
        ensure(c in CHANNELS and isinstance(url, str))
        when = post_time(data.get("posted"), now)
        values = data.get("views")
        ensure(isinstance(values, dict) and values.keys() == WINDOWS.keys(), "Cần đủ ba ô lượt xem.")
        last = 0
        for window, days in WINDOWS.items():
            v = values[window]
            if v is None:
                continue
            ensure(when + timedelta(days=days) <= now, "Chưa đến mốc " + LABELS[window] + ".")
            ensure(number(v) >= last, "Lượt xem lũy kế ở mốc sau phải bằng hoặc cao hơn mốc trước.")
            last = v
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            ensure((c, url) in publications(db), "Không có xác nhận đã đăng cho liên kết này.")
            rev = check_revision(db, data, c, url)
            db.execute("INSERT OR REPLACE INTO view_counts "
                       "(channel,url,revision,posted,h48,d7,d28,updated) VALUES (?,?,?,?,?,?,?,?)",
                       (c, url, rev, minute(when), *(values[w] for w in WINDOWS), minute(now)))

    def save_goal(self, data):
        c = data.get("channel")
        ensure(c in CHANNELS)
        base, current, target = (number(data.get(k)) for k in ("baseline", "current", "target"))
        ensure(target > base, "Đích tăng trưởng cần cao hơn số ban đầu.")
        try:
            deadline = date.fromisoformat(data["deadline"])
            ensure(deadline.isoformat() == data["deadline"] and deadline.year >= 1900)
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError("Chọn ngày kết thúc hợp lệ.") from exc
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            rev = check_revision(db, data, c)
            db.execute("INSERT OR REPLACE INTO audience_goals "
                       "(channel,revision,baseline,current,target,deadline,updated) VALUES (?,?,?,?,?,?,?)",
                       (c, rev, base, current, target, deadline.isoformat(), minute(datetime.now(VN))))
