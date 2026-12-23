from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ToolTests(unittest.TestCase):
    def test_empty_suite_fails(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "tools").mkdir()
            (root / "tests").mkdir()
            script = root / "tools/run_tests.py"
            script.write_bytes((ROOT / "tools/run_tests.py").read_bytes())
            proc = subprocess.run([sys.executable, script], capture_output=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(b"No tests executed", proc.stderr)

    def test_audio_suffixes(self):
        check = runpy.run_path(str(ROOT / "audio-core/io_utils.py"))["is_audio_file"]
        for suffix in (".WAV", ".mp3", ".FlAc", ".ogg"):
            self.assertTrue(check(Path("Bản thu" + suffix)))
        for name in ("demo.wav.txt", "demo", "image.png"):
            self.assertFalse(check(Path(name)))
