"""Offline publication plans and independent approval decisions per MP4."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from studio.mv import History
from studio.releases import Planner, attach, fingerprint, normalize_tags, valid_url


class PublicationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.db = Planner(self.root)
        self.video = self.root / "Bản nháp.mp4"
        self.video.write_bytes(b"fixture")
        meta = dict(title="Tên bài", path=str(self.video), file=self.video.name,
                    size=[1280, 720], artist="Nghệ sĩ")
        with closing(self.db.connect()) as conn, conn:
            self.a = attach(conn, None, fingerprint(self.video), meta)
            self.b = attach(conn, None, fingerprint(self.video), dict(meta, size=[720, 1280]))
        self.data = dict(title="Tên bài", genre="Ballad", kind="mv", description="Nội dung",
                         hashtags="#TiếngViệt #SángTạo", evidence="Mẫu kiểm thử", rights=1,
                         disclosure=2, schedule="2026-12-30T19:00", url="")

    def save(self, n=0, action="save", **update):
        return self.db.save(self.a, "youtube", n, dict(self.data, **update), action)

    def approve(self):
        self.save(0, "review")
        return self.save(1, "approve")

    def test_new_per_video_and_per_channel_plans(self):
        self.assertEqual(self.approve()["state"], "approved")
        facebook = self.db.details(self.a, "facebook")
        self.assertEqual(facebook["state"], "draft")
        self.assertEqual(facebook["data"]["rights"], 0)
        self.assertEqual(facebook["data"]["evidence"], "")
        self.assertEqual(self.db.details(self.b, "youtube")["revision"], 0)
        self.assertEqual(self.db.details(self.b, "youtube")["data"]["kind"], "short")

    def test_draft_survives_missing_fields_but_approval_requires_review(self):
        self.assertEqual(self.save(title="", rights=0, disclosure=0)["state"], "draft")
        with self.assertRaises(ValueError):
            self.save(1, "approve")
        with self.assertRaises(ValueError):
            self.save(1, "post", url="https://youtu.be/test")

    def test_gate_checks_before_approval(self):
        prev = 0
        for update in ({"rights": 0}, {"rights": 2}, {"disclosure": 0},
                       {"description": " "}, {"evidence": " "}):
            prev = self.save(prev, "review", **update)["revision"]
            with self.subTest(update=update), self.assertRaises(ValueError):
                self.save(prev, "approve", **update)
        self.assertEqual(self.db.details(self.a, "youtube")["state"], "review")

    def test_post_needs_approved_unchanged_content_and_valid_url(self):
        self.approve()
        for update in ({}, {"url": "https://www.facebook.com/test/post"},
                       {"url":"https://youtu.be/test", "title":"Mới"}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                self.save(2, "post", **update)
        saved = self.save(2, "post", url="https://youtu.be/test")
        self.assertEqual(saved["state"], "posted")
        revised = self.save(3, description="Bài sửa", url=saved["data"]["url"])
        self.assertEqual(revised["state"], "review")
        old = Planner(self.root).details(self.a, "youtube")["events"][1]
        self.assertEqual(old["state"], "posted")
        self.assertEqual(old["data"]["description"], self.data["description"])

    def test_reschedule_and_revocation_reset_approval(self):
        self.approve()
        revised = self.save(2, schedule="2026-12-31T23:00")
        self.assertEqual(revised["state"], "review")
        self.save(3, "approve", schedule="2026-12-31T23:00")
        self.assertEqual(self.save(4, rights=2)["state"], "review")

    def test_same_value_is_idempotent_stale_write_rejected(self):
        self.save()
        self.assertEqual(self.save(1)["revision"], 1)
        with self.assertRaises(ValueError):
            self.save(0, title="Ghi đè")
        self.assertEqual(self.db.details(self.a, "youtube")["data"]["title"], "Tên bài")

    def test_schedule_uses_local_wall_time_and_does_not_auto_post(self):
        self.save(0, "review", schedule="2024-02-29T21:30")
        self.save(1, "approve", schedule="2024-02-29T21:30")
        item = next(r for r in self.db.board()["rows"] if r["key"] == self.a)
        self.assertEqual(item["youtube"]["schedule"], "2024-02-29T21:30")
        self.assertEqual(item["youtube"]["state"], "approved")
        for invalid in ("2023-02-29T21:30", "2027-01-01T24:00", "2027-01-01T15:30Z", "2027-1-1T1:2"):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                self.save(2, schedule=invalid)

    def test_tampered_or_missing_media_cannot_be_approved_or_published(self):
        self.save(0, "review")
        self.video.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.save(1, "approve")
        with self.assertRaises(ValueError):
            self.db.relink(self.a, self.video)
        relocated = self.root / "Tên mới.mp4"
        relocated.write_bytes(b"fixture")
        self.db.relink(self.a, relocated)
        self.assertEqual(self.save(1, "approve")["video"]["path"], str(relocated))
        relocated.unlink()
        with self.assertRaises(ValueError):
            self.save(2, "post", url="https://youtu.be/test")
        self.assertEqual(len(self.db.details(self.a, "youtube")["events"]), 2)

    def test_tags_and_links(self):
        self.assertEqual(normalize_tags("BàiHát, #bàihát  #Cảm_Xúc #POP"), "#BàiHát #Cảm_Xúc #POP")
        with self.assertRaises(ValueError):
            normalize_tags("#Vui! #Dance")
        for link in ("https://youtube.com.evil.invalid/test", "https://youtube.com/",
                     "https://youtube.com@example.org/test", "http://youtu.be/test",
                     "https://[bad", "javascript:alert(1)"):
            self.assertFalse(valid_url(link, "youtube"))
        self.assertTrue(valid_url("https://www.facebook.com/share/r/test", "facebook"))

    def test_history_pages_and_unknown_fields(self):
        for i in range(12):
            self.save(i, description=str(i), state="posted")
        current = self.db.details(self.a, "youtube")
        self.assertTrue(current["more"])
        self.assertEqual(current["state"], "draft")
        self.assertNotIn("state", current["data"])
        self.assertEqual([r["revision"] for r in self.db.details(self.a, "youtube", 10)["events"]], [2, 1])
        for params in ((True,"youtube"), (self.a,"google"), (0,"facebook")):
            with self.assertRaises(ValueError):
                self.db.details(*params)

    def test_add_existing_file_deduplicates_the_same_path(self):
        video = self.root / "Khác.mp4"
        video.write_bytes(b"another fixture")
        with patch("studio.releases.subprocess.run") as probe:
            probe.return_value.stdout = json.dumps(dict(streams=[dict(width=720,height=900)],
                                                        format=dict(duration="3.000")))
            k = self.db.add_file(video)
            self.assertEqual(self.db.add_file(video), k)
            self.assertEqual(probe.call_count, 1)
            self.assertEqual(self.db.details(k, "youtube")["video"]["size"], [720,900])
            video.write_bytes(b"bad")
            probe.return_value.stdout = "{}"
            with self.assertRaises(ValueError):
                self.db.add_file(video)

    def test_export_and_plan_registration_are_atomic_without_snapshot(self):
        record = dict(id="a"*32, song="b"*32, audio="c"*64, project="Dự án",
                      source="Thử.wav", version="V1", preset="Ballad", artist="Tên")
        cfg = dict(record=record, aspect=0, rate=6, title="Tên bài", samples=10, hz=10,
                   fps=30, mv=dict(cues=[]))
        h = History(self.root)
        with self.assertRaises(ValueError):
            h.add(cfg, self.video, (1280,720), digest="bad")
        self.assertEqual(h.page(0)["rows"], [])
        h.add(cfg, self.video, (1280,720), digest=fingerprint(self.video))
        self.assertEqual(h.page(0)["rows"][0]["key"], self.db.board()["rows"][0]["exportId"])
