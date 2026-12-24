"""Cross-project matches, immutable publication links and atomic batch imports."""
from contextlib import closing
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.music_library import commit, locate, scan, title_key
from studio.mv import History
from studio.projects import FORMAT, Library
from studio.releases import attach


class MusicLibraryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "Kho có dấu"
        self.lib = Library(self.root / "Projects")
        self.a, self.b = [self.lib.put(x, True, True) for x in (b"one", b"two")]
        self.first = dict(id="a"*32, song="1"*32, audio=self.a, title="Đêm Mới", artist="An",
                          filename="Tệp có dấu.wav", master=True, label="V1", notes="",
                          settings=dict(theme=0, tint=1, mode=0, fps=30, amp=50, res=1, rate=6, aspect=0),
                          channels=[dict(rights=0, state=0, url="") for _ in range(2)])
        self.second = dict(deepcopy(self.first), id="b"*32, audio=self.b, label="V2", master=False)
        self.doc = dict(name="Bản hiện tại", format=FORMAT, tracks=[self.first],
                        selected=self.first["id"], millis=500)
        self.file = self.lib.drafts / (self.lib.active + ".json")

    def request(self):
        return dict(active=self.lib.active, append=True,
                    doc=dict(deepcopy(self.doc), tracks=deepcopy([self.first, self.second]),
                             selected=self.second["id"], millis=0))

    def test_empty_scan_no_database_or_files_created(self):
        self.assertEqual(scan(self.lib)["songs"], [])
        self.assertFalse((self.root / "exports.sqlite3").exists())
        self.assertEqual(list(self.lib.drafts.iterdir()), [])

    def test_folding_does_not_remove_numbers_or_punctuation(self):
        self.assertEqual(title_key(" ĐÊM   Mới  "), "dem moi")
        self.assertNotEqual(title_key("Đêm 1"), title_key("Đêm #1"))

    def test_multiple_locations_same_record_not_duplicate(self):
        self.lib.autosave(self.doc)
        other = Library(self.lib.root)
        other.autosave(dict(self.doc, name="Bản riêng", tracks=[dict(self.first, title="Tên khác")]))
        state = scan(self.lib)
        self.assertEqual(state["projects"], 2)
        song, = state["songs"]
        self.assertEqual(song["count"], 1)
        self.assertEqual([t["current"] for t in song["versions"]], [True, False])
        self.assertFalse(any(t["sameFile"] or t["sameTitle"] for t in song["versions"]))

    def test_independent_title_and_byte_matches_never_merge(self):
        second = dict(self.second, master=True, song="2"*32, title="dem  moi")
        third = dict(self.first, id="c"*32, song="3"*32, title="Tên khác")
        self.lib.autosave(dict(self.doc, tracks=[self.first, second, third]))
        a, b, c = [s["versions"][0] for s in scan(self.lib)["songs"]]
        self.assertTrue(a["sameFile"] and a["sameTitle"])
        self.assertTrue(b["sameTitle"] and not b["sameFile"])
        self.assertTrue(c["sameFile"] and not c["sameTitle"])

    def test_hidden_title_uses_source_stem_and_malformed_draft_is_counted(self):
        self.lib.autosave(dict(self.doc, tracks=[dict(self.first, title="")]))
        self.lib.autosave(self.doc)
        self.file.write_bytes(b"{")
        (self.lib.drafts / ("f"*32 + ".json")).write_text("{}", encoding="utf-8")
        state = scan(self.lib)
        self.assertEqual((state["skipped"], state["fallback"], state["projects"]), (1, 1, 1))
        self.assertEqual(state["songs"][0]["versions"][0]["title"], "Tệp có dấu")
        self.assertEqual(self.file.read_bytes(), b"{")

    def test_orphaned_history_and_latest_channel_state_no_private_data(self):
        record = dict(song=self.first["song"], id=self.first["id"], audio=self.a, project="Mùa cũ",
                      source="Thử.wav", file="Video.mp4", title="Mùa cũ", version="V1", aspect=2,
                      path="private_directory", created="2026-12-24T11:00:00+07:00")
        with closing(History(self.root).connect()) as db, db:
            db.execute("INSERT INTO exports VALUES(1,?)", (json.dumps(record),))
            db.execute("INSERT INTO snapshots VALUES(1,?,?)", (b"private_snapshot", "f"*64))
            key = attach(db, 1, "2"*64, dict(artist="An", path="private_directory"))
            imported = attach(db, None, "3"*64, dict(artist="An", title="Mùa cũ"))
            for video, chan, rev, phase in [(key, "youtube", 1, "review"), (key, "youtube", 2, "posted"),
                                             (key, "facebook", 1, "draft"), (imported, "facebook", 1, "posted")]:
                db.execute("INSERT INTO release_log VALUES(?,?,?,?,?,?)",
                           (video, chan, rev, phase, "now", '{"evidence":"private_notes"}'))
            db.execute("INSERT INTO exports VALUES(2,'{}')")
        state = scan(self.lib)
        self.assertEqual(state["skipped"], 1)
        song, = state["songs"]
        self.assertEqual(song["versions"], [])
        video, = song["videos"]
        self.assertTrue(video["kept"] and video["linked"])
        self.assertEqual(video["logs"]["youtube"], dict(revision=2, state="posted"))
        self.assertEqual(video["logs"]["facebook"]["state"], "draft")
        self.assertNotIn("private_", json.dumps(state))
        self.assertFalse(scan(Library(self.root / "Restored" / "copy" / "Projects"))["songs"])

    def test_broken_history_still_shows_drafts(self):
        self.lib.autosave(self.doc)
        (self.root / "exports.sqlite3").write_bytes(b"not a database"*40)
        state = scan(self.lib)
        self.assertTrue(state["historyWarning"])
        self.assertEqual(len(state["songs"]), 1)

    def test_open_exact_version_rechecks_id_and_digest(self):
        self.lib.autosave(self.request()["doc"])
        row = scan(self.lib)["songs"][0]["versions"][0]
        located = locate(self.lib, row)
        self.assertEqual(located["selected"], self.first["id"])
        self.assertEqual(self.lib.snapshot(self.lib.active)[0]["selected"], self.second["id"])
        for change in [dict(audio=self.b), dict(song="2"*32), dict(key="../")]:
            with self.assertRaises(ValueError):
                locate(self.lib, dict(row, **change))

    def test_append_keeps_original_and_single_backup(self):
        self.first.update(notes="Giấy tờ riêng", channels=[dict(rights=1, state=2, url="")]*2)
        self.lib.autosave(self.doc)
        before = self.file.read_bytes()
        self.assertEqual(commit(self.lib, self.request()), 1)
        self.assertEqual(self.file.with_suffix(".bak").read_bytes(), before)
        self.assertEqual(json.loads(self.file.read_bytes())["tracks"], [self.first, self.second])

    def test_stale_target_inherited_approval_and_duplicate_label_fail_closed(self):
        self.lib.autosave(self.doc)
        before = self.file.read_bytes()
        for which in ("active", "edit", "approval", "notes", "label", "master", "limit"):
            with self.subTest(which=which):
                req = self.request()
                prior, extra = req["doc"]["tracks"]
                if which == "active":
                    req["active"] = "0"*32
                if which == "edit":
                    prior["artist"] = "Edited"
                if which == "approval":
                    extra["channels"][0].update(rights=1, state=2)
                if which == "notes":
                    extra["notes"] = "old"
                if which == "label":
                    extra["label"] = "v1"
                if which == "master":
                    extra["master"] = True
                if which == "limit":
                    req["doc"]["tracks"].extend([extra]*63)
                with self.assertRaises(ValueError):
                    commit(self.lib, req)
                self.assertEqual(self.file.read_bytes(), before)

    def test_new_project_or_disk_failure_preserves_open_draft(self):
        self.lib.autosave(self.doc)
        active = self.lib.active
        before = self.file.read_bytes()
        req = dict(self.request(), append=False, doc=self.doc)
        with patch("studio.projects.atomic", side_effect=OSError("full")):
            with self.assertRaises(OSError):
                commit(self.lib, req)
        self.assertEqual(self.lib.active, active)
        self.assertEqual(len(self.lib.recent()), 1)
        self.assertEqual(commit(self.lib, req), 1)
        self.assertNotEqual(self.lib.active, active)
        self.assertEqual(len(self.lib.recent()), 2)
        self.assertEqual(self.file.read_bytes(), before)

    def test_missing_asset_rejects_entire_batch(self):
        self.lib.autosave(self.doc)
        before = self.file.read_bytes()
        self.lib.path(self.b).unlink()
        with self.assertRaises(OSError):
            commit(self.lib, self.request())
        self.assertEqual(self.file.read_bytes(), before)
        self.assertFalse(self.file.with_suffix(".bak").exists())
