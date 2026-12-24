"""Offline library backups, verified before publication and restored alongside the original."""
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import BadZipFile, ZipFile, ZIP_STORED

from .catalog import MAX_CATALOG, bind_videos, encode, export_catalog, import_catalog
from .projects import CHUNK, HEX, ID, Library, MAX_FILE, MAX_META, MAX_TOTAL, atomic, unpack, validate_project
from .releases import VN, ensure

FORMAT = "TriTonBackup/1"
EXT = ".tritonbak"
MAX_ITEMS = 100000
MAX_INDEX = 32 * 1024**2
MAX_VIDEO = 512 * 1024**3
CORRUPT = "Bản sao không hợp lệ hoặc bị hỏng. Hãy kiểm tra lại tệp."
MISSING = "Thiếu dữ liệu hoặc tệp đã thay đổi."
VIDEO_ERROR = "Chọn lại đúng tệp trong Phát hành hoặc bỏ chọn Kèm MP4 rồi sao lưu lại."


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stamp():
    return datetime.now(VN).isoformat(timespec="seconds")


def valid_prefs(prefs):
    if prefs is None:
        return
    bounds = dict(theme=range(3), tint=range(5), mode=range(2), fps=(24, 30, 60),
                  amp=range(15, 101), res=range(4), rate=(4, 6, 12), aspect=range(3))
    ensure(type(prefs) is dict and prefs.keys() == bounds.keys() and
           all(type(prefs[k]) is int and prefs[k] in seq for k, seq in bounds.items()),
           "Cấu hình mặc định không hợp lệ.")


