"""Non-destructive inventory, verification and explicit repair of one active store."""
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
from tempfile import TemporaryDirectory
from uuid import uuid4

from .backup import MAX_VIDEO, Progress, available
from .catalog import COLUMNS, verified_snapshot
from .projects import CHUNK, HEX, ID, MAX_FILE, MAX_META, unpack
from .releases import ensure

ROLES = {"audio": "Âm thanh", "background": "Hình nền", "cover": "Ảnh bìa", "logo": "Logo"}
EXTENSIONS = {".wav", ".mp3", ".ogg", ".flac", ".png", ".jpg", ".jpeg", ".webp", ".mp4"}
BAD_RECORD = (KeyError, ValueError, TypeError, RecursionError, OSError, OverflowError)
STALE = "Dữ liệu đã đổi. Hãy kiểm tra lại kho."
INVALID = "Không thể đọc tệp này an toàn."
DIFFERENT = "Tệp khác bản gốc. Hãy chọn tệp có cùng nội dung."
NO_PLAN = "Hãy chọn và đối chiếu lại tệp trước khi xác nhận."


class Cancelled(ValueError):
    pass


class ScanProgress(Progress):
    def cancel(self):
        if self.stop and self.stop.is_set():
            raise Cancelled("Đã hủy kiểm tra. Kho vẫn được giữ nguyên.")


def linked(path):
    # Do not descend into symlinks, Windows junctions or cloud placeholders.
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) &
                                            stat.FILE_ATTRIBUTE_REPARSE_POINT)


def folder(path):
    ensure(not linked(path) and path.is_dir(), INVALID)


