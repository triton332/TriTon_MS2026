"""Exercise the real packaging command in a disposable checkout."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "README.md", "requirements.txt",
    "app-ui/mainwindow_v13.1.py", "app-ui/config_manager.py",
    "app-ui/ui_config.json", "app-ui/waveform_viewer_v13_1.py",
    "render_core/__init__.py", "render_core/exporter_v2.py",
    "render_core/frame_gen.py", "render_core/logger.py",
}


class PackagingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Dự án thử"
        for name in EXPECTED | {"tools/build_zip.py", "render-core/exporter.py"}:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def build(self, success=True):
        process = subprocess.run(
            [sys.executable, "tools/build_zip.py"], cwd=self.root,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if not success:
            self.assertNotEqual(process.returncode, 0)
            return
        self.assertEqual(process.returncode, 0, process.stderr)
        with ZipFile(max((self.root / "dist").glob("*.zip"), key=lambda p: p.stat().st_mtime_ns)) as z:
            self.assertIsNone(z.testzip())
            return z.namelist()

    def test_runtime_manifest(self):
        names = self.build()
        self.assertIn("render_core/exporter_v2.py", names)
        self.assertCountEqual(names, EXPECTED)

    def test_private_files_stay_out(self):
        for name in ("app-ui/user_config.json", "app-ui/assets/sample.wav",
                     "app-ui/__pycache__/test.pyc", "render_core/secret.txt",
                     "logs/render_log.txt", "app-ui/nhạc riêng.txt"):
            path = self.root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"private placeholder")
        self.assertCountEqual(self.build(), EXPECTED)

    def test_missing_exporter_cannot_produce_zip(self):
        (self.root / "render_core/exporter_v2.py").unlink()
        self.build(success=False)
        self.assertFalse(list((self.root / "dist").glob("*.zip")))

    def test_unrelated_workspace_and_previous_build_survive(self):
        sentinel = self.root / ".pack_tmp" / "keep.txt"
        sentinel.parent.mkdir()
        sentinel.write_bytes(b"keep")
        self.build()
        self.build()
        self.assertEqual(sentinel.read_bytes(), b"keep")
        self.assertEqual(len(list((self.root / "dist").glob("*.zip"))), 2)
