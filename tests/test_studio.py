"""Exercise the desktop export path with silent PCM only."""
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.exporter import Cancelled, encode, validate


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder / "Kiểm tra có dấu.mp4"
        self.cfg = dict(res=0, mode=0, hz=44100, channels=2, fps=24,
                        samples=11025, rate=4, color="#fff6d6")
        self.stop = threading.Event()
        self.progress = []

    def perform(self):
        encode(self.folder, self.output, self.cfg, self.stop, self.progress.append)

    def prepare(self):
        (self.folder/"source.pcm").write_bytes(bytes(11025 * 4))
        (self.folder/"heights.bin").write_bytes(bytes([4]) * 154 * 6)
        Image.new("RGB", (1280,720), "#213134").save(self.folder/"poster.jpg")

    def test_validation_and_fractional_duration(self):
        self.assertEqual(validate(self.cfg), 6)
        self.assertEqual(validate(dict(self.cfg, samples=11026)), 7)
        for key, bad in (("res", -1), ("channels", 3), ("mode", 2), ("rate", 0),
                         ("hz", 0), ("fps", 120), ("color", "#oops"), ("samples", -1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate({**self.cfg, key: bad})

    def test_existing_destination_is_unchanged(self):
        self.output.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            self.perform()
        self.assertEqual(self.output.read_bytes(), b"keep")

    def test_incomplete_pcm_is_not_rendered(self):
        (self.folder/"source.pcm").write_bytes(b"")
        with self.assertRaises(ValueError):
            self.perform()
        self.assertFalse(self.output.exists())

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg unavailable")
    def test_cancellation_discards_staging_area(self):
        self.prepare()
        self.stop.set()
        with self.assertRaises(Cancelled):
            self.perform()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.folder.glob(".triton-*")))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg not installed")
    def test_waveform_stereo_and_unicode_destination(self):
        self.prepare()
        self.perform()
        self.assertGreater(self.output.stat().st_size, 0)
        self.assertEqual(self.progress, sorted(set(self.progress)))
        self.assertEqual(self.progress[-1], 100)