def signature(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def read_file(path, limit, progress, output=None):
    """Read exactly one stable regular file, optionally into a private staging area."""
    before = path.lstat()
    ensure(not linked(path) and stat.S_ISREG(before.st_mode) and before.st_size <= limit, INVALID)
    sha, size = hashlib.sha256(), 0
    with path.open("rb") as source:
        ensure(signature(before) == signature(os.fstat(source.fileno())), STALE)
        while True:
            progress.cancel()
            block = source.read(CHUNK)
            if not block:
                break
            size += len(block)
            ensure(size <= before.st_size, STALE)
            sha.update(block)
            if output:
                output.write(block)
    ensure(size == before.st_size and signature(path.lstat()) == signature(before), STALE)
    return sha.hexdigest(), size, signature(before)


def inspect_path(path, expected, limit, progress):
    if path is None:
        return "detached", 0, None, None
    try:
        actual, size, mark = read_file(path, limit, progress)
        status = "unverified" if not expected else "ok" if actual == expected else "changed"
        return status, size, mark, actual
    except Cancelled:
        raise
    except FileNotFoundError:
        return "missing", 0, None, None
    except (OSError, ValueError):
        return "unreadable", 0, None, None


@dataclass(frozen=True)
class Target:
    ref: str
    path: object
    mark: object
    actual: object
    video: int = 0
    raw: str = ""


def local_video(raw):
    if not raw:
        return None
    path = Path(raw)
    ensure(path.is_absolute() and path.suffix.lower() == ".mp4" and
           not str(path).startswith(("//", "\\\\")), INVALID)
    return path


def asset_ref(name):
    return HEX.fullmatch(name) is not None


class Health:
    """The page receives display labels and opaque keys only, never a path to write."""
    def __init__(self, root):
        self.root = Path(root)
        self.media = self.root / "Projects" / "media"
        self.drafts = self.root / "Projects" / "drafts"
        self.db = self.root / "exports.sqlite3"
        self.quarantine = self.root / "Recovery"
        self.reset()

    def reset(self):
        self.token = uuid4().hex
        self.managed_links = set()
        self.targets = {}
        self.proposals = {}
        self.plan = None
        self.refs = {}
        self.projects = []
        self.videos = []
        self.notes = []
        self.counts = dict(drafts=0, backups=0, snapshots=0, recoveryBytes=0, recoveryCount=0)
        self.marks = {}
        self.uncertain = False

    def warn(self, label, reason, uncertain=True):
        self.uncertain |= uncertain
        self.notes.append(dict(label=label, reason=reason))

    def document(self, doc, location, key):
        title = doc["name"]
        current = location == "draft"
        name = title + " · " + key[:8]
        if location == "backup":
            name = "Dự phòng · " + name
        if location == "build":
            name = title + " · MP4 #" + key
        ids = set()
        for rec in doc["tracks"]:
            for role, kind in ROLES.items():
                ref = rec.get(role)
                if not ref:
                    continue
                ids.add(ref)
                info = self.refs.setdefault(ref, dict(roles=set(), uses=set(), projects=set(), names=set()))
                info["roles"].add(kind)
                info["uses"].add(name)
                if current:
                    info["projects"].add(key)
                if role == "audio":
                    info["names"].add(rec["filename"])
                else:
                    info["names"].add(kind + " · " + (rec["title"] or rec["filename"]))
            for clip in rec.get("design", {}).get("sequence", {}).get("clips", []):
                ref = clip["ref"]
                ids.add(ref)
                info = self.refs.setdefault(ref, dict(roles=set(), uses=set(), projects=set(), names=set()))
                info["roles"].add("Video nền" if clip["kind"]=="video" else "Ảnh nền slideshow")
                info["uses"].add(name)
                info["names"].add(clip["name"])
                if current:
                    info["projects"].add(key)
        if current:
            self.projects.append(dict(key=key, name=title, tracks=len(doc["tracks"]), refs=sorted(ids)))

    def read_drafts(self, progress):
        paths = sorted(self.drafts.iterdir())
        progress.phase("Đang đọc nháp và bản dự phòng", len(paths))
        for path in paths:
            progress.add(1)
            if path.suffix not in (".json", ".bak"):
                continue
            try:
                ensure(ID.fullmatch(path.stem) and not linked(path) and path.is_file()
                       and path.stat().st_size <= MAX_META)
                raw = path.read_bytes()
                doc = unpack(raw)
                backup = path.suffix == ".bak"
                self.document(doc, "backup" if backup else "draft", path.stem)
                self.counts["backups" if backup else "drafts"] += 1
            except BAD_RECORD:
                self.warn(path.name, "Không đọc được nháp. Kiểm tra tệp .triton hoặc bản sao lưu.")

    def metadata_marks(self):
        paths = [p for p in self.drafts.iterdir() if p.suffix in (".json", ".bak")]
        paths += [self.db, Path(str(self.db) + "-wal")]
        return {p.name: signature(p.lstat()) for p in paths if p.exists() or p.is_symlink()}

    def read_history(self, progress):
        progress.phase("Đang kiểm tra lịch sử và bản dựng", 1)
        if not self.db.exists() and not self.db.is_symlink():
            return
        try:
            ensure(not linked(self.db) and self.db.is_file() and self.db.stat().st_size > 0)
            with closing(sqlite3.connect(self.db.resolve().as_uri()+"?mode=ro", uri=True)) as db:
                db.execute("PRAGMA trusted_schema=OFF")
                db.execute("BEGIN")
                tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not tables <= COLUMNS.keys():
                    self.warn("Cơ sở dữ liệu", "Kho có dữ liệu của phiên bản khác.")
                if db.execute("PRAGMA quick_check").fetchone() != ("ok",) or db.execute(
                        "PRAGMA foreign_key_check").fetchone():
                    self.warn("Cơ sở dữ liệu", "Lịch sử không toàn vẹn. Kiểm tra bản sao lưu.")
                exports = {}
                if "exports" in tables:
                    for key, raw in db.execute("SELECT id,record FROM exports"):
                        progress.cancel()
                        try:
                            rec = json.loads(raw)
                            ensure(isinstance(rec["file"], str) and isinstance(rec["path"], str))
                            self.managed_links.add(Path(rec["path"]))
                            exports[key] = rec
                        except BAD_RECORD:
                            self.warn("Lượt xuất #" + str(key), "Không đọc được thông tin MP4.")
                if "snapshots" in tables:
                    for key, raw, digest in db.execute("SELECT export_id,data,digest FROM snapshots"):
                        progress.cancel()
                        try:
                            doc = verified_snapshot((raw, digest))
                            self.document(doc, "build", str(key))
                            self.counts["snapshots"] += 1
                            track = doc["tracks"][0]
                            ensure(all(track[k] == exports[key][k] for k in ("id", "song", "audio")))
                        except BAD_RECORD:
                            self.warn("Bản dựng #" + str(key), "Bản dựng bị lỗi hoặc khác lượt xuất.")
                if "release_videos" in tables:
                    for key, export, ref, raw in db.execute("SELECT id,export_id,digest,info FROM release_videos"):
                        progress.cancel()
                        try:
                            info = json.loads(raw)
                            ensure(HEX.fullmatch(ref) and isinstance(info["file"], str)
                                   and isinstance(info["path"], str) and isinstance(info.get("project", ""), str))
                            self.managed_links.add(Path(info["path"]))
                            self.videos.append((key, ref, raw, info))
                            exports.pop(export, None)
                        except BAD_RECORD:
                            self.warn("Video #" + str(key), "Thông tin liên kết MP4 bị lỗi.")
                for key, info in exports.items():
                    # Older exports lack an authoritative fingerprint. Never infer one from a basename.
                    self.videos.append((-key, "", "", info))
        except Cancelled:
            raise
        except BAD_RECORD + (sqlite3.Error,):
            self.warn("Lịch sử xuất", "Không đọc được cơ sở dữ liệu. Hãy kiểm tra bản sao lưu.")
        progress.add(1)

    def check_root(self):
        for path in (self.root, self.media.parent, self.media, self.drafts):
            folder(path)

    def scan(self, notify=None, stop=None):
        self.reset()
        progress = ScanProgress(notify, stop)
        self.check_root()
        self.marks = self.metadata_marks()
        self.read_drafts(progress)
        self.read_history(progress)
        archived = []
        movies_dir = self.root / "Videos"
        if movies_dir.exists() or movies_dir.is_symlink():
            try:
                folder(movies_dir)
                archived = sorted(p for p in movies_dir.iterdir()
                                  if p.suffix.lower() == ".mp4" and asset_ref(p.stem)
                                  and p not in self.managed_links)
            except BAD_RECORD:
                self.warn("Videos", "Không thể đọc thư mục MP4 phục hồi.", False)
        known = {p.name for p in self.media.iterdir() if asset_ref(p.name)}
        if self.quarantine.exists() or self.quarantine.is_symlink():
            try:
                folder(self.quarantine)
                for file in self.quarantine.iterdir():
                    if not linked(file) and file.is_file():
                        self.counts["recoveryBytes"] += file.stat().st_size
                        self.counts["recoveryCount"] += 1
            except BAD_RECORD:
                self.warn("Recovery", "Không đọc được khu vực giữ tệp hỏng.", False)
        files, by_ref = [], {}
        progress.phase("Đang đối chiếu âm thanh và hình ảnh", len(known | self.refs.keys()))
        for ref in sorted(known | self.refs.keys()):
            progress.cancel()
            info = self.refs.get(ref)
            path = self.media / ref
            status, size, mark, actual = inspect_path(path, ref, MAX_FILE, progress)
            if not info and status == "ok":
                status = "unknown" if self.uncertain else "unused"
            if info and status in ("missing", "changed"):
                self.targets[ref] = Target(ref, path, mark, actual)
            roles = " / ".join(sorted(info["roles"])) if info else "Tệp trong kho"
            names = sorted(info["names"]) if info else []
            row = dict(key=ref, digest=ref, kind=roles, name=names[0] if names else ref[:16],
                       names=names, uses=sorted(info["uses"]) if info else [], status=status, size=size,
                       repair=ref in self.targets, video=False)
            files.append(row)
            by_ref[ref] = row
            progress.add(1)
        for project in self.projects:
            refs = project["refs"]
            project.update(size=sum(by_ref[r]["size"] for r in refs),
                           shared=sum(by_ref[r]["size"] for r in refs if len(self.refs[r]["projects"]) > 1),
                           issues=sum(by_ref[r]["status"] != "ok" for r in refs))

        progress.phase("Đang đối chiếu video MP4", len(self.videos) + len(archived))
        movies, sizes, checked = [], {}, {}
        for key, ref, raw, info in self.videos:
            progress.cancel()
            token = "mp4:" + str(key)
            try:
                path = local_video(info["path"])
                if (path, ref) not in checked:
                    checked[path, ref] = inspect_path(path, ref, MAX_VIDEO, progress)
                status, size, mark, actual = checked[path, ref]
            except Cancelled:
                raise
            except BAD_RECORD:
                path, status, size, mark, actual = None, "unreadable", 0, None, None
            if mark:
                sizes[mark[:2] if mark[1] else path] = size
            if ref and status in ("missing", "detached", "changed"):
                self.targets[token] = Target(ref, path, mark, actual, key, raw)
            label = "Phát hành #" + str(key) if ref else "Lượt xuất #" + str(-key)
            project = info.get("project")
            uses = [label + (" · " + project if isinstance(project, str) and project else "")]
            movies.append(dict(key=token, digest=ref, kind="MP4", name=info["file"], names=[],
                               uses=uses, status=status, size=size, repair=token in self.targets, video=True))
            progress.add(1)
        for path in archived:
            status, size, mark, _ = inspect_path(path, path.stem, MAX_VIDEO, progress)
            if status == "ok":
                status = "unknown" if self.uncertain else "unused"
            if mark:
                sizes[mark[:2] if mark[1] else path] = size
            movies.append(dict(key="saved:" + path.stem, digest=path.stem, kind="MP4 trong kho",
                               name=path.stem[:16] + ".mp4", names=[], uses=[], status=status,
                               size=size, repair=False, video=True))
            progress.add(1)
        if self.marks != self.metadata_marks():
            self.warn("Dữ liệu đã thay đổi", "Hãy quét lại trước khi dùng kết quả.")
            for row in files + movies:
                if row["status"] == "unused":
                    row["status"] = "unknown"
                row["repair"] = False
            self.targets.clear()
        self.counts.update(mediaBytes=sum(r["size"] for r in files), videoBytes=sum(sizes.values()),
                           unusedBytes=sum(r["size"] for r in files + movies if r["status"] == "unused"))
        self.projects.sort(key=lambda r: (-r["issues"], -r["size"], r["name"]))
        return dict(token=self.token, assets=files, videos=movies, projects=self.projects,
                    counts=self.counts, notes=self.notes, uncertain=self.uncertain)

    def candidates(self, base, progress, need_movies, need_media):
        folder(base)
        files = []
        skipped = []

        def error(_):
            skipped.append(1)

        for current, dirs, names in os.walk(base, onerror=error, followlinks=False):
            progress.cancel()
            directory = Path(current)
            safe = []
            for name in sorted(dirs):
                try:
                    child = directory / name
                    if not name.startswith(".") and not linked(child) and child != self.quarantine:
                        safe.append(name)
                except OSError:
                    error(None)
            dirs[:] = safe
            for name in sorted(names):
                progress.cancel()
                path = directory / name
                ext = path.suffix.lower()
                if (ext == ".mp4" and need_movies) or (ext != ".mp4" and need_media and
                                                       (ext in EXTENSIONS or asset_ref(name))):
                    files.append(path)
        return files, len(skipped)

    def preview(self, source, key=None, notify=None, stop=None):
        """Only user-chosen files enter the candidate set. An accepted match is not yet a write."""
        self.plan, self.proposals = None, {}
        progress = ScanProgress(notify, stop)
        progress.phase("Đang tìm tệp phù hợp", 1)
        ensure(self.targets and (key is None or key in self.targets), STALE)
        wanted = defaultdict(list)
        for item, target in self.targets.items():
            if key is None or key == item:
                wanted[bool(target.video), target.ref].append(item)
        source = Path(source).absolute()
        ensure(not str(source).startswith(("//", "\\\\")), INVALID)
        if key is None:
            files, skipped = self.candidates(source, progress, any(k[0] for k in wanted),
                                             any(not k[0] for k in wanted))
        else:
            files, skipped = [source], 0
        progress.phase("Đang đối chiếu với bản gốc", len(files))
        proposals, rows = {}, []
        for path in files:
            movie = path.suffix.lower() == ".mp4"
            try:
                digest, size, mark = read_file(path, MAX_VIDEO if movie else MAX_FILE, progress)
                for item in wanted.pop((movie, digest), []):
                    proposals[item] = (path, mark)
                    rows.append(dict(key=item, file=path.name if key else str(path.relative_to(source)), size=size))
            except Cancelled:
                raise
            except (ValueError, OSError):
                if key:
                    raise ValueError(INVALID) from None
                skipped += 1
            progress.add(1)
            if not wanted:
                break
        if key:
            ensure(rows, DIFFERENT)
        self.proposals = proposals
        self.plan = uuid4().hex
        return dict(plan=self.plan, matches=rows, skipped=skipped, requested=1 if key else len(self.targets))

    def preserve(self, target, progress):
        """Keep the damaged bytes separately. A replacement never removes the sole damaged copy."""
        self.quarantine.mkdir(exist_ok=True)
        folder(self.quarantine)
        saved = self.quarantine / (target.ref + "-" + uuid4().hex + ".bad")
        with saved.open("xb") as out:
            try:
                digest, _, mark = read_file(target.path, MAX_FILE, progress, out)
                ensure(mark == target.mark and digest == target.actual, STALE)
                out.flush()
                os.fsync(out.fileno())
            except Exception:
                out.close()
                saved.unlink(missing_ok=True)
                raise
        ensure(read_file(saved, MAX_FILE, progress)[0] == target.actual, STALE)
        return saved

    def restore_source(self, target, candidate, mark, progress):
        dest = target.path
        available(self.media, mark[2] + (target.mark[2] if target.mark else 0))
        with TemporaryDirectory(dir=self.media, prefix=".repair-") as temp:
            staged = Path(temp) / "verified"
            with staged.open("xb") as out:
                digest, _, current = read_file(candidate, MAX_FILE, progress, out)
                ensure(current == mark and digest == target.ref, STALE)
                out.flush()
                os.fsync(out.fileno())
            ensure(read_file(staged, MAX_FILE, progress)[0] == target.ref, DIFFERENT)
            self.check_root()
            if target.mark is None:
                # Unlike replace, neither operation clobbers a file that has since reappeared.
                if os.name == "nt":
                    staged.rename(dest)
                else:
                    os.link(staged, dest)
            else:
                self.preserve(target, progress)
                ensure(signature(dest.lstat()) == target.mark and not linked(dest), STALE)
                os.replace(staged, dest)

    def relink_video(self, target, candidate, mark, progress):
        digest, _, current = read_file(candidate, MAX_VIDEO, progress)
        ensure(digest == target.ref and current == mark and not linked(self.db), STALE)
        if target.path:
            if target.mark:
                ensure(signature(target.path.lstat()) == target.mark, STALE)
            else:
                ensure(not target.path.exists() and not target.path.is_symlink(), STALE)
        # Update only the verified release link. Preserve the original export, reviews and analytics.
        info = dict(json.loads(target.raw), path=str(candidate), file=candidate.name)
        with closing(sqlite3.connect(self.db.resolve().as_uri()+"?mode=rw", uri=True)) as db, db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN IMMEDIATE")
            ensure(signature(candidate.lstat()) == mark, STALE)
            result = db.execute("UPDATE release_videos SET info=? WHERE id=? AND digest=? AND info=?",
                                (json.dumps(info, ensure_ascii=False), target.video, target.ref, target.raw))
            ensure(result.rowcount == 1, STALE)

    def apply(self, plan, keys, notify=None):
        """A one-use confirmation. Report partial results explicitly, never roll back a good repair."""
        ensure(self.plan and self.plan == plan and type(keys) is list and keys and
               all(isinstance(k, str) and k in self.proposals for k in keys) and len(keys) == len(set(keys)),
               NO_PLAN)
        self.plan = None
        self.check_root()
        ensure(self.marks == self.metadata_marks(), STALE)
        progress = ScanProgress(notify)
        progress.phase("Đang kiểm tra lại và phục hồi", len(keys))
        done, errors = [], []
        for key in keys:
            target = self.targets[key]
            candidate, mark = self.proposals[key]
            try:
                self.check_root()
                if target.video:
                    self.relink_video(target, candidate, mark, progress)
                else:
                    self.restore_source(target, candidate, mark, progress)
                done.append(key)
            except (OSError, sqlite3.Error, ValueError) as exc:
                message = str(exc) if isinstance(exc, ValueError) else "Không ghi được hoặc tệp đích đã thay đổi."
                errors.append(dict(key=key, reason=message))
            progress.add(1)
        self.proposals.clear()
        return dict(done=done, errors=errors)
