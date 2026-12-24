"""Offline projects. Only opaque asset IDs cross the page-to-disk boundary."""
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from uuid import uuid4
from zipfile import ZIP_STORED, ZipFile

from .mv import validate_design
from .background import validate_sequence

CHUNK = 384 * 1024
MAX_FILE = 120 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_META = 8 * 1024 * 1024
FORMAT = "TriTon/1"
HEX = re.compile(r"[0-9a-f]{64}")
ID = re.compile(r"[0-9a-f]{32}")


def check(ok):
    if not ok:
        raise ValueError("Dự án không hợp lệ, thiếu dữ liệu hoặc vượt giới hạn.")


def interval(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def validate_project(doc):
    check(type(doc) is dict and doc.get("format") in (FORMAT, "TriTon/2", "TriTon/3", "TriTon/4", "TriTon/5", "TriTon/6"))
    check(isinstance(doc.get("name"), str) and 0 < len(doc["name"].strip()) <= 100)
    tracks = doc.get("tracks")
    check(type(tracks) is list and 1 <= len(tracks) <= 64)
    assets, versions, masters = set(), set(), {}
    for rec in tracks:
        check(type(rec) is dict)
        for key, limit in (("filename", 350), ("title", 350), ("artist", 100),
                           ("label", 80), ("notes", 1000)):
            check(type(rec.get(key)) is str and len(rec[key]) <= limit)
        for key in ("id", "song"):
            check(type(rec.get(key)) is str and ID.fullmatch(rec[key]))
        check(rec["id"] not in versions and type(rec.get("master")) is bool)
        versions.add(rec["id"])
        masters[rec["song"]] = masters.get(rec["song"], 0) + int(rec["master"])
        for key in ("audio", "background", "logo", "cover"):
            ref = rec.get(key)
            if ref is None and key != "audio":
                continue
            check(type(ref) is str and HEX.fullmatch(ref))
            assets.add(ref)
        cfg = rec.get("settings")
        check(type(cfg) is dict)
        for key, values in dict(theme=range(3), tint=range(5), mode=range(2),
                                fps=(24, 30, 60), amp=range(15, 101), res=range(4),
                                rate=(4, 6, 12), aspect=range(3)).items():
            check(type(cfg.get(key)) is int and cfg[key] in values)
        if doc["format"] in ("TriTon/2", "TriTon/3", "TriTon/4", "TriTon/5", "TriTon/6"):
            validate_design(rec.get("design"))
            if "typography" in rec["design"]:
                check(doc["format"] == "TriTon/6")
            if "visualizer" in rec["design"]:
                check(doc["format"] in ("TriTon/5", "TriTon/6"))
            if "animation" in rec["design"]:
                check(doc["format"] in ("TriTon/4", "TriTon/5", "TriTon/6"))
            if "sequence" in rec["design"]:
                check(doc["format"] in ("TriTon/3", "TriTon/4", "TriTon/5", "TriTon/6"))
                assets.update(validate_sequence(rec["design"]["sequence"]))
        else:
            check("design" not in rec)
        status = rec.get("channels")
        check(type(status) is list and len(status) == 2)
        for row in status:
            check(type(row) is dict and interval(row.get("rights"), 0, 2)
                  and interval(row.get("state"), 0, 3)
                  and (row["state"] < 2 or row["rights"] == 1)
                  and type(row.get("url")) is str and len(row["url"]) <= 500)
    check(all(count == 1 for count in masters.values()))
    check(doc.get("selected") in versions)
    check(interval(doc.get("millis"), 0, 1800000))
    return assets


def dump(doc):
    validate_project(doc)
    data = json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    check(len(data) <= MAX_META)
    return data


def unpack(data):
    check(len(data) <= MAX_META)
    doc = json.loads(data.decode("utf-8"))
    validate_project(doc)
    return doc


def atomic(path, write):
    """Write and flush a sibling, then replace. A failure leaves the last save intact."""
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".saving-") as tmp:
        stage = Path(tmp) / "draft"
        with stage.open("wb") as output:
            write(output)
            output.flush()
            os.fsync(output.fileno())
        os.replace(stage, path)