class Progress:
    def __init__(self, notify=None, stop=None):
        self.notify, self.stop = notify, stop
        self.last = None

    def cancel(self):
        if self.stop and self.stop.is_set():
            raise ValueError("Đã hủy. Kho đang dùng được giữ nguyên.")

    def phase(self, label, total):
        self.label, self.total, self.done = label, total, 0
        self.add(0)

    def add(self, n):
        self.cancel()
        self.done += n
        status = (self.label, min(100, self.done * 100 // max(1, self.total)))
        if self.notify and self.last != status:
            self.notify(*status)
        self.last = status


def transfer(src, dst, limit, progress):
    size = 0
    digest = hashlib.sha256()
    for block in iter(lambda: src.read(CHUNK), b""):
        size += len(block)
        ensure(size <= limit, MISSING)
        progress.add(len(block))
        digest.update(block)
        if dst:
            dst.write(block)
    ensure(size == limit, MISSING)
    return digest.hexdigest()


def available(folder, size):
    ensure(shutil.disk_usage(folder).free >= size, "Không đủ dung lượng trống để hoàn tất thao tác.")


def draft_name(name):
    return name.startswith("drafts/") and name.endswith((".json", ".bak")) and bool(
        ID.fullmatch(name[7:].rsplit(".", 1)[0]))


def entry_limit(name):
    if name == "catalog.jsonl":
        return MAX_CATALOG
    if draft_name(name):
        return MAX_META
    if name.startswith("media/") and HEX.fullmatch(name[6:]):
        return MAX_FILE
    if name.startswith("videos/") and name.endswith(".mp4") and HEX.fullmatch(name[7:-4]):
        return MAX_VIDEO
    raise ValueError(CORRUPT)


def inventory(root, temp, videos, progress):
    catalog = temp / "catalog.jsonl"
    refs, movies = export_catalog(root, catalog, progress.cancel)
    files = {"catalog.jsonl": (catalog, None)}
    drafts = root / "Projects" / "drafts"
    assets = root / "Projects" / "media"
    ensure(not any(p.is_symlink() for p in (root / "Projects", drafts, assets)), MISSING)
    if drafts.exists():
        for p in sorted(drafts.iterdir()):
            progress.cancel()
            if p.suffix not in (".json", ".bak"):
                continue
            name = "drafts/" + p.name
            ensure(draft_name(name) and not p.is_symlink() and p.is_file() and
                   0 < p.stat().st_size <= MAX_META, "Không đọc được nháp " + p.name)
            raw = p.read_bytes()
            refs.update(validate_project(unpack(raw)))
            files[name] = (p, sha(raw))
    for ref in sorted(refs):
        files["media/"+ref] = (assets / ref, ref)
    if videos:
        for digest, candidates in movies.items():
            progress.cancel()
            for path, label in candidates:
                p = Path(path)
                if p.suffix.lower() == ".mp4" and p.is_absolute() and not p.is_symlink() and p.is_file():
                    files["videos/"+digest+".mp4"] = (p, digest)
                    break
            else:
                raise ValueError(f"Không đọc được MP4 {label}. {VIDEO_ERROR}")
    ensure(len(files) <= MAX_ITEMS, "Quá nhiều tệp trong kho.")
    return files


def write_archive(temp, root, path, videos, prefs, progress):
    valid_prefs(prefs)
    ensure(type(videos) is bool, CORRUPT)
    progress.phase("Đang kiểm kê kho", 1)
    files = inventory(root, temp, videos, progress)
    sizes = {}
    for name, (file, _) in files.items():
        ensure(not file.is_symlink() and file.is_file(), "Thiếu tệp nguồn " + file.name)
        size = file.stat().st_size
        ensure(0 < size <= entry_limit(name), "Tệp rỗng hoặc quá lớn · " + file.name)
        sizes[name] = size
    total = sum(sizes.values())
    available(temp, total)
    progress.phase("Đang ghi bản sao", total)
    entries = {}
    with path.open("xb") as handle:
        with ZipFile(handle, "w", compression=ZIP_STORED, allowZip64=True) as archive:
            for name, (file, expected) in files.items():
                before = file.stat()
                with file.open("rb") as stream, archive.open(name, "w", force_zip64=True) as out:
                    digest = transfer(stream, out, sizes[name], progress)
                after = file.stat()
                ensure(os.path.samestat(before, after) and before.st_mtime_ns == after.st_mtime_ns
                       and before.st_size == after.st_size, "Tệp đang thay đổi · " + file.name)
                if expected and digest != expected:
                    advice = VIDEO_ERROR if name.startswith("videos/") else "Kiểm tra lại tệp nguồn."
                    raise ValueError(f"Tệp đã thay đổi · {file.name}. {advice}")
                entries[name] = dict(size=sizes[name], digest=digest,
                                     modified=before.st_mtime_ns if draft_name(name) else 0)
            manifest = encode(dict(format=FORMAT, created=stamp(), videos=videos,
                                   preferences=prefs, entries=entries)).encode()
            ensure(len(manifest) <= MAX_INDEX, "Danh sách tệp quá lớn.")
            archive.writestr("manifest.json", manifest)
            archive.comment = sha(manifest).encode()
        handle.flush()
        os.fsync(handle.fileno())


def index(archive, token):
    items = archive.infolist()
    names = set(archive.namelist())
    ensure(2 <= len(items) <= MAX_ITEMS+1 and len(items) == len(names)
           and {"manifest.json", "catalog.jsonl"} <= names, CORRUPT)
    for item in items:
        ensure(not item.flag_bits & 1 and item.compress_type == ZIP_STORED and
               item.orig_filename == item.filename and 0 < item.file_size == item.compress_size, CORRUPT)
    ensure(archive.getinfo("manifest.json").file_size <= MAX_INDEX, CORRUPT)
    raw = archive.read("manifest.json")
    fingerprint = sha(raw)
    ensure(archive.comment == fingerprint.encode(), CORRUPT)
    ensure(not token or fingerprint == token, "Tệp đã đổi. Hãy kiểm tra lại bản sao.")
    info = json.loads(raw)
    ensure(info["format"] == FORMAT and type(info["videos"]) is bool, CORRUPT)
    valid_prefs(info["preferences"])
    datetime.fromisoformat(info["created"])
    entries = info["entries"]
    ensure(type(entries) is dict and names == set(entries) | {"manifest.json"}, CORRUPT)
    for name, e in entries.items():
        ensure(type(e["size"]) is int and archive.getinfo(name).file_size == e["size"] <= entry_limit(name)
               and HEX.fullmatch(e["digest"]) and type(e["modified"]) is int
               and 0 <= e["modified"] < 2**63, CORRUPT)
    return info, fingerprint


def unpack_entry(archive, name, entry, path, progress):
    with archive.open(name) as src:
        if path:
            with path.open("xb") as out:
                digest = transfer(src, out, entry["size"], progress)
        else:
            digest = transfer(src, None, entry["size"], progress)
    ensure(digest == entry["digest"], CORRUPT)
    return digest


def validate_documents(stage, entries, refs, progress):
    sizes = {name[6:]: item["size"] for name, item in entries.items() if name.startswith("media/")}
    ensure(refs <= sizes.keys(), "Thiếu nguồn của bản dựng đã giữ.")
    drafts = stage / "Projects" / "drafts"
    for file in drafts.iterdir():
        progress.cancel()
        used = validate_project(unpack(file.read_bytes()))
        ensure(used <= sizes.keys() and sum(sizes[r] for r in used) <= MAX_TOTAL, "Thiếu nguồn của bản nháp.")
        refs.update(used)
        if file.suffix == ".bak":
            ensure(file.with_suffix(".json").is_file(), "Thiếu bản nháp chính.")
    ensure(refs == sizes.keys(), "Danh sách tệp nguồn không khớp với dự án.")


def read_archive(file, stage, progress, destination=None, token=None):
    """Validate everything, even after a successful preview. Never extract arbitrary paths."""
    try:
        with ZipFile(file) as archive:
            info, fingerprint = index(archive, token)
            items = info["entries"]
            total = sum(e["size"] for e in items.values())
            progress.phase("Đang phục hồi" if destination else "Đang kiểm tra toàn bộ bản sao", total)
            workspace = sum(e["size"] for k, e in items.items() if draft_name(k))
            available(stage, items["catalog.jsonl"]["size"] * 2 + (total if destination else workspace))
            catalog = stage / "catalog.jsonl"
            unpack_entry(archive, "catalog.jsonl", items["catalog.jsonl"], catalog, progress)
            counts, refs, movies = import_catalog(catalog, stage, progress.cancel)
            catalog.unlink()
            lib = Library(stage / "Projects")
            movie_dir = stage / "Videos"
            if destination and info["videos"]:
                movie_dir.mkdir()
            included = set()
            for name, item in items.items():
                if name == "catalog.jsonl":
                    continue
                if draft_name(name):
                    path = lib.drafts / name[7:]
                    unpack_entry(archive, name, item, path, progress)
                    os.utime(path, ns=(item["modified"], item["modified"]))
                else:
                    video = name.startswith("videos/")
                    ref = name[7:-4] if video else name[6:]
                    path = movie_dir / (ref+".mp4") if video else lib.path(ref)
                    ensure(unpack_entry(archive, name, item, path if destination else None, progress) == ref, CORRUPT)
                    if video:
                        included.add(ref)
            validate_documents(stage, items, refs, progress)
            ensure(included == (movies if info["videos"] else set()), "Số MP4 trong bản sao không khớp.")
            if destination:
                bind_videos(stage, destination, info["videos"])
            counts.update(drafts=len(list(lib.drafts.glob("*.json"))), media=len(refs),
                          videos=len(included), linked=len(movies))
            ensure(any(counts.values()), "Kho chưa có dữ liệu để sao lưu.")
            progress.cancel()
            return dict(created=info["created"], size=Path(file).stat().st_size, counts=counts,
                        preferences=info["preferences"], token=fingerprint, name=Path(file).name)
    except (BadZipFile, UnicodeError, json.JSONDecodeError, KeyError, TypeError, IndexError,
            AttributeError, sqlite3.DatabaseError, OverflowError, RecursionError, EOFError) as exc:
        raise ValueError(CORRUPT) from exc


def inspect_backup(file, base, notify=None, stop=None, token=None):
    with TemporaryDirectory(dir=base, prefix=".check-") as tmp:
        return read_archive(file, Path(tmp), Progress(notify, stop), token=token)


def create(root, target, videos=True, prefs=None, notify=None, stop=None):
    root, target = Path(root), Path(target)
    ensure(target.suffix.lower() == EXT, "Chọn tên có đuôi " + EXT)
    ensure(not target.exists(), "Tệp đã tồn tại. Hãy chọn tên mới.")
    with TemporaryDirectory(dir=target.parent, prefix=".backup-") as tmp:
        temp = Path(tmp)
        path = temp / target.name
        write_archive(temp, root, path, videos, prefs, Progress(notify, stop))
        result = inspect_backup(path, root, notify, stop)
        if os.name == "nt":
            path.rename(target)
        else:
            os.link(path, target)
        return result


def restore(file, base, token, notify=None, stop=None):
    ensure(isinstance(token, str) and HEX.fullmatch(token), "Hãy kiểm tra bản sao trước.")
    parent = Path(base) / "Restored"
    ensure(not parent.is_symlink(), CORRUPT)
    parent.mkdir(exist_ok=True)
    key = uuid4().hex
    target = parent / key
    with TemporaryDirectory(dir=parent, prefix=".restoring-") as tmp:
        stage = Path(tmp) / "library"
        stage.mkdir()
        result = read_archive(file, stage, Progress(notify, stop), target, token)
        marker = dict(key=key, name=Path(file).stem[:90], restored=stamp(),
                      created=result["created"], preferences=result["preferences"])
        (stage / "library.json").write_text(encode(marker), encoding="utf-8")
        ensure(not target.exists(), "Kho đích đã tồn tại.")
        stage.rename(target)
    return dict(result, key=key)


class Workspaces:
    """Keep S06/S07 on the original store. Switch only after an explicit selection in S08."""
    def __init__(self, base):
        self.base = Path(base)
        self.pointer = self.base / "active-s08.txt"
        self.key, self.root, self.warning = "", self.base, ""
        if self.pointer.exists():
            try:
                ensure(not self.pointer.is_symlink() and self.pointer.stat().st_size <= 32, CORRUPT)
                key = self.pointer.read_text(encoding="ascii")
                self.root, _ = self.resolve(key)
                self.key = key
            except (OSError, TypeError, KeyError, ValueError):
                self.warning = "Không mở được kho đã chọn. Đang dùng kho gốc."

    def resolve(self, key):
        if key == "":
            return self.base, dict(key="", name="Kho gốc", restored="", preferences=None)
        ensure(isinstance(key, str) and ID.fullmatch(key), "Mã kho không hợp lệ.")
        root = self.base / "Restored" / key
        file = root / "library.json"
        ensure(not any(p.is_symlink() for p in (root.parent, root, file, root / "exports.sqlite3",
               root / "Projects", root / "Projects/media", root / "Projects/drafts")), CORRUPT)
        ensure(file.stat().st_size <= 8192 and (root / "exports.sqlite3").is_file() and
               (root / "Projects/media").is_dir() and (root / "Projects/drafts").is_dir(), CORRUPT)
        meta = json.loads(file.read_text(encoding="utf-8"))
        ensure(meta["key"] == key and type(meta["name"]) is str and type(meta["restored"]) is str, CORRUPT)
        valid_prefs(meta["preferences"])
        return root, meta

    def listing(self):
        copies = []
        parent = self.base / "Restored"
        if parent.is_dir() and not parent.is_symlink():
            for p in parent.iterdir():
                if ID.fullmatch(p.name):
                    try:
                        copies.append(self.resolve(p.name)[1])
                    except (OSError, ValueError, KeyError, TypeError):
                        continue
        copies.sort(key=lambda m: m["restored"], reverse=True)
        return dict(current=self.key, rows=[self.resolve("")[1], *copies], warning=self.warning)

    def select(self, key):
        root, meta = self.resolve(key)
        if key:
            with closing(sqlite3.connect((root/"exports.sqlite3").resolve().as_uri()+"?mode=ro", uri=True)) as db:
                ensure(db.execute("PRAGMA quick_check").fetchone() == ("ok",), CORRUPT)
        lib = Library(root / "Projects")
        atomic(self.pointer, lambda f: f.write(key.encode("ascii")))
        self.key, self.root, self.warning = key, root, ""
        return lib, meta
