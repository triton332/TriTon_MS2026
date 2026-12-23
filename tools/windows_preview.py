"""Windows onedir entry point. Keep preferences and output outside the bundle."""
import os
import sys
from pathlib import Path
import shutil
import tempfile
import traceback
import wave


def launch(smoke):
    from PyQt5.QtWidgets import QApplication, QMessageBox

    if smoke:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication([sys.argv[0]])
    state = Path(os.environ["LOCALAPPDATA"]) / "TriTonStudioPreview"
    try:
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise RuntimeError("Cần FFmpeg và FFprobe trên PATH. Xem HUONG_DAN.txt.")
        os.environ["FFMPEG_BINARY"] = shutil.which("ffmpeg")
        state.mkdir(parents=True, exist_ok=True)
        os.chdir(state)
        import config_manager
        import studio_window as studio

        config_manager.CONFIG_PATH = state / "user_config.json"
        studio.ROOT = state
        window = studio.MainWindow()
        window.show()
        if not smoke:
            window.log.append(f"Output folder: {state / 'dist'}")
            return app.exec_()
        app.processEvents()
        if window.audio_path or window.btn_render.isEnabled():
            raise RuntimeError("Expected a blank project on launch")
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "fixture.wav"
            with wave.open(str(source), "wb") as wav:
                wav.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
                wav.writeframes(bytes(88200))
            window.viewer.load_audio(source)
            studio.render_waveform_video(source, folder / "smoke.mp4", width=1280, height=720, fps=30)
            shutil.copyfile(folder / "smoke.mp4", state / "smoke.mp4")
        window.close()
        return 0
    except Exception as exc:
        if smoke:
            (state.parent / "triton-test-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        else:
            QMessageBox.critical(None, "TriTon Studio", str(exc))
        return 1


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    sys.exit(launch(sys.argv[1:] == ["--self-test"]))
