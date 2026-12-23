"""Offline project safety, portability, and lifecycle checks."""
import copy
import hashlib
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.exporter import size_for
from studio.projects import CHUNK, FORMAT, Library, validate_project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.db = Library(self.root / "Dữ liệu")
        self.archive = self.root / "Dự án có dấu.triton"
        content = bytes(CHUNK) + b"end"
        self.db.put(content[:CHUNK], True, False)
        self.asset = self.db.put(content[CHUNK:], False, True)
        self.assertEqual(hashlib.sha256(content).hexdigest(), self.asset)
        a = dict(id="a"*32, song="1"*32, master=True, label="V1", title="Ngày mới",
                 filename="Bản thu thử.wav", artist="Thử", audio=self.asset, notes="",
                 settings=dict(theme=1, tint=2, mode=1, fps=30, amp=55, res=1, rate=6, aspect=2),
                 channels=[dict(rights=0, state=0, url=""), dict(rights=1, state=2, url="")])
        b = dict(copy.deepcopy(a), id="b"*32, master=False, label="V2")
        self.doc = dict(format=FORMAT, name="Hồ sơ thử", selected=b["id"], millis=310,
                        tracks=[a, b])

    def test_portable_copy_uses_one_original_without_source_folder(self):
        self.db.save(self.archive, self.doc)
        with ZipFile(self.archive) as z:
            self.assertEqual(len(z.namelist()), 2)
            self.assertEqual(z.read("media/" + self.asset), bytes(CHUNK) + b"end")
            self.assertNotIn(str(self.root), z.read("project.json").decode())
        self.db.path(self.asset).unlink()
        clean = Library(self.root / "Máy khác")
        self.assertEqual(clean.load(self.archive), self.doc)
        with self.assertRaises(ValueError):
            clean.read(self.asset, 0)
        clean.readable = {self.asset}
        self.assertEqual(clean.read(self.asset, CHUNK), b"end")

    def test_recovery_reads_fallback_if_latest_draft_is_broken(self):
        self.db.autosave(self.doc)
        self.db.autosave(dict(self.doc, name="Bản sau"))
        key = self.db.active
        (self.db.drafts / (key + ".json")).write_bytes(b"{")
        reopened = Library(self.db.root)
        reopened.collect()
        self.assertTrue(reopened.recent()[0]["backup"])
        self.assertEqual(reopened.snapshot(key)[0], self.doc)

    def test_failure_before_publish_keeps_previous_archive_and_draft(self):
        self.db.autosave(self.doc)
        self.db.save(self.archive, self.doc)
        old = self.archive.read_bytes()
        with patch("studio.projects.os.replace", side_effect=OSError("full")):
            with self.assertRaises(OSError):
                self.db.save(self.archive, dict(self.doc, name="Changed"))
            with self.assertRaises(OSError):
                self.db.autosave(dict(self.doc, name="Changed"))
        self.assertEqual(old, self.archive.read_bytes())
        self.assertEqual(self.db.snapshot(self.db.active)[0], self.doc)

    def test_archive_rejects_bad_content_before_replacing_any_asset(self):
        self.db.save(self.archive, self.doc)
        with ZipFile(self.archive) as z:
            meta = z.read("project.json")
        with ZipFile(self.archive, "w") as z:
            z.writestr("project.json", meta)
            z.writestr("media/" + self.asset, b"edited")
        with self.assertRaises(ValueError):
            self.db.load(self.archive)
        self.assertEqual(self.db.path(self.asset).stat().st_size, CHUNK + 3)

    def test_unexpected_member_rejected(self):
        self.db.save(self.archive, self.doc)
        with ZipFile(self.archive, "a") as z:
            z.writestr("../outside.txt", b"invalid")
        with self.assertRaises(ValueError):
            self.db.load(self.archive)
        self.assertFalse((self.root / "outside.txt").exists())

    def test_invalid_metadata_cannot_overwrite_or_publish(self):
        for key, value in [("master", True), ("id", "a"*32), ("audio", "../file"),
                           ("settings", {}), ("channels", []), ("title", "<"*800)]:
            doc = copy.deepcopy(self.doc)
            doc["tracks"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.db.autosave(doc)
        self.doc["tracks"][0]["channels"][0]["state"] = 3
        with self.assertRaises(ValueError):
            validate_project(self.doc)

    def test_recovery_keys_and_asset_ids_are_not_paths(self):
        for key in ("../other", "C:/abc", None, "."):
            with self.assertRaises(ValueError):
                self.db.snapshot(key)
            with self.assertRaises(ValueError):
                self.db.path(key)

    def test_delete_only_inactive_drafts_preserves_shared_assets(self):
        self.db.autosave(self.doc)
        other = Library(self.db.root)
        other.autosave(self.doc)
        with self.assertRaises(ValueError):
            other.discard(other.active)
        other.discard(self.db.active)
        other.collect()
        self.assertTrue(other.path(self.asset).exists())
        self.assertEqual(len(other.recent()), 1)

    def test_cancel_import_discards_partial_chunks(self):
        self.db.put(b"start", True, False)
        self.db.abort()
        self.assertEqual(list(self.db.assets.iterdir()), [self.db.path(self.asset)])

    def test_output_dimensions_cover_every_aspect_and_resolution(self):
        for res, (w, h) in enumerate(((1280,720),(1920,1080),(2560,1440),(3840,2160))):
            for aspect, size in enumerate(((w,h),(h,h*5//4),(h,w))):
                self.assertEqual(size_for(dict(res=res, aspect=aspect)), size)
        for aspect in (-1, 3, True, "portrait"):
            with self.assertRaises(ValueError):
                size_for(dict(res=0, aspect=aspect))
