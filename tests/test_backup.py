"""An offline store is copied to another profile, without touching existing content."""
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
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.analytics import Analytics
from studio.backup import Workspaces, create, inspect_backup, restore
from studio.mv import History
from studio.projects import Library, CHUNK
from studio.releases import Planner, fingerprint, initial
from studio.snapshots import capture, reopen


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class BackupTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.first = self.base / "Kho gốc"
        self.second = self.base / "Máy khác"
        self.second.mkdir()
        self.lib = Library(self.first / "Projects")
        ref = self.lib.put(b"source", True, True)
        cover = self.lib.put(b"picture", True, True)
        self.audio = ref
        self.extra = self.lib.put(b"unrelated", True, True)
        self.prefs = dict(theme=0, tint=2, mode=1, fps=30, amp=57, res=0, aspect=1, rate=6)
        record = dict(id="a"*32, song="b"*32, audio=ref, project="Bản thử", source="Mẫu.wav",
                      version="V1", preset="Ballad", artist="Kiểm thử")
        layers = {k: dict(x=500, y=500, font=1, size=50, ink=0) for k in ("title", "artist", "caption")}
        design = dict(preset=1, motion=0, logo=0, layouts=[layers]*3, cues=[])
        cfg = dict(self.prefs, record=record, title="Nắng", samples=100, hz=100,
                   mv=dict(cues=[], motion=0, logo=0, hasLogo=False),
                   keep=dict(artist="Kiểm thử", cover=cover, background=None, logo=None, design=design))
        raw = capture(cfg, self.lib)
        self.doc = json.loads(raw)
        self.lib.autosave(self.doc)
        self.lib.autosave(dict(self.doc, name="Hôm nay"))
        self.video = self.base / "Bản xuất.mp4"
        self.video.write_bytes(bytes(CHUNK)+b"fixture")
        self.history = History(self.first)
        self.history.add(cfg, self.video, (720, 900), raw, fingerprint(self.video))
        p = Planner(self.first)
        values = dict(initial(p.details(1, "youtube")["video"]), description="Nội dung",
                      evidence="Thông tin thử", rights=1, disclosure=1, schedule="2020-01-01T10:30")
        for i, action in enumerate(("review", "approve", "post")):
            if action == "post":
                values["url"] = "https://youtu.be/fixture"
            p.save(1, "youtube", i, values, action)
        stats = Analytics(self.first)
        stats.save_views(dict(url=values["url"], channel="youtube", revision=0,
                              posted="2020-01-01T10:30", views={"48h": 0, "7d": 24, "28d": None}))
        stats.save_goal(dict(channel="facebook", revision=0, baseline=50, current=60,
                             target=100, deadline="2028-12-01"))
        self.path = self.base / "Kho dự phòng.tritonbak"

    def pack(self, videos=True):
        return create(self.first, self.path, videos, self.prefs)

    def replace_members(self, mutate):
        # Model a broken writer with a valid ZIP and an updated index.
        with ZipFile(self.path) as z:
            info = json.loads(z.read("manifest.json"))
            files = {k: z.read(k) for k in info["entries"]}
        mutate(info, files)
        info["entries"] = {k: dict(size=len(v), digest=digest(v), modified=0) for k, v in files.items()}
        raw = json.dumps(info).encode()
        with ZipFile(self.path, "w") as z:
            for k, v in files.items():
                z.writestr(k, v)
            z.writestr("manifest.json", raw)
            z.comment = digest(raw).encode()

    def test_round_trip_to_new_machine_with_no_original_media(self):
        result = self.pack()
        self.assertEqual(inspect_backup(self.path, self.second), result)
        self.video.unlink()
        self.lib.path(self.audio).unlink()
        key = restore(self.path, self.second, result["token"])["key"]
        w = Workspaces(self.second)
        self.assertEqual(w.key, "")
        lib, meta = w.select(key)
        self.assertEqual(meta["preferences"], self.prefs)
        self.assertEqual(len(lib.recent()), 1)
        self.assertEqual(lib.snapshot(self.lib.active)[0]["name"], "Hôm nay")
        self.assertEqual(json.loads((lib.drafts/(self.lib.active+".bak")).read_bytes()), self.doc)
        self.assertEqual(reopen(History(w.root), 1, lib), self.doc)
        plan = Planner(w.root).details(1, "youtube")
        self.assertEqual([e["state"] for e in plan["events"]], ["posted", "approved", "review"])
        movie = Path(plan["video"]["path"])
        self.assertEqual(movie.parent, w.root/"Videos")
        self.assertEqual(fingerprint(movie), plan["video"]["digest"])
        self.assertEqual(str(movie), History(w.root).page(0)["rows"][0]["path"])
        stats = Analytics(w.root).read()
        self.assertEqual(stats["rows"][0]["views"], {"48h": 0, "7d": 24, "28d": None})
        self.assertEqual(stats["goals"]["facebook"]["progress"], .2)
        self.assertEqual(Workspaces(self.second).root, w.root)
        w.select("")
        self.assertEqual(Workspaces(self.second).root, self.second)

    def test_only_referenced_media_and_no_source_paths_or_temp_files(self):
        (self.first/"studio.lock").write_bytes(b"lock")
        (self.lib.assets/".import-1").write_bytes(b"unfinished")
        self.lib.active = "d"*32
        self.lib.autosave(self.doc)
        info = self.pack()
        self.assertEqual(info["counts"]["drafts"], 2)
        self.assertEqual(info["counts"]["media"], 2)
        with ZipFile(self.path) as z:
            self.assertNotIn("media/"+self.extra, z.namelist())
            self.assertNotIn(b"unfinished", self.path.read_bytes())
            self.assertNotIn(self.base.name.encode(), z.read("catalog.jsonl"))
            self.assertNotIn("studio.lock", z.namelist())

    def test_draft_only_library_does_not_need_a_database(self):
        root = self.base / "Nháp"
        lib = Library(root/"Projects")
        for ref in [self.audio, self.doc["tracks"][0]["cover"]]:
            lib.put(self.lib.path(ref).read_bytes(), True, True)
        lib.autosave(self.doc)
        result = create(root, self.path, False)
        self.assertFalse((root/"exports.sqlite3").exists())
        self.assertEqual(result["counts"]["exports"], 0)
        self.assertEqual(result["counts"]["drafts"], 1)

    def test_snapshot_only_and_duplicate_movie_references(self):
        self.lib.active = "f"*32
        self.lib.discard(next(self.lib.drafts.glob("*.json")).stem)
        with closing(self.history.connect()) as db, db:
            db.execute("INSERT INTO release_videos(export_id, digest, info) "
                       "SELECT NULL, digest, info FROM release_videos")
        result = self.pack()
        self.assertEqual(result["counts"]["drafts"], 0)
        self.assertEqual(result["counts"]["videos"], 1)
        self.assertEqual(result["counts"]["media"], 2)
        self.assertEqual(result["counts"]["release_videos"], 2)

    def test_missing_mp4_is_explicit_and_optional_then_can_be_relinked(self):
        original = self.video.read_bytes()
        self.video.unlink()
        with self.assertRaisesRegex(ValueError, "MP4"):
            self.pack()
        self.assertFalse(self.path.exists())
        result = self.pack(False)
        self.assertEqual(result["counts"]["videos"], 0)
        key = restore(self.path, self.second, result["token"])["key"]
        store = Workspaces(self.second)
        store.select(key)
        p = Planner(store.root)
        self.assertFalse(p.details(1, "youtube")["video"]["path"])
        self.assertEqual(p.details(1, "youtube")["revision"], 3)
        self.video.write_bytes(b"another")
        with self.assertRaises(ValueError):
            p.relink(1, self.video)
        self.video.write_bytes(original)
        self.assertEqual(p.relink(1, self.video), 1)

    def test_corruption_and_missing_files_prevent_publication(self):
        self.video.write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.pack()
        self.lib.path(self.audio).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.pack(False)
        self.lib.path(self.audio).unlink()
        with self.assertRaises(ValueError):
            self.pack(False)
        self.assertFalse(self.path.exists())
        self.assertFalse(list(self.base.glob(".backup-*")))

    def test_truncated_after_inspection_never_publishes_a_store(self):
        info = self.pack()
        self.path.write_bytes(self.path.read_bytes()[:-10])
        with self.assertRaises(ValueError):
            restore(self.path, self.second, info["token"])
        self.assertEqual(len(Workspaces(self.second).listing()["rows"]), 1)
        self.assertFalse(list((self.second/"Restored").iterdir()))

    def test_changed_manifest_requires_fresh_preview(self):
        info = self.pack()
        self.replace_members(lambda doc, files: doc.update(created="2022-02-02T12:00"))
        with self.assertRaisesRegex(ValueError, "đổi"):
            restore(self.path, self.second, info["token"])

    def test_rejects_extraneous_paths_unreferenced_files_and_new_versions(self):
        for key in ("../escaped", "drafts/../../escape.json", "media/"+"b"*64, "active-s08.txt"):
            self.pack()
            self.replace_members(lambda doc, files: files.update({key: b"unexpected"}))
            with self.assertRaises(ValueError):
                inspect_backup(self.path, self.second)
            self.path.unlink()
        self.pack()
        self.replace_members(lambda doc, files: doc.update(format="TriTonBackup/2"))
        with self.assertRaises(ValueError):
            inspect_backup(self.path, self.second)
        self.assertEqual(list(self.second.iterdir()), [])

    def test_missing_referenced_media_even_if_index_is_consistent(self):
        self.pack()
        self.replace_members(lambda doc, files: files.pop("media/"+self.audio))
        with self.assertRaises(ValueError):
            inspect_backup(self.path, self.second)

    def test_missing_log_or_snapshot_content_is_detected(self):
        def remove_approval(doc, files):
            rows = files["catalog.jsonl"].splitlines(True)
            files["catalog.jsonl"] = b"".join(r for r in rows if not r.startswith(b'["release_log",[1,"youtube",2,'))
        self.pack()
        self.replace_members(remove_approval)
        with self.assertRaises(ValueError):
            inspect_backup(self.path, self.second)
        self.path.unlink()
        with closing(self.history.connect()) as db, db:
            db.execute("UPDATE snapshots SET data=?", (b"broken",))
        with self.assertRaises(ValueError):
            self.pack()
        self.assertFalse(self.path.exists())

    def test_second_restore_independent_and_original_preserved(self):
        info = self.pack()
        manager = Workspaces(self.first)
        original = self.history.page(0)
        first = restore(self.path, self.first, info["token"])["key"]
        second = restore(self.path, self.first, info["token"])["key"]
        self.assertNotEqual(first, second)
        self.assertEqual(len(manager.listing()["rows"]), 3)
        manager.select(first)
        History(manager.root).forget_snapshot(1)
        manager.select(second)
        self.assertTrue(History(manager.root).page(0)["rows"][0]["kept"])
        manager.select("")
        self.assertEqual(self.history.page(0), original)
        self.assertFalse(self.lib.snapshot(self.lib.active)[1].is_symlink())

    def test_cancel_or_io_error_leaves_no_partial_copy(self):
        stop = Event()
        def notify(label, pct):
            if pct and "ghi" in label:
                stop.set()
        with self.assertRaisesRegex(ValueError, "hủy"):
            create(self.first, self.path, notify=notify, stop=stop)
        self.assertFalse(self.path.exists())
        with patch("studio.backup.inspect_backup", side_effect=OSError("readback failed")):
            with self.assertRaises(OSError):
                self.pack()
        self.assertFalse(self.path.exists())
        self.assertFalse(list(self.base.glob(".backup-*")))

    def test_cancel_restore_and_storage_full_keep_previous_workspace(self):
        token = self.pack()["token"]
        stop = Event()
        def halt(label, value):
            if value > 0:
                stop.set()
        with self.assertRaisesRegex(ValueError, "hủy"):
            restore(self.path, self.second, token, halt, stop)
        with patch("studio.backup.shutil.disk_usage") as usage:
            usage.return_value.free = 0
            with self.assertRaisesRegex(ValueError, "dung lượng"):
                restore(self.path, self.second, token)
        self.assertEqual(list((self.second/"Restored").iterdir()), [])
        self.assertEqual(Workspaces(self.second).key, "")

    def test_do_not_replace_existing_destination(self):
        self.path.write_bytes(b"keep")
        with self.assertRaises(ValueError):
            self.pack()
        self.assertEqual(self.path.read_bytes(), b"keep")

    def test_invalid_selection_and_pointer_failure_do_not_switch(self):
        w = Workspaces(self.first)
        for k in ("..", "/tmp", "a"*33, None):
            with self.assertRaises(ValueError):
                w.select(k)
        token = self.pack()["token"]
        key = restore(self.path, self.first, token)["key"]
        with patch("studio.backup.atomic", side_effect=OSError("busy")):
            with self.assertRaises(OSError):
                w.select(key)
        self.assertEqual(w.root, self.first)
        w.pointer.write_text("../not-a-store", encoding="ascii")
        new = Workspaces(self.first)
        self.assertTrue(new.warning)
        self.assertEqual(new.root, self.first)

    def test_wal_preserves_committed_records_only(self):
        with closing(sqlite3.connect(self.first/"exports.sqlite3")) as writer:
            writer.execute("PRAGMA journal_mode=WAL")
            writer.execute("UPDATE audience_goals SET current=75")
            writer.commit()
            writer.execute("UPDATE audience_goals SET current=99")
            token = self.pack()["token"]
            writer.rollback()
        key = restore(self.path, self.second, token)["key"]
        root, _ = Workspaces(self.second).resolve(key)
        self.assertEqual(Analytics(root).read()["goals"]["facebook"]["current"], 75)
