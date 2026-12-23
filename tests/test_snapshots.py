"""Opt-in history must preserve only the assets to reproduce a chosen output."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.mv import History
from studio.projects import Library, unpack
from studio.snapshots import capture, retained_media, reopen


class SavedBuilds(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.lib = Library(self.root / "Projects")
        self.h = History(self.root)
        self.source = self.lib.put(b"original", True, True)
        self.pic = self.lib.put(b"associated", True, True)
        self.extra = self.lib.put(b"unrelated", True, True)
        layouts = [{k: dict(x=500, y=250, size=n, font=0, ink=2)
                    for k in ("artist", "title", "caption")} for n in (47, 75, 90)]
        self.cfg = dict(
            record=dict(id="c"*32, song="d"*32, project="Dự án 01", audio=self.source,
                        source="Thử.wav", version="V1", preset="Ballad"),
            theme=1, tint=2, mode=1, fps=30, amp=57, res=0, aspect=2, rate=6,
            samples=44100, hz=44100, title="Đêm tím",
            mv=dict(motion=3, logo=1, hasLogo=True, cues=[[130, True], [600, False]]),
            keep=dict(artist="Tên có dấu", cover=self.pic, logo=self.pic, background=None,
                      notes="private notes", channels=[dict(rights=1, state=2, url="private")],
                      design=dict(preset=1, motion=3, logo=1, layouts=layouts,
                                  cues=[[130, "Dấu mốc"], [600, ""]])))

    def add(self, cfg=None):
        cfg = cfg or self.cfg
        size = [(1280, 720), (720, 900), (720, 1280)][cfg["aspect"]]
        self.h.add(cfg, self.root / "Bản thử.mp4", size, capture(cfg, self.lib))

    def test_retention_is_explicit_and_old_records_still_list(self):
        self.add(dict(self.cfg, keep=None))
        self.assertFalse(self.h.page(0)["rows"][0]["kept"])
        self.assertEqual(retained_media(self.h), set())
        self.assertEqual(self.h.page(0, True)["rows"], [])
        with self.assertRaises(ValueError):
            reopen(self.h, 1, self.lib)

    def test_each_aspect_keeps_exact_settings_after_further_edits(self):
        for aspect in range(3):
            self.add(dict(self.cfg, aspect=aspect))
        self.cfg["keep"]["design"]["cues"].clear()
        self.cfg["title"] = "Other"
        again = History(self.root)
        for row in again.page(0)["rows"]:
            rec = reopen(again, row["key"], self.lib)["tracks"][0]
            self.assertEqual(rec["title"], "Đêm tím")
            self.assertEqual(rec["settings"]["aspect"], row["aspect"])
            self.assertEqual(rec["design"]["cues"][0], [130, "Dấu mốc"])
            self.assertNotIn("Dấu mốc", json.dumps(row, ensure_ascii=False))
            self.assertEqual(rec["channels"], [dict(rights=0, state=0, url="")]*2)
            self.assertEqual(rec["notes"], "")
            self.assertTrue(rec["master"])
            self.assertEqual(rec["logo"], self.pic)

    def test_collection_protects_shared_sources_until_last_release(self):
        self.add()
        self.add()
        self.assertTrue(self.h.forget_snapshot(1))
        self.assertFalse(self.h.forget_snapshot(1))
        self.lib.collect(retained_media(self.h))
        self.assertEqual({x.name for x in self.lib.assets.iterdir()}, {self.pic, self.source})
        self.assertEqual(len(self.h.page(0)["rows"]), 2)
        self.assertEqual([x["key"] for x in self.h.page(0, True)["rows"]], [2])
        self.h.forget_snapshot(2)
        self.lib.collect(retained_media(self.h))
        self.assertFalse(list(self.lib.assets.iterdir()))

    def test_forgetting_does_not_delete_open_draft_or_output(self):
        self.add()
        file = self.root / "Bản thử.mp4"
        file.write_bytes(b"placeholder")
        self.lib.autosave(unpack(self.h.snapshot(1)))
        self.h.forget_snapshot(1)
        self.lib.collect(retained_media(self.h))
        self.assertEqual(self.lib.path(self.pic).read_bytes(), b"associated")
        self.assertEqual(file.read_bytes(), b"placeholder")
        self.assertFalse(self.h.page(0)["rows"][0]["kept"])

    def test_missing_or_replaced_media_blocks_restore_before_switch(self):
        self.add()
        key = self.lib.active
        self.lib.path(self.pic).write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            reopen(self.h, 1, self.lib)
        self.lib.path(self.pic).unlink()
        with self.assertRaises(ValueError):
            reopen(self.h, 1, self.lib)
        self.assertEqual(key, self.lib.active)

    def test_corrupt_snapshot_blocks_restoration_and_startup_cleanup(self):
        self.add()
        with closing(sqlite3.connect(self.h.file)) as db, db:
            db.execute("UPDATE snapshots SET data=?", (b"bad data",))
        with self.assertRaises(ValueError):
            reopen(self.h, 1, self.lib)
        with self.assertRaises(ValueError):
            self.lib.collect(retained_media(self.h))
        self.assertTrue(self.lib.path(self.source).exists())

    def test_unmatched_timing_or_reference_rejected(self):
        with self.assertRaises(ValueError):
            capture(dict(self.cfg, mv=dict(self.cfg["mv"], cues=[])), self.lib)
        self.cfg["keep"]["cover"] = "../elsewhere"
        with self.assertRaises(ValueError):
            capture(self.cfg, self.lib)
        for bad in [True, 0, -1, "1"]:
            with self.assertRaises(ValueError):
                self.h.forget_snapshot(bad)

    def test_record_and_snapshot_transaction_rolls_back_together(self):
        self.add()
        with closing(sqlite3.connect(self.h.file)) as db, db:
            db.execute("CREATE TRIGGER fail BEFORE INSERT ON snapshots "
                       "BEGIN SELECT RAISE(ABORT,'test rollback'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.add()
        self.assertEqual(len(self.h.page(0)["rows"]), 1)
        self.assertEqual(len(list(self.h.snapshots())), 1)
