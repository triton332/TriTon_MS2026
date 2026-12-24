"""Integrity checks and user-confirmed repair only inside one local library."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.health import Cancelled, Health
from studio.mv import History
from studio.projects import Library
from studio.releases import attach


class HealthTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Kho đã chọn"
        self.lib = Library(self.root / "Projects")
        self.moved = self.root.parent / "Ổ khác"
        self.moved.mkdir()
        self.source = self.lib.put(b"sound", True, True)
        self.pic = self.lib.put(b"cover", True, True)
        self.track = dict(id="a"*32, song="b"*32, audio=self.source, name="demo",
                          title="Bài có dấu", artist="Thử", filename="Mùa thu.wav", label="V1",
                          notes="private", master=True, cover=self.pic, logo=self.pic,
                          settings=dict(theme=0, tint=1, mode=0, fps=30, amp=50, res=0, rate=6, aspect=0),
                          channels=[dict(rights=0, state=0, url="")]*2)
        self.doc = dict(format="TriTon/1", name="Dự án 01", tracks=[self.track],
                        selected=self.track["id"], millis=0)
        self.lib.autosave(self.doc)
        self.file = self.lib.path(self.source)
        self.draft = self.lib.drafts / (self.lib.active + ".json")

    def scan(self):
        self.health = Health(self.root)
        self.result = self.health.scan()
        self.assets = {r["key"]: r for r in self.result["assets"]}

    def preview_one(self):
        self.candidate = self.moved / "Đổi tên.wav"
        self.file.rename(self.candidate)
        self.scan()
        return self.health.preview(self.candidate, self.source)["plan"]

    def test_count_shared_once_per_project_and_store_without_paths_or_notes(self):
        self.lib.autosave(dict(self.doc, name="Dự án đổi tên"))
        other = Library(self.lib.root)
        other.autosave(dict(self.doc, tracks=[dict(self.track, id="c"*32, logo=None, cover=None)],
                            selected="c"*32))
        self.scan()
        self.assertEqual([p["size"] for p in self.result["projects"]], [10, 5])
        self.assertEqual([p["shared"] for p in self.result["projects"]], [5, 5])
        self.assertEqual(self.result["counts"]["mediaBytes"], 10)
        self.assertEqual(len(self.assets[self.source]["uses"]), 3)
        self.assertNotIn("private", json.dumps(self.result))
        self.assertNotIn(str(self.root), json.dumps(self.result, ensure_ascii=False))
        self.assertFalse((self.root / "exports.sqlite3").exists())

    def test_previous_draft_protects_only_copy_and_unused_file_is_read_only(self):
        orphan = self.lib.put(b"unused", True, True)
        self.lib.autosave(dict(self.doc, tracks=[dict(self.track, cover=None, logo=None)]))
        self.scan()
        self.assertEqual(self.assets[self.pic]["status"], "ok")
        self.assertTrue(self.assets[self.pic]["uses"][0].startswith("Dự phòng"))
        self.assertEqual(self.assets[orphan]["status"], "unused")
        self.assertEqual(self.result["counts"]["unusedBytes"], 6)
        self.assertEqual(self.lib.path(orphan).read_bytes(), b"unused")

    def test_corrupt_document_blocks_false_orphans_even_with_backup(self):
        self.lib.autosave(dict(self.doc, name="Lần sửa 2"))
        self.draft.write_bytes(b"{")
        unknown = self.lib.put(b"not sure", True, True)
        self.scan()
        self.assertTrue(self.result["uncertain"])
        self.assertEqual(self.assets[unknown]["status"], "unknown")
        self.assertEqual(self.assets[self.pic]["status"], "ok")
        self.assertEqual(self.result["counts"]["unusedBytes"], 0)
        self.assertEqual(self.draft.read_bytes(), b"{")

    def test_unreadable_database_disables_unused_classification(self):
        (self.root / "exports.sqlite3").write_bytes(b"damaged database"*80)
        extra = self.lib.put(b"extra", True, True)
        self.scan()
        self.assertEqual(self.assets[extra]["status"], "unknown")
        self.assertEqual(self.assets[self.source]["status"], "ok")
        self.assertTrue(self.result["notes"])

    def test_held_snapshot_without_draft_remains_protected(self):
        layouts = [{k: dict(x=500, y=250, size=60, font=0, ink=2)
                    for k in ("artist", "title", "caption")} for _ in range(3)]
        track = dict(self.track, design=dict(preset=0, motion=0, logo=0, layouts=layouts, cues=[]))
        raw = json.dumps(dict(self.doc, format="TriTon/2", tracks=[track])).encode()
        record = dict(self.track, file="Cũ.mp4", path="")
        with closing(History(self.root).connect()) as db, db:
            db.execute("INSERT INTO exports VALUES(1,?)", (json.dumps(record),))
            db.execute("INSERT INTO snapshots VALUES(1,?,?)", (raw, hashlib.sha256(raw).hexdigest()))
        self.draft.unlink()
        self.scan()
        self.assertEqual(self.result["counts"]["snapshots"], 1)
        self.assertEqual(self.assets[self.source]["status"], "ok")
        self.assertFalse(self.result["videos"][0]["repair"])
        with closing(History(self.root).connect()) as db, db:
            db.execute("UPDATE snapshots SET digest='invalid'")
        self.scan()
        self.assertEqual(self.assets[self.source]["status"], "unknown")

    def test_detect_same_size_damage_and_preserve_before_replacement(self):
        self.file.write_bytes(b"other")
        before = self.draft.read_bytes()
        self.scan()
        self.assertEqual(self.assets[self.source]["status"], "changed")
        candidate = self.moved / "Tên mới.wav"
        candidate.write_bytes(b"sound")
        plan = self.health.preview(candidate, self.source)
        self.assertEqual(self.file.read_bytes(), b"other")
        self.assertFalse(self.health.quarantine.exists())
        result = self.health.apply(plan["plan"], [self.source])
        self.assertEqual(result, dict(done=[self.source], errors=[]))
        self.assertEqual(self.file.read_bytes(), b"sound")
        saved, = self.health.quarantine.glob("*.bad")
        self.assertEqual(saved.read_bytes(), b"other")
        self.assertEqual(self.draft.read_bytes(), before)
        self.assertTrue(candidate.exists())

    def test_wrong_file_same_name_cannot_be_used(self):
        self.file.unlink()
        self.scan()
        wrong = self.moved / "Mùa thu.wav"
        wrong.write_bytes(b"other")
        with self.assertRaises(ValueError):
            self.health.preview(wrong, self.source)
        self.assertFalse(self.file.exists())
        self.assertFalse(self.health.proposals)

    def test_folder_matches_renamed_files_and_only_commits_selected(self):
        sub = self.moved / "Thư mục con"
        sub.mkdir()
        self.file.rename(sub / "Khác.FLAC")
        self.lib.path(self.pic).rename(self.moved / "Ảnh.png")
        (self.moved / "Mùa thu.wav").write_bytes(b"other")
        self.scan()
        p = self.health.preview(self.moved)
        self.assertEqual(len(p["matches"]), 2)
        self.assertFalse(self.file.exists())
        self.assertEqual(self.health.apply(p["plan"], [self.pic])["done"], [self.pic])
        self.assertFalse(self.file.exists())
        self.assertEqual(self.lib.path(self.pic).read_bytes(), b"cover")
        with self.assertRaises(ValueError):
            self.health.apply(p["plan"], [self.source])

    def test_candidate_mutated_between_preview_and_confirmation(self):
        plan = self.preview_one()
        self.candidate.write_bytes(b"other")
        result = self.health.apply(plan, [self.source])
        self.assertTrue(result["errors"])
        self.assertFalse(self.file.exists())

    def test_reappearing_target_is_never_overwritten(self):
        plan = self.preview_one()
        self.file.write_bytes(b"newer")
        result = self.health.apply(plan, [self.source])
        self.assertFalse(result["done"])
        self.assertEqual(self.file.read_bytes(), b"newer")

    def test_reject_stale_plan_different_workspace_and_unknown_keys(self):
        plan = self.preview_one()
        other = Health(self.root.parent / "Autre")
        for session, keys in [(other, [self.source]), (self.health, ["../bad"]), (self.health, []),
                              (self.health, [self.source, self.source])]:
            with self.assertRaises(ValueError):
                session.apply(plan, keys)
        self.lib.autosave(dict(self.doc, name="Modified", tracks=[dict(self.track, audio=self.pic)]))
        with self.assertRaises(ValueError):
            self.health.apply(plan, [self.source])
        self.assertFalse(self.file.exists())

    def test_failure_to_keep_damaged_file_does_not_replace_it(self):
        self.file.write_bytes(b"other")
        self.scan()
        candidate = self.moved / "Đúng.wav"
        candidate.write_bytes(b"sound")
        plan = self.health.preview(candidate, self.source)
        with patch.object(self.health, "preserve", side_effect=OSError("full")):
            result = self.health.apply(plan["plan"], [self.source])
        self.assertTrue(result["errors"])
        self.assertEqual(self.file.read_bytes(), b"other")
        self.assertFalse(list(self.lib.assets.glob(".repair-*")))

    def test_cancel_scan_and_cancel_folder_search_do_not_write(self):
        stop = Event()
        stop.set()
        with self.assertRaises(Cancelled):
            Health(self.root).scan(stop=stop)
        old = self.preview_one()
        with self.assertRaises(Cancelled):
            self.health.preview(self.moved, stop=stop)
        with self.assertRaises(ValueError):
            self.health.apply(old, [self.source])
        self.assertFalse(self.file.exists())

    def test_video_link_keeps_release_log_and_original_video(self):
        old = self.root / "Cũ.mp4"
        old.write_bytes(b"wrong")
        movie = self.moved / "Mới.mp4"
        movie.write_bytes(b"video")
        ref = hashlib.sha256(movie.read_bytes()).hexdigest()
        with closing(History(self.root).connect()) as db, db:
            key = attach(db, None, ref, dict(file=old.name, path=str(old), project="Đêm"))
            db.execute("INSERT INTO release_log VALUES(?,?,?,?,?,?)", (key, "youtube", 1, "draft", "now", "{}"))
        self.scan()
        item, = self.result["videos"]
        self.assertEqual(item["status"], "changed")
        plan = self.health.preview(movie, item["key"])
        self.assertFalse(self.health.apply(plan["plan"], [item["key"]])["errors"])
        with closing(sqlite3.connect(self.health.db)) as db:
            self.assertEqual(Path(json.loads(db.execute("SELECT info FROM release_videos").fetchone()[0])["path"]), movie)
            self.assertEqual(db.execute("SELECT * FROM release_log").fetchone(), (key, "youtube", 1, "draft", "now", "{}"))
        self.assertEqual(old.read_bytes(), b"wrong")

    def test_duplicate_movie_paths_and_missing_link(self):
        movie = self.moved / "Mới.mp4"
        movie.write_bytes(b"video")
        ref = hashlib.sha256(movie.read_bytes()).hexdigest()
        with closing(History(self.root).connect()) as db, db:
            for path in [str(movie), str(movie), ""]:
                attach(db, None, ref, dict(file=movie.name, path=path))
        self.scan()
        self.assertEqual(self.result["counts"]["videoBytes"], 5)
        self.assertEqual(len(self.health.targets), 1)
        self.assertIn("detached", [v["status"] for v in self.result["videos"]])

    def test_managed_mp4_without_link_detected_but_external_movies_ignored(self):
        movies = self.root / "Videos"
        movies.mkdir()
        digest = hashlib.sha256(b"video").hexdigest()
        path = movies / (digest + ".mp4")
        path.write_bytes(b"video")
        (movies / "unrelated.mp4").write_bytes(b"external")
        (self.moved / "kept.mp4").write_bytes(b"external")
        self.scan()
        row, = self.result["videos"]
        self.assertEqual(row["status"], "unused")
        self.assertEqual(self.result["counts"]["unusedBytes"], 5)
        self.assertTrue(path.is_file())
        with closing(History(self.root).connect()) as db, db:
            attach(db, None, digest, dict(file="Test.mp4", path=str(path)))
        self.scan()
        row, = self.result["videos"]
        self.assertEqual(row["status"], "ok")
        self.assertEqual(self.result["counts"]["unusedBytes"], 0)

    def test_scan_replaces_prior_plan_and_counts(self):
        plan = self.preview_one()
        token = self.health.token
        self.candidate.rename(self.file)
        result = self.health.scan()
        self.assertNotEqual(token, result["token"])
        self.assertEqual(len(result["projects"]), 1)
        self.assertFalse(self.health.targets)
        with self.assertRaises(ValueError):
            self.health.apply(plan, [self.source])

    def test_partial_success_does_not_hide_failed_repair(self):
        self.file.rename(self.moved / "Bài.wav")
        pic = self.moved / "Hình.png"
        self.lib.path(self.pic).rename(pic)
        self.scan()
        plan = self.health.preview(self.moved)
        pic.unlink()
        result = self.health.apply(plan["plan"], [self.source, self.pic])
        self.assertEqual(result["done"], [self.source])
        self.assertEqual(result["errors"][0]["key"], self.pic)
        self.assertFalse(self.lib.path(self.pic).exists())
        self.assertEqual(self.file.read_bytes(), b"sound")
