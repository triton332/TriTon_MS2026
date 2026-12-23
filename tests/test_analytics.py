"""Synthetic, local post history. No accounts, platform traffic, or real metrics."""
from contextlib import closing
from datetime import datetime
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from unittest.mock import patch
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.analytics import Analytics, VN, dashboard
from studio.releases import Planner, attach, fingerprint
from studio.report import write_report


def checkpoints(h=None, week=None, month=None):
    return {"48h": h, "7d": week, "28d": month}


class AnalyticsTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.planner = Planner(self.folder)
        self.store = Analytics(self.folder)
        self.goal = dict(channel="youtube", revision=0, baseline=125, current=150, target=225, deadline="2028-02-29")

    def publish(self, label="one", channel="youtube", kind="mv", song="a"*32, title="Nắng chiều", stop=False):
        path = self.folder / "Bản thử.mp4"
        path.write_bytes(b"placeholder")
        info = dict(title=title, song=song, size=[1280, 720], path=str(path), file=path.name, artist="Thử")
        with closing(self.planner.connect()) as db, db:
            key = attach(db, None, fingerprint(path), info)
        payload = dict(title=title, kind=kind, description="Riêng tư", evidence="Không chia sẻ",
                       rights=1, disclosure=2, hashtags="", genre="", schedule="2030-01-01T18:00", url="")
        self.planner.save(key, channel, 0, payload, "review")
        self.planner.save(key, channel, 1, payload, "approve")
        url = ("https://youtu.be/" if channel == "youtube" else "https://facebook.com/") + label
        if not stop:
            self.planner.save(key, channel, 2, dict(payload, url=url), "post")
        return dict(channel=channel, url=url, revision=0, posted="2020-01-02T19:30", views=checkpoints())

    def test_only_confirmed_links_allow_measurement(self):
        entry = self.publish(stop=True)
        self.assertEqual(self.store.read()["rows"], [])
        with self.assertRaises(ValueError):
            self.store.save_views(entry)
        self.assertEqual(dashboard(self.store.read())["stats"]["youtube"]["total"], None)

    def test_existing_s06_log_is_preserved_and_schedule_is_not_post_time(self):
        entry = self.publish()
        before = self.planner.details(1, "youtube")
        row = self.store.read()["rows"][0]
        self.assertEqual(row["posted"], before["saved"][:16])
        self.assertNotEqual(row["posted"], before["data"]["schedule"])
        self.store.save_views(dict(entry, views=checkpoints(0, None, 31)))
        self.assertEqual(before, Planner(self.folder).details(1, "youtube"))
        reopened = Analytics(self.folder).read()["rows"][0]
        self.assertEqual(reopened["views"], checkpoints(0, None, 31))
        self.assertEqual(reopened["due"]["28d"], "2020-01-30T19:30")

    def test_reopening_and_reconfirming_one_url_keeps_one_observation(self):
        entry = self.publish()
        self.store.save_views(dict(entry, views=checkpoints(0, 11)))
        p = self.planner.details(1, "youtube")["data"]
        p["title"] = "Tiêu đề mới"
        self.planner.save(1, "youtube", 3, p, "save")
        self.assertEqual(self.store.read()["rows"][0]["views"]["7d"], 11)
        self.planner.save(1, "youtube", 4, p, "approve")
        self.planner.save(1, "youtube", 5, p, "post")
        rows = self.store.read()["rows"]
        self.assertEqual([(r["title"], r["views"]["7d"]) for r in rows], [("Tiêu đề mới", 11)])
        self.publish("one")
        self.assertEqual(len(self.store.read()["rows"]), 1)
        self.publish("two")
        self.assertEqual(len(self.store.read()["rows"]), 2)

    def test_due_at_exact_age_in_vietnam(self):
        entry = self.publish()
        with patch("studio.analytics.datetime", wraps=datetime) as clock:
            for days, values in [(2, checkpoints(0)), (7, checkpoints(None, 20)), (28, checkpoints(None, None, 50))]:
                day = 2+days
                clock.now.return_value = datetime(2020, 1, day, 19, 29, tzinfo=VN)
                with self.assertRaises(ValueError):
                    self.store.save_views(dict(entry, views=values))
                clock.now.return_value = datetime(2020, 1, day, 19, 30, tzinfo=VN)
                self.store.save_views(dict(entry, views=values))
                entry["revision"] += 1

    def test_untrusted_counts_or_dates_never_replace_previous_snapshot(self):
        entry = self.publish()
        for v in [-1, 2.5, "3", True, 10**12]:
            with self.subTest(value=v), self.assertRaises(ValueError):
                self.store.save_views(dict(entry, views=checkpoints(v)))
        for stamp in ["2036-02-30T00:00", "9999-07-01T00:00", "2024-1-1T0:0", None, ""]:
            with self.subTest(date=stamp), self.assertRaises(ValueError):
                self.store.save_views(dict(entry, posted=stamp))
        for bad in [{"views": {}}, {"revision": True}, {"channel": "facebook"},
                    {"url": "https://youtu.be/absent"}, {"views": checkpoints(15, None, 12)}]:
            with self.subTest(update=bad), self.assertRaises(ValueError):
                self.store.save_views(dict(entry, **bad))
        self.assertEqual(self.store.read()["rows"][0]["revision"], 0)

    def test_clear_correct_and_reject_stale_write(self):
        entry = self.publish()
        self.store.save_views(dict(entry, views=checkpoints(8, 10)))
        with self.assertRaises(ValueError):
            self.store.save_views(entry)
        self.store.save_views(dict(entry, revision=1, views=checkpoints(0)))
        self.assertEqual(self.store.read()["rows"][0]["views"], checkpoints(0))

    def test_zero_in_mean_missing_excluded_and_scopes_do_not_mix(self):
        for url, channel, kind, count in [("zero", "youtube", "short", 0), ("later", "youtube", "short", None),
                                          ("yes", "youtube", "short", 12), ("mv", "youtube", "mv", 500),
                                          ("fb", "facebook", "short", 30)]:
            self.store.save_views(dict(self.publish(url, channel, kind), views=checkpoints(None, count, 999)))
        result = dashboard(self.store.read(), "short", "7d", "youtube")
        self.assertEqual(result["stats"]["youtube"], dict(count=3, measured=2, due=1, total=12, average=6))
        self.assertEqual(result["stats"]["facebook"]["total"], 30)
        self.assertEqual([r["total"] for r in result["posts"]], [12, 0])
        self.assertEqual(result["songs"][0]["count"], 2)
        self.assertEqual(result["songs"][0]["total"], 12)
        self.assertEqual(dashboard(self.store.read(), "short", "48h")["posts"], [])

    def test_song_ids_not_titles_fallback_or_imported_files(self):
        for i, (song, value) in enumerate([("x", 45), ("y", 50), ("x", 5), ("", 200)]):
            self.store.save_views(dict(self.publish(str(i), song=song), views=checkpoints(None, value)))
        result = dashboard(self.store.read())
        self.assertEqual([s["rank"] for s in result["songs"]], [1, 1])
        self.assertEqual([s["total"] for s in result["songs"]], [50, 50])
        self.assertEqual(len(result["posts"]), 4)

    def test_queue_prioritizes_the_oldest_missing_checkpoint_across_filters(self):
        first, second = self.publish(), self.publish("two", "facebook", "short")
        self.store.save_views(dict(first, views=checkpoints(0, 20)))
        self.store.save_views(dict(second, views=checkpoints(None, 25, 50)))
        queue = dashboard(self.store.read(), "mv", "7d", "youtube")["queue"]
        self.assertEqual(queue["filters"], dict(kind="short", window="48h", channel="facebook"))
        self.assertEqual(queue["count"], 2)
        self.store.save_views(dict(second, revision=1, views=checkpoints(0, 25, 50)))
        self.store.save_views(dict(first, revision=1, views=checkpoints(0, 20, 30)))
        self.assertIsNone(dashboard(self.store.read())["queue"])

    def test_goals_persist_and_progress_is_relative_to_baseline(self):
        self.store.save_goal(self.goal)
        self.store.save_goal(dict(self.goal, channel="facebook", current=110))
        goals = Analytics(self.folder).read()["goals"]
        self.assertEqual(goals["youtube"]["progress"], .25)
        self.assertEqual(goals["facebook"]["progress"], -.15)
        with self.assertRaises(ValueError):
            self.store.save_goal(self.goal)
        self.store.save_goal(dict(self.goal, revision=1, current=300))
        self.assertEqual(self.store.read()["goals"]["youtube"]["remaining"], 0)

    def test_goal_checks_dates_and_growth(self):
        for bad in [{"target": 125}, {"current": False}, {"baseline": None}, {"channel": "other"},
                    {"deadline": "2027-02-29"}, {"deadline": "2028-1-2"}]:
            with self.subTest(update=bad), self.assertRaises(ValueError):
                self.store.save_goal(dict(self.goal, **bad))
        self.assertEqual(self.store.read()["goals"], {})

    @skipUnless(find_spec("xlsxwriter"), "Install requirements-preview.txt to check Excel")
    def test_excel_snapshot_has_inert_titles_and_no_sensitive_fields(self):
        self.store.save_views(dict(self.publish(title="=1+1"), views=checkpoints(0, None, 200)))
        self.store.save_goal(self.goal)
        target = self.folder / "Báo cáo thử.xlsx"
        write_report(target, self.store.read())
        with ZipFile(target) as book:
            self.assertIsNone(book.testzip())
            text = book.read("xl/sharedStrings.xml").decode()
            self.assertIn("=1+1", text)
            for unwanted in ["Không chia sẻ", "Riêng tư", "https://", "Bản thử.mp4", str(self.folder)]:
                self.assertNotIn(unwanted, text)
            for i in range(1, 5):
                xml = ET.fromstring(book.read("xl/worksheets/sheet%d.xml" % i))
                self.assertIsNone(xml.find(".//{*}f"))
                self.assertIsNotNone(xml.find(".//{*}autoFilter"))
                cells = {x.get("r"): x.findtext("{*}v") for x in xml.findall(".//{*}c")}
                if i == 2:
                    self.assertEqual([cells[k] for k in ("G5", "H5", "I5")], ["0", None, "200"])
                if i == 4:
                    self.assertEqual(float(cells["G5"]), .25)

    @skipUnless(find_spec("xlsxwriter"), "Install requirements-preview.txt to check Excel")
    def test_no_overwrite_or_partial_report(self):
        target = self.folder / "Bản đã lưu.xlsx"
        target.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            write_report(target, self.store.read())
        self.assertEqual(target.read_bytes(), b"existing")
        broken = self.folder / "Lỗi.xlsx"
        with patch("studio.report.build", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                write_report(broken, self.store.read())
        self.assertFalse(broken.exists())
        self.assertFalse(list(self.folder.glob(".triton-*")))
