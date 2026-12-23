"""Open the packaged GUI and render a short silent fixture outside the checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch
import wave
from zipfile import ZipFile

from build_zip import FILES


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def exercise(root):
    os.chdir(root)
    sys.path[:0] = [str(root), str(root / "app-ui")]
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    ui = runpy.run_path(str(root / "app-ui/mainwindow_v13.1.py"))
    from PyQt5.QtCore import QEventLoop, QTimer
    from render_core import exporter_v2

    check(Path(exporter_v2.__file__).resolve().parent == root / "render_core",
          "Exporter came from outside the ZIP")
    app = ui["QApplication"]([])
    window = ui["MainWindow"]()
    window.show()
    app.processEvents()
    check(not window.audio_path and not window.btn_render.isEnabled(), "Bad empty state")
    check(window.reso.currentText() == "1080p", "Default resolution lost")
    window.view_mode.setCurrentText("Spectrum")

    def choose(path):
        with patch.object(ui["QFileDialog"], "getOpenFileName", return_value=(str(path), "")):
            window.pick_audio()
        app.processEvents()

    # One second of digital silence. No sample media is read from the repository.
    wav = root / "Thử im lặng.wav"
    with wave.open(str(wav), "wb") as stream:
        stream.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        stream.writeframes(bytes(44100 * 2))
    for ext in ("wav", "mp3", "flac"):
        path = wav.with_suffix("." + ext)
        if ext != "wav":
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), str(path)], check=True)
        choose(path)
        check(window.audio_path == str(path) and window.btn_render.isEnabled(),
              f"Cannot load {ext}: {window.log.toPlainText()}")
        check(window.viewer.mode == "Spectrum", "Preview mode lost")
    check(len(window.findChildren(ui["WaveformViewer"])) == 1, "Duplicate viewers")
    choose("")
    check(window.audio_path == str(path), "Cancel lost previous file")
    invalid = root / "bad.wav"
    invalid.write_bytes(b"broken")
    choose(invalid)
    check(not window.btn_render.isEnabled() and not window.audio_path, "Invalid input allowed")
    choose(wav)
    window.reso.setCurrentText("720p")
    window.view_mode.setCurrentText("Waveform")

    def run_render():
        window.start_render()
        loop = QEventLoop()
        window.worker.finished.connect(loop.quit)
        timer = QTimer()
        timer.setSingleShot(True)
        timer.timeout.connect(loop.quit)
        timer.start(90000)
        loop.exec_()
        app.processEvents()
        check(window.worker is None and window.btn_render.isEnabled(), "Render did not finish")
        return Path(window.output_path)

    output = run_render()
    check("Render done:" in window.log.toPlainText(), window.log.toPlainText())
    original = hashlib.sha256(output.read_bytes()).digest()
    with patch.object(exporter_v2.VideoClip, "write_videofile", side_effect=OSError("test failure")):
        failed = run_render()
    check("Render failed: test failure" in window.log.toPlainText(), "Missing error message")
    check(not failed.exists(), "Failed render left an output")
    retry = run_render()
    check(retry.is_file() and retry != output, "Retry did not create a new file")
    check(original == hashlib.sha256(output.read_bytes()).digest(), "Previous output changed")
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output),
    ]))
    streams = {s["codec_type"]: s for s in info["streams"]}
    video = streams["video"]
    check(video["codec_name"] == "h264" and streams["audio"]["codec_name"] == "aac",
          "Unexpected codecs")
    check((video["width"], video["height"], video["avg_frame_rate"]) == (1280, 720, "30/1"),
          "Unexpected video settings")
    check(abs(float(info["format"]["duration"]) - 1) <= 0.1, "Unexpected duration")
    window.close()
    reopened = ui["MainWindow"]()
    check(reopened.reso.currentText() == "720p", "Saved resolution lost")
    reopened.close()
    print("Verified packaged GUI, WAV/MP3/FLAC and 720p30 H.264/AAC with silence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--extracted", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.extracted:
        exercise(args.archive)
        sys.exit(0)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve() / "Studio Test"
        with ZipFile(args.archive) as archive:
            check(sorted(archive.namelist()) == sorted(FILES), "Unexpected ZIP manifest")
            archive.extractall(root)
        # A child process releases Qt, log handles and the working directory on Windows.
        subprocess.run([sys.executable, "-E", "-s", str(Path(__file__).resolve()),
                        "--extracted", str(root)], cwd=root, check=True, timeout=210)
