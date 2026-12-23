"""Offline PyQt preview. The web view can only submit data and request a save dialog."""
import base64
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Event
import traceback

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))
SMOKE = sys.argv[1:] == ["--self-test"]
STATE = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share")) / "TriTonStudioPreview"

if os.name == "nt" and getattr(sys, "frozen", False):
    # WebEngine's child process must find its own data in the relocated bundle.
    qt = ROOT / "PyQt5" / "Qt5"
    for key, path in {
        "QTWEBENGINEPROCESS_PATH": qt / "bin/QtWebEngineProcess.exe",
        "QTWEBENGINE_RESOURCES_PATH": qt / "resources",
        "QTWEBENGINE_LOCALES_PATH": qt / "translations/qtwebengine_locales",
    }.items():
        if path.exists():
            os.environ[key] = str(path)

if SMOKE:
    if os.name != "nt":
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    else:
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu --enable-logging --log-level=0"
        os.environ["CHROME_LOG_FILE"] = str(STATE.parent / "engine.log")
        os.environ["QT_LOGGING_RULES"] = "qt.webenginecontext.debug=true"
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
    os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PyQt5.QtCore import QObject, Qt, QThread, QTimer, QUrl, pyqtSignal, pyqtSlot, qInstallMessageHandler
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage, QWebEngineSettings
from studio.exporter import Cancelled, encode, validate


class Render(QThread):
    progress = pyqtSignal(int)

    def __init__(self, folder, output, config):
        super().__init__()
        self.args = (folder, output, config)
        self.stop = Event()
        self.error = ""

    def run(self):
        try:
            encode(*self.args, self.stop, self.progress.emit)
        except Cancelled:
            self.error = "Đã hủy xuất video."
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Bridge(QObject):
    progress = pyqtSignal(int)
    done = pyqtSignal(bool, str)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.worker = self.temp = self.last_dir = None

    def clear(self):
        if self.temp:
            self.temp.cleanup()
            self.temp = None

    @pyqtSlot(str, str, result=str)
    def begin(self, options, poster):
        if self.temp or self.worker:
            return "Đang xuất video khác."
        try:
            cfg = json.loads(options)
            frames = validate(cfg)
            if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
                return "Cần cài FFmpeg và FFprobe, sau đó mở lại TriTon Studio."
            if len(poster) > 12_000_000:
                return "Hình nền quá lớn."
            if SMOKE:
                dest = STATE / "smoke.mp4"
            else:
                label = "".join(c for c in cfg.get("title", "") if c.isalnum() or c in " -_")[:70]
                suggested = (self.last_dir or Path.home()) / f"{label.strip() or 'TriTon'}-video.mp4"
                name, _ = QFileDialog.getSaveFileName(
                    self.window, "Chọn tên video mới", str(suggested), "MP4 (*.mp4)",
                    options=QFileDialog.DontConfirmOverwrite)
                if not name:
                    return "Đã hủy chọn tệp."
                dest = Path(name)
                if dest.suffix.lower() != ".mp4":
                    dest = Path(name + ".mp4")
            if dest.exists():
                return "Tên tệp đã tồn tại. Vui lòng chọn tên mới."
            self.temp = tempfile.TemporaryDirectory(prefix="triton-")
            self.folder = Path(self.temp.name)
            self.output, self.cfg = dest, cfg
            self.remaining = {"source.pcm": cfg["samples"] * cfg["channels"] * 2,
                              "heights.bin": frames * 154}
            (self.folder / "poster.jpg").write_bytes(base64.b64decode(poster, validate=True))
            return ""
        except Exception as exc:
            self.clear()
            return str(exc)

    @pyqtSlot(str, str, result=bool)
    def appendData(self, key, chunk):
        if not self.temp or self.worker or key not in self.remaining or len(chunk) > 850000:
            return False
        try:
            data = base64.b64decode(chunk, validate=True)
            if not data or len(data) > self.remaining[key]:
                return False
            with (self.folder / key).open("ab") as handle:
                handle.write(data)
            self.remaining[key] -= len(data)
            return True
        except (OSError, ValueError):
            return False

    @pyqtSlot(result=bool)
    def finish(self):
        if self.worker or not self.temp or any(self.remaining.values()):
            return False
        self.worker = Render(self.folder, self.output, self.cfg)
        self.worker.progress.connect(self.progress.emit)
        self.worker.finished.connect(self.complete)
        self.worker.start()
        return True

    @pyqtSlot()
    def cancel(self):
        if self.worker:
            self.worker.stop.set()
        else:
            self.clear()

    @pyqtSlot()
    def showOutput(self):
        if self.last_dir and not SMOKE:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_dir)))

    def complete(self):
        error = self.worker.error
        self.worker.deleteLater()
        self.worker = None
        self.clear()
        if not error:
            self.last_dir = self.output.parent
        self.done.emit(not error, error or str(self.output))
        if SMOKE:
            if error:
                fail(error)
            else:
                (STATE / "passed.txt").write_text("Qt UI -> PCM + canvas -> FFmpeg -> ffprobe", encoding="utf-8")
                QTimer.singleShot(150, QApplication.instance().quit)


def trace(message):
    if SMOKE:
        with (STATE.parent / "triton-trace.log").open("a", encoding="utf-8") as log:
            print(message, file=log, flush=True)


def fail(message):
    (STATE.parent / "triton-test-error.txt").write_text(message, encoding="utf-8")
    QApplication.exit(1)


class LocalPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, kind, main):
        return main and url == QUrl.fromLocalFile(str(ROOT / "studio/index.html"))

    def javaScriptConsoleMessage(self, level, message, line, source):
        if SMOKE and level == self.ErrorMessageLevel:
            fail(f"{source} line {line}: {message}")


class Studio(QWebEngineView):
    def __init__(self):
        super().__init__()
        self.setPage(LocalPage(self))
        self.setWindowTitle("TriTon Music Studio 2026 | Sprint 02")
        self.resize(1366, 768)
        self.setMinimumSize(920, 620)
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.channel = QWebChannel(self)
        self.bridge = Bridge(self)
        self.channel.registerObject("studio", self.bridge)
        self.page().setWebChannel(self.channel)
        self.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, False)
        self.settings().setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        self.page().fullScreenRequested.connect(self.full_screen)
        self.loadFinished.connect(self.loaded)
        self.load(QUrl.fromLocalFile(str(ROOT / "studio/index.html")))

    def full_screen(self, request):
        request.accept()
        if request.toggleOn():
            self.showFullScreen()
        else:
            self.showNormal()

    def loaded(self, ok):
        trace(f"Page loaded {ok}")
        if not ok:
            if SMOKE:
                fail("Page failed to load")
            else:
                QMessageBox.critical(self, "TriTon", "Không thể tải giao diện.")
        elif SMOKE:
            self.page().runJavaScript("testStudio().catch(e=>console.error(String(e)))")

    def closeEvent(self, event):
        if self.bridge.worker or self.bridge.temp:
            event.ignore()
            QMessageBox.information(self, "TriTon", "Hãy hủy hoặc chờ xuất xong trước khi đóng.")
        else:
            super().closeEvent(event)


def main():
    STATE.mkdir(parents=True, exist_ok=True)
    if SMOKE:
        qInstallMessageHandler(lambda typ, context, text: trace(text))
    trace("Initializing Qt")
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("TriTonStudioPreview")
    trace("Creating browser")
    window = Studio()
    trace("Showing window")
    window.show()
    if SMOKE:
        QTimer.singleShot(110000, lambda: fail("No successful export within 110 seconds"))
    return app.exec_()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        if SMOKE:
            (STATE.parent / "triton-test-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