class Library:
    def __init__(self, root):
        self.root = Path(root)
        self.assets = self.root / "media"
        self.drafts = self.root / "drafts"
        for d in (self.assets, self.drafts):
            d.mkdir(parents=True, exist_ok=True)
        self.active = uuid4().hex
        self.upload = None
        self.readable = set()

    def path(self, ref):
        check(isinstance(ref, str) and HEX.fullmatch(ref))
        path = self.assets / ref
        check(not path.is_symlink())
        return path

    def put(self, data, first, last):
        if first:
            self.abort()
            self.upload = tempfile.NamedTemporaryFile(dir=self.assets, delete=False,
                                                      prefix=".import-")
            self.digest = hashlib.sha256()
        check(self.upload is not None)
        try:
            check(0 < len(data) <= CHUNK and self.upload.tell() + len(data) <= MAX_FILE)
            self.upload.write(data)
            self.digest.update(data)
            if not last:
                return ""
            ref = self.digest.hexdigest()
            self.upload.close()
            os.replace(self.upload.name, self.path(ref))
            self.upload = None
            return ref
        except Exception:
            self.abort()
            raise

    def abort(self):
        if self.upload:
            self.upload.close()
            Path(self.upload.name).unlink(missing_ok=True)
            self.upload = None

    def check_files(self, doc):
        sizes = {}
        for ref in validate_project(doc):
            size = self.path(ref).stat().st_size
            check(0 < size <= MAX_FILE)
            sizes[ref] = size
        check(sum(sizes.values()) <= MAX_TOTAL)
        return sizes

    def autosave(self, doc):
        data = dump(doc)
        self.check_files(doc)
        target = self.drafts / (self.active + ".json")
        if target.exists():
            old = target.read_bytes()
            if old == data:
                return
            try:
                unpack(old)
            except (ValueError, TypeError):
                pass
            else:
                atomic(target.with_suffix(".bak"), lambda f: f.write(old))
        atomic(target, lambda f: f.write(data))

    def snapshot(self, key):
        check(type(key) is str and ID.fullmatch(key))
        for ext in (".json", ".bak"):
            file = self.drafts / (key + ext)
            try:
                check(not file.is_symlink() and file.stat().st_size <= MAX_META)
                doc = unpack(file.read_bytes())
                self.check_files(doc)
                return doc, file
            except (OSError, ValueError, TypeError, RecursionError):
                continue
        raise ValueError("Không thể mở bản nháp hoặc bản dự phòng.")

    def recent(self):
        rows = []
        for path in self.drafts.glob("*.json"):
            try:
                doc, used = self.snapshot(path.stem)
                rows.append(dict(key=path.stem, name=doc["name"], count=len(doc["tracks"]),
                                 updated=int(used.stat().st_mtime * 1000),
                                 current=self.active == path.stem, backup=used.suffix == ".bak"))
            except ValueError:
                continue
        return sorted(rows, key=lambda row: row["updated"], reverse=True)

    def discard(self, key):
        check(type(key) is str and ID.fullmatch(key) and key != self.active)
        for ext in (".json", ".bak"):
            (self.drafts / (key + ext)).unlink(missing_ok=True)

    def collect(self, retained=()):
        """Run only at startup with the instance lock, before importing anything."""
        used = set(retained)
        for file in self.drafts.iterdir():
            if file.suffix in (".json", ".bak"):
                try:
                    check(file.stat().st_size <= MAX_META)
                    used.update(validate_project(unpack(file.read_bytes())))
                except (OSError, ValueError, TypeError, RecursionError):
                    return  # Leave media alone if any draft needs manual repair.
        for file in self.assets.iterdir():
            if (HEX.fullmatch(file.name) or file.name.startswith(".import-")) and file.name not in used:
                if file.is_file() and not file.is_symlink():
                    file.unlink(missing_ok=True)

    def save(self, target, doc):
        sizes = self.check_files(doc)
        data = dump(doc)

        def write(out):
            with ZipFile(out, "w", compression=ZIP_STORED) as z:
                z.writestr("project.json", data)
                for ref, size in sorted(sizes.items()):
                    digest = hashlib.sha256()
                    with self.path(ref).open("rb") as src, z.open("media/" + ref, "w") as dst:
                        for block in iter(lambda: src.read(CHUNK), b""):
                            digest.update(block)
                            dst.write(block)
                    check(digest.hexdigest() == ref and z.getinfo("media/" + ref).file_size == size)
        atomic(Path(target), write)

    def load(self, file):
        check(Path(file).stat().st_size <= MAX_TOTAL + 2 * MAX_META)
        with ZipFile(file) as z, tempfile.TemporaryDirectory(dir=self.root) as tmp:
            entries = z.infolist()
            check(1 < len(entries) <= 1025 and len(entries) == len(set(z.namelist())))
            check(all(e.compress_type == ZIP_STORED and not (e.flag_bits & 1)
                      and 0 < e.file_size == e.compress_size <= MAX_FILE for e in entries))
            check("project.json" in z.namelist() and z.getinfo("project.json").file_size <= MAX_META)
            doc = unpack(z.read("project.json"))
            refs = validate_project(doc)
            check(set(z.namelist()) == {"project.json"} | {"media/" + ref for ref in refs})
            check(sum(z.getinfo("media/" + ref).file_size for ref in refs) <= MAX_TOTAL)
            # Never use archive member names as paths.
            for ref in refs:
                with z.open("media/" + ref) as src, (Path(tmp) / ref).open("xb") as dst:
                    digest = hashlib.sha256()
                    for block in iter(lambda: src.read(CHUNK), b""):
                        digest.update(block)
                        dst.write(block)
                    check(digest.hexdigest() == ref)
            for ref in refs:
                os.replace(Path(tmp) / ref, self.path(ref))
        return doc

    def read(self, ref, offset):
        check(ref in self.readable and interval(offset, 0, MAX_FILE))
        with self.path(ref).open("rb") as f:
            f.seek(offset)
            return f.read(CHUNK)
