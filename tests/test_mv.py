"""Timing and persistence invariants used by the packaged MV editor."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.mv import Compositor, History, camera, layer_names, validate_design


def design():
    def layout():
        return {key: dict(x=500, y=500, size=60, font=2, ink=0)
                for key in ("artist", "title", "caption")}
    return dict(layouts=[layout() for _ in range(3)], preset=1, motion=0, logo=0,
                cues=[[200, "Kiểm thử"], [700, ""]])


class LayoutTests(unittest.TestCase):
    def test_three_typography_layouts_are_independent(self):
        item = design()
        item["layouts"][2]["title"].update(size=106, x=600)
        validate_design(item)
        self.assertEqual(item["layouts"][0]["title"]["size"], 60)
        for key, bad in (("x", -1), ("y", 1010), ("font", 5), ("size", True), ("ink", 6)):
            item = design()
            item["layouts"][0]["title"][key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_design(item)

    def test_corrupt_or_ambiguous_caption_events_rejected(self):
        for cue in ([[30, "a"], [30, "b"]], [[400, "a"], [20, "b"]],
                    [[-1, "bad"]], [[10, 1]], [[0, "abc\nx"]], [[40, "x"*301]]):
            with self.subTest(cue=cue), self.assertRaises(ValueError):
                validate_design(dict(design(), cues=cue))

    def test_layer_names_derived_from_timing_only(self):
        cfg = dict(motion=2, logo=1, hasLogo=True, cues=[[200, True], [700, False]], top=0)
        self.assertEqual(layer_names({"mv":cfg}), {"type.png", "logo.png", "cue-0.png"})
        with self.assertRaises(ValueError):
            layer_names({"mv":dict(cfg, cues=[[100, "../path"]])})
        self.assertEqual(layer_names({}), set())

    def test_camera_eases_and_repeats_without_leaving_image(self):
        self.assertEqual(camera(0, 4), (1, .5))
        self.assertAlmostEqual(camera(1, 10)[0], 1.08)
        self.assertAlmostEqual(camera(2, 10)[0], 1.0)
        for mode in range(4):
            self.assertEqual(camera(mode, 0), camera(mode, 20))
            for i in range(41):
                z, x = camera(mode, i/2)
                self.assertTrue(1 <= z <= 1.10 and 0 <= x <= 1)


class FrameTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.size = (144, 81)
        Image.new("RGBA", self.size).save(self.root / "type.png")
        Image.new("RGBA", (144, 8), "white").save(self.root / "cue-0.png")
        self.cfg = dict(fps=30, mv=dict(motion=0, logo=0, hasLogo=False,
                                        cues=[[200, True], [700, False]], top=61))

    def test_onset_and_blank_use_presentation_time_at_multiple_rates(self):
        for fps in (24, 30, 60):
            renderer = Compositor(self.root, dict(self.cfg, fps=fps), self.size)
            for i in range(fps):
                frame = Image.new("RGB", self.size)
                renderer.overlay(frame, i)
                self.assertEqual(frame.getpixel((50, 63))[0] > 0, 200*fps <= i*1000 < 700*fps)
                self.assertEqual(frame.getpixel((50, 50))[0], 0)

    def test_logo_fades_without_scaling_foreground(self):
        mark = Image.new("RGBA", self.size)
        mark.putpixel((30, 20), (255, 255, 255, 255))
        mark.save(self.root / "logo.png")
        self.cfg["mv"].update(logo=2, hasLogo=True, motion=1)
        renderer = Compositor(self.root, self.cfg, self.size)
        for frame_no, expected in [(0,255), (90,140), (180,255)]:
            frame = renderer.background(Image.new("RGB", self.size), frame_no)
            renderer.overlay(frame, frame_no)
            self.assertEqual(frame.getpixel((30,20))[0], expected)

    def test_wrong_sized_png_fails_before_rendering(self):
        Image.new("RGBA", (4,8)).save(self.root / "type.png")
        with self.assertRaises(ValueError):
            Compositor(self.root, self.cfg, self.size)

    def test_local_history_reopens_newest_first_without_lyrics(self):
        history = History(self.root)
        record = dict(id="b"*32, song="a"*32, project="Dự án", audio="d"*64,
                      source="Nguồn.wav", version="V1", preset="Ballad")
        cfg = dict(self.cfg, record=record, aspect=0, rate=6, title="Thử",
                   samples=44100, hz=44100)
        for n in range(22):
            history.add(cfg, self.root / f"Đầu ra {n}.mp4", self.size)
        page = History(self.root).page(0)
        self.assertTrue(page["more"])
        self.assertEqual(page["rows"][0]["file"], "Đầu ra 21.mp4")
        self.assertEqual(len(history.page(20)["rows"]), 2)
        self.assertNotIn("cues", page["rows"][0])
        self.assertEqual(page["rows"][0]["captions"], 2)
        with self.assertRaises(ValueError):
            history.page(-1)
