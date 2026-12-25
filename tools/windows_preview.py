"""Offline desktop preview. File choices stay in native dialogs."""
import base64
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Event
import traceback
from uuid import uuid4

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))
RESTORE_TEST = sys.argv[1:] == ["--restore-test"]
TEMPLATE_TEST = sys.argv[1:] == ["--template-test"]
SMOKE = RESTORE_TEST or TEMPLATE_TEST or sys.argv[1:] == ["--self-test"]
# Share the S06 library and single-instance lock. Never run fixtures in that profile.
STATE = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share")) / (
    "TriTonStudioS18-test" if SMOKE else "TriTonStudioS06")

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
        os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")
        os.environ.setdefault("QT_QUICK_BACKEND", "software")
    else:
        # Use the same native display and graphics path as a normal Windows launch.
        os.environ["QT_LOGGING_RULES"] = "qt.webenginecontext.debug=true"

from PyQt5.QtCore import QLockFile, QObject, Qt, QThread, QTimer, QUrl, pyqtSignal, pyqtSlot, qInstallMessageHandler
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import QApplication, QFileDialog, QMessageBox
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage, QWebEngineSettings
from studio.projects import Library
from studio import backup, music_library, background
from studio.templates import Templates, validate_template
from studio.snapshots import capture, reopen
from studio.health import Health
from studio.exporter import Cancelled, encode, validate, size_for
from studio.mv import History, layer_names
from studio.releases import Planner, fingerprint
from studio.analytics import Analytics, dashboard
from studio.report import write_report


class Render(QThread):
    progress = pyqtSignal(int)

    def __init__(self, folder, output, config, media_root):
        super().__init__()
        self.args = (folder, output, config)
        self.media_root = media_root
        self.stop = Event()
        self.error = self.digest = ""
        self.stats = None

    def run(self):
        try:
            self.stats = encode(*self.args, self.stop, self.progress.emit, self.media_root)
            try:
                self.digest = fingerprint(self.args[1])
            except ValueError:
                pass  # Report missing history separately from the completed MP4.
        except Cancelled:
            self.error = "Đã hủy xuất video."
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class ProjectIO(QThread):
    progress = pyqtSignal(str, int)

    def __init__(self, task, cancellable=False):
        super().__init__()
        self.task, self.result, self.error = task, None, ""
        self.stop = Event() if cancellable else None

    def run(self):
        try:
            self.result = self.task(self.progress.emit, self.stop) if self.stop else self.task()
        except Exception as exc:
            self.error = str(exc) or "Không thể xử lý dự án."


def safe_label(title):
    label = "".join(c for c in title if c.isalnum() or c in " -_")[:64]
    return label.strip() or "TriTon"


class ProjectBridge(QObject):
    completed = pyqtSignal(str)
    backupProgress = pyqtSignal(str, int)
    backgroundReady = pyqtSignal(str)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.space = backup.Workspaces(STATE)
        self.db = Library(self.space.root / "Projects")
        self.job = self.pending = self.checked = self.health = None
        self.preview_job = None
        self.update_title()

    @pyqtSlot(str)
    def backgroundFrame(self, raw):
        # A separate, bounded worker; it never holds the project archive signal.
        key = ""
        try:
            if self.preview_job:
                raise ValueError("Đang đọc khung hình.")
            data = json.loads(raw)
            key = data["key"]
            seq = data["seq"]
            background.validate_sequence(seq)
            fps, index, aspect = data["fps"], data["index"], data["aspect"]
            if type(key) is not str or len(key)>300 or fps not in (24,30,60) or not background.integer(index,0,108000) or not background.integer(aspect,0,2):
                raise ValueError("Mốc xem trước không hợp lệ.")
            n, local, _ = background.schedule(seq,index,fps)
            clip = seq["clips"][n]
            path = self.db.path(clip["ref"])
            size = ((640,360),(360,450),(360,640))[aspect]
            def operation():
                result = background.make_preview(path,clip,local,fps,size,seq["shade"])
                return base64.b64encode(result).decode()
            self.preview_key = key
            self.preview_job = ProjectIO(operation)
            self.preview_job.finished.connect(self.preview_finished)
            self.preview_job.start()
        except Exception as exc:
            self.backgroundReady.emit(json.dumps(dict(key=key,error=str(exc))))

    def preview_finished(self):
        job, self.preview_job = self.preview_job, None
        job.deleteLater()
        self.backgroundReady.emit(json.dumps(dict(key=self.preview_key,error=job.error,
                                                  jpeg=job.result)))

    def update_title(self):
        suffix = " · Kho phục hồi " + self.space.key[:8] if self.space.key else ""
        self.window.setWindowTitle("TriTon Music Studio 2026 | Sprint 18" + suffix)

    @pyqtSlot()
    def cancelBackup(self):
        if self.job and self.job.stop:
            self.job.stop.set()

    def stage(self, doc, key=None):
        sizes = self.db.check_files(doc)
        self.pending = (key or uuid4().hex, set(sizes))
        self.db.readable = set(sizes)
        return dict(doc=doc, sizes=sizes)

    @pyqtSlot(str, str, result=str)
    def request(self, action, payload):
        try:
            if self.job:
                raise ValueError("Đang xử lý dự án.")
            data = json.loads(payload)
            return json.dumps({"value": self.run_request(action, data)}, allow_nan=False)
        except Exception as exc:
            return json.dumps({"error": str(exc) or "Không thể xử lý dữ liệu."})

    def run_request(self, action, data):
        if action.startswith("template"):
            library = Templates(STATE)
            if action == "templateList":
                return library.list()
            if action == "templateValidate":
                validate_template(data)
                return True
            if action == "templateSave":
                return library.add(data)
            if action == "templateDelete":
                if not SMOKE and QMessageBox.question(
                        self.window, "Xóa mẫu", "Xóa mẫu cá nhân? Dự án hiện có không thay đổi.",
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                    return None
                return library.remove(data)
            if action == "templateImport":
                path = str(STATE / "Mẫu QA.tritontemplate") if SMOKE else QFileDialog.getOpenFileName(
                    self.window, "Nhập mẫu MV", str(Path.home()), "TriTon Template (*.tritontemplate)")[0]
                return library.import_file(path) if path else None
            if action == "templateExport":
                validate_template(data)
                path = str(STATE / "Mẫu QA.tritontemplate") if SMOKE else QFileDialog.getSaveFileName(
                    self.window, "Xuất mẫu MV (tệp mới)", str(Path.home() / "Mẫu MV.tritontemplate"),
                    "TriTon Template (*.tritontemplate)")[0]
                if not path:
                    return False
                if not Path(path).suffix:
                    path += ".tritontemplate"
                return library.export_file(data, path)
            raise ValueError("Thao tác mẫu không hợp lệ.")
        if action == "healthFixture" and RESTORE_TEST and self.space.root == STATE:
            # Only the disposable --restore-test profile created by this process.
            doc, _ = self.db.snapshot(self.db.active)
            if doc["name"] != "Thư viện thử" or len(doc["tracks"]) != 4:
                raise ValueError("Unexpected self-test profile")
            source = STATE / "Ổ mới"
            source.mkdir()
            tracks = [self.db.path(r["audio"]) for r in doc["tracks"]]
            shutil.copyfile(tracks[0], source / "Khác.wav")
            tracks[1].rename(source / "Đổi tên.wav")
            data = tracks[2].read_bytes()
            (source / "Khôi phục.wav").write_bytes(data)
            tracks[2].write_bytes(b"?" + data[1:])
            self.db.put(b"unused fixture", True, True)
            movie = STATE / "Xuất.mp4"
            shutil.copyfile(next((STATE / "Restored").glob("*/Videos/*.mp4")), movie)
            Planner(STATE).add_file(movie)
            movie.rename(source / "Chuyển ổ.mp4")
            return True
        if action == "workspace":
            return self.space.listing()
        if action == "backupPassed" and SMOKE:
            (STATE / "passed.txt").write_text("MV + analytics + backup + clean restore + original", encoding="utf-8")
            def quit_when_ready():
                if self.preview_job:
                    QTimer.singleShot(100, quit_when_ready)
                else:
                    QApplication.instance().quit()
            QTimer.singleShot(150, quit_when_ready)
            return True
        if action == "releaseBoard":
            return Planner(self.space.root).board()
        if action == "releaseInfo":
            return Planner(self.space.root).details(data["key"], data["channel"], data.get("offset", 0))
        if action == "releaseCopy":
            if not isinstance(data, str) or not data or len(data) > 14000:
                raise ValueError("Chưa có nội dung phù hợp để sao chép.")
            QApplication.clipboard().setText(data)
            return True
        if action in ("history", "keptHistory"):
            return History(self.space.root).page(data, action == "keptHistory")
        if action == "forgetSnapshot":
            if not SMOKE and QMessageBox.question(
                    self.window, "Bỏ bản dựng", "Bỏ bản dựng đã lưu trên máy? Video MP4, lịch sử và "
                    "các dự án đã mở vẫn được giữ. Không thể hoàn tác.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
                return History(self.space.root).forget_snapshot(data)
            return False
        if action == "store":
            if len(data["data"]) > 525000:
                raise ValueError("Gói dữ liệu quá lớn.")
            return self.db.put(base64.b64decode(data["data"], validate=True),
                               data["first"], data["last"])
        if action == "chunk":
            return base64.b64encode(self.db.read(data["ref"], data["offset"])).decode()
        if action == "draft":
            self.db.autosave(data)
        elif action == "recent":
            return self.db.recent()
        elif action == "forget":
            if not SMOKE and QMessageBox.question(
                    self.window, "Xóa bản nháp", "Xóa bản nháp này trên máy? Tệp .triton đã lưu vẫn được giữ.",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
                self.db.discard(data)
        elif action == "musicOpen":
            return self.stage(music_library.locate(self.db, data), data["key"])
        elif action == "musicCommit":
            count = music_library.commit(self.db, data)
            self.pending = None
            self.db.readable.clear()
            return count
        elif action == "musicAbort":
            self.db.abort()
        elif action == "restore":
            doc, _ = self.db.snapshot(data)
            return self.stage(doc, data)
        elif action == "activate":
            if not self.pending:
                raise ValueError("Chưa có dự án để mở.")
            self.db.active = self.pending[0]
            self.pending = None
            self.db.readable.clear()
        elif action == "new":
            self.db.active = uuid4().hex
            self.pending = None
            self.db.readable.clear()
        elif action == "batch":
            path = str(STATE) if SMOKE else QFileDialog.getExistingDirectory(
                self.window, "Chọn thư mục xuất loạt", str(self.window.bridge.last_dir or Path.home()))
            self.window.bridge.batch_dir = Path(path) if path else None
            return bool(path)
        elif action == "endBatch":
            self.window.bridge.batch_dir = None
        else:
            raise ValueError("Thao tác không hợp lệ.")

    @pyqtSlot(str, str)
    def archive(self, action, payload):
        try:
            if self.job:
                raise ValueError("Đang xử lý dự án.")
            target = STATE / "Kiểm thử.triton"
            if action == "save":
                doc = json.loads(payload)
                if not SMOKE:
                    name, _ = QFileDialog.getSaveFileName(
                        self.window, "Lưu dự án", str(Path.home() / (safe_label(doc["name"]) + ".triton")),
                        "TriTon (*.triton)", options=QFileDialog.DontConfirmOverwrite)
                    if not name:
                        return self.completed.emit("{}")
                    target = Path(name if name.lower().endswith(".triton") else name + ".triton")
                    if target.exists() and QMessageBox.question(
                            self.window, "Lưu dự án", f"Thay thế dự án {target.name}?",
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                        return self.completed.emit("{}")
                def operation():
                    self.db.save(target, doc)
                    return {"name": target.name}
            elif action in ("healthScan", "healthPreview", "healthApply"):
                if self.window.bridge.worker or self.window.bridge.temp or self.db.upload:
                    raise ValueError("Đợi nhập hoặc xuất tệp hoàn tất trước khi kiểm tra kho.")
                data = json.loads(payload)
                if action == "healthScan":
                    self.health = Health(self.space.root)
                    operation = self.health.scan
                else:
                    health = self.health
                    if not health or health.root != self.space.root or data["token"] != health.token:
                        raise ValueError("Kho đã thay đổi. Hãy kiểm tra lại.")
                    if action == "healthPreview":
                        key = data.get("key")
                        if RESTORE_TEST:
                            source = STATE / "Ổ mới"
                            if key:
                                source = source / "Khác.wav"
                        else:
                            if key:
                                types = "Video (*.mp4)" if key.startswith("mp4:") else "Tất cả tệp (*)"
                                name, _ = QFileDialog.getOpenFileName(self.window, "Tìm tệp gốc", "", types)
                            else:
                                name = QFileDialog.getExistingDirectory(self.window, "Tìm trong thư mục và thư mục con")
                            if not name:
                                return self.completed.emit("{}")
                            source = Path(name)
                        def operation(notify, stop):
                            return health.preview(source, key, notify, stop)
                    else:
                        def operation(notify, stop):
                            return health.apply(data["plan"], data["keys"], notify)
            elif action == "backgroundInspect":
                data = json.loads(payload)
                ref, kind = data["ref"], data["kind"]
                path = self.db.path(ref)
                def operation():
                    if background.file_hash(path) != ref:
                        raise ValueError("Tệp nền đã thay đổi.")
                    info = background.inspect(path,kind)
                    if kind == "video":
                        clip=dict(kind="video",ref=ref,name="video",duration=info["duration"],**{"in":0,"out":info["duration"]})
                        background.make_preview(path,clip,0,30,(320,180),0)
                    return info
            elif action == "backgroundFixture" and SMOKE:
                def operation():
                    from PIL import Image
                    with tempfile.TemporaryDirectory() as tmp:
                        root = Path(tmp)
                        video = root/"fixture.mp4"
                        background.command_run(["ffmpeg","-nostdin","-v","error",
                            "-f","lavfi","-i","color=c=0x600018:s=320x180:r=30:d=0.3",
                            "-f","lavfi","-i","color=c=0x001860:s=320x180:r=30:d=0.5",
                            "-filter_complex","[0:v][1:v]concat=n=2:v=1:a=0",
                            "-an","-c:v","libx264","-pix_fmt","yuv420p","-threads","2",str(video)])
                        images=[]
                        for n,color in enumerate(("#604018","#185040")):
                            path=root/f"slide-{n}.png"
                            img=Image.new("RGB",(320,180),color)
                            if n==1:
                                img.paste("#087a19",(0,0,23,180))
                            img.save(path)
                            images.append(path)
                        rows=[]
                        for path in [video]+images:
                            raw=path.read_bytes()
                            ref=self.db.put(raw,True,True)
                            kind="video" if path==video else "image"
                            info=background.inspect(path,kind)
                            rows.append(dict(ref=ref,kind=kind,name=path.name,**info))
                        return rows
            elif action == "musicScan":
                def operation():
                    return music_library.scan(self.db)
            elif action in ("backupCreate", "backupInspect", "backupRestore", "workspaceSelect"):
                if self.window.bridge.worker or self.window.bridge.temp or self.db.upload:
                    raise ValueError("Đợi nhập hoặc xuất tệp hoàn tất trước khi đổi kho.")
                data = json.loads(payload)
                target = STATE.parent / ("Kiểm thử kho" + backup.EXT)
                if action == "workspaceSelect":
                    def operation():
                        return self.space.select(data["key"])
                elif action == "backupCreate":
                    if not SMOKE:
                        default = "TriTon-" + backup.stamp()[:16].replace(":", "-") + backup.EXT
                        name, _ = QFileDialog.getSaveFileName(
                            self.window, "Tạo bản sao toàn kho", str(Path.home() / default),
                            "TriTon Backup (*.tritonbak)", options=QFileDialog.DontConfirmOverwrite)
                        if not name:
                            return self.completed.emit("{}")
                        target = Path(name if name.lower().endswith(backup.EXT) else name + backup.EXT)
                    def operation(notify, stop):
                        return backup.create(self.space.root, target, data["videos"],
                                             data.get("prefs"), notify, stop)
                elif action == "backupInspect":
                    self.checked = None
                    if not SMOKE:
                        name, _ = QFileDialog.getOpenFileName(
                            self.window, "Kiểm tra bản sao", "", "TriTon Backup (*.tritonbak)")
                        if not name:
                            return self.completed.emit("{}")
                        target = Path(name)
                    self.checking = target
                    def operation(notify, stop):
                        return backup.inspect_backup(target, STATE, notify, stop)
                else:
                    if not self.checked or self.checked[1] != data["token"]:
                        raise ValueError("Hãy chọn và kiểm tra lại bản sao.")
                    source, token = self.checked
                    self.checked = None
                    def operation(notify, stop):
                        return backup.restore(source, STATE, token, notify, stop)
            elif action in ("stats", "saveViews", "saveGoal"):
                data = json.loads(payload)
                def operation():
                    analytics = Analytics(self.space.root)
                    if action == "saveViews":
                        analytics.save_views(data["entry"])
                    elif action == "saveGoal":
                        analytics.save_goal(data["entry"])
                    return dashboard(analytics.read(), **data.get("filters", {}))
            elif action == "exportStats":
                target = STATE / "Thống kê.xlsx"
                if not SMOKE:
                    name, _ = QFileDialog.getSaveFileName(
                        self.window, "Xuất toàn bộ thống kê", str(Path.home() / "TriTon.xlsx"),
                        "Excel (*.xlsx)", options=QFileDialog.DontConfirmOverwrite)
                    if not name:
                        return self.completed.emit("{}")
                    target = Path(name if name.lower().endswith(".xlsx") else name + ".xlsx")
                def operation():
                    return write_report(target, Analytics(self.space.root).read())
            elif action == "releaseSave":
                data = json.loads(payload)
                def operation():
                    return Planner(self.space.root).save(data["key"], data["channel"], data["revision"],
                                               data["data"], data["action"])
            elif action in ("releaseAdd", "releaseRelink"):
                data = json.loads(payload)
                name, _ = QFileDialog.getOpenFileName(
                    self.window, "Chọn video MP4 trên máy", "", "Video MP4 (*.mp4)")
                if not name:
                    return self.completed.emit("{}")
                def operation():
                    planner = Planner(self.space.root)
                    return planner.add_file(name) if action == "releaseAdd" else planner.relink(data["key"], name)
            elif action == "snapshot":
                key = json.loads(payload)
                def operation():
                    return reopen(History(self.space.root), key, self.db)
            elif action == "open":
                if not SMOKE:
                    name, _ = QFileDialog.getOpenFileName(self.window, "Mở dự án", "", "TriTon (*.triton)")
                    if not name:
                        return self.completed.emit("{}")
                    target = Path(name)
                def operation():
                    return self.db.load(target)
            else:
                raise ValueError("Thao tác không hợp lệ.")
            self.action = action
            cancellable = action in ("backupCreate", "backupInspect", "backupRestore",
                                     "healthScan", "healthPreview", "healthApply")
            self.job = ProjectIO(operation, cancellable)
            if cancellable:
                self.job.progress.connect(self.backupProgress)
            self.job.finished.connect(self.finished)
            self.job.start()
        except Exception as exc:
            self.completed.emit(json.dumps({"error": str(exc)}))

    def finished(self):
        job, self.job = self.job, None
        job.deleteLater()
        try:
            if job.error:
                raise ValueError(job.error)
            result = self.stage(job.result) if self.action in ("open", "snapshot") else job.result
            if self.action == "backupInspect":
                self.checked = (self.checking, result["token"])
            if self.action == "workspaceSelect":
                self.db, result = job.result
                self.pending = self.checked = self.health = None
                self.window.bridge.last_dir = self.window.bridge.batch_dir = None
                self.update_title()
            self.completed.emit(json.dumps({"value": result}))
        except Exception as exc:
            self.completed.emit(json.dumps({"error": str(exc)}))


class Bridge(QObject):
    progress = pyqtSignal(int)
    done = pyqtSignal(bool, str)
    historyError = pyqtSignal(str)
    renderStats = pyqtSignal(str)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.worker = self.temp = self.last_dir = self.batch_dir = None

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
            if cfg.get("batch"):
                if not self.batch_dir:
                    return "Chưa chọn thư mục xuất."
                stem = "TriTon-" + safe_label(cfg["title"]) + "-" + ("16x9", "4x5", "9x16")[cfg["aspect"]]
                dest = self.batch_dir / (stem + ".mp4")
                serial = 1
                while dest.exists():
                    serial += 1
                    dest = self.batch_dir / f"{stem}-{serial}.mp4"
            elif SMOKE:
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
            self.snapshot = capture(cfg, self.window.projects.db)
            cfg.pop("keep", None)
            self.temp = tempfile.TemporaryDirectory(prefix="triton-")
            self.folder = Path(self.temp.name)
            self.output, self.cfg = dest, cfg
            self.layers = layer_names(cfg)
            self.layer_bytes = 0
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

    @pyqtSlot(str, str, result=bool)
    def addLayer(self, name, content):
        if not self.temp or self.worker or name not in self.layers or len(content) > 16000000:
            return False
        try:
            raw = base64.b64decode(content, validate=True)
            if not raw or self.layer_bytes + len(raw) > 256 * 1024 * 1024:
                return False
            (self.folder / name).write_bytes(raw)
            self.layer_bytes += len(raw)
            self.layers.remove(name)
            return True
        except (OSError, ValueError):
            return False

    @pyqtSlot(result=bool)
    def finish(self):
        if self.worker or not self.temp or self.layers or any(self.remaining.values()):
            return False
        self.worker = Render(self.folder, self.output, self.cfg, self.window.projects.db.assets)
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
        error, digest = self.worker.error, self.worker.digest
        stats = self.worker.stats
        self.worker.deleteLater()
        self.worker = None
        self.clear()
        if not error:
            if stats:
                self.cfg["render"]=stats
                self.renderStats.emit(json.dumps(stats))
            self.last_dir = self.output.parent
            if "record" in self.cfg:
                try:
                    if not digest:
                        raise ValueError("Không đối chiếu được tệp MP4 sau khi xuất.")
                    History(self.window.projects.space.root).add(self.cfg, self.output, size_for(self.cfg), self.snapshot, digest)
                except Exception as exc:
                    self.historyError.emit(str(exc))
                    if SMOKE:
                        fail(str(exc))
                        return
        self.snapshot = None
        self.done.emit(not error, error or str(self.output))
        if SMOKE and not self.cfg.get("batch"):
            if error:
                fail(error)
            elif TEMPLATE_TEST:
                (STATE / "template-passed.txt").write_text("Template MP4 rendered", encoding="utf-8")
                QTimer.singleShot(250, QApplication.instance().quit)
            else:
                QTimer.singleShot(250, lambda: self.window.page().runJavaScript(
                    "testBackup().catch(e=>console.error(String(e)))"))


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
        self.resize(1366, 768)
        self.setMinimumSize(920, 620)
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.channel = QWebChannel(self)
        self.bridge = Bridge(self)
        self.projects = ProjectBridge(self)
        self.channel.registerObject("projects", self.projects)
        self.channel.registerObject("studio", self.bridge)
        self.ready_to_exit = self.checking_exit = False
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
            script = "testBackup(true)" if RESTORE_TEST else "testTemplateExport()" if TEMPLATE_TEST else "testStudio()"
            self.page().runJavaScript(script + ".catch(e=>console.error(String(e)))")

    def closeEvent(self, event):
        if self.ready_to_exit or SMOKE:
            return super().closeEvent(event)
        event.ignore()
        if self.projects.job or self.projects.preview_job or self.bridge.worker or self.bridge.temp:
            QMessageBox.information(self, "TriTon", "Hãy hủy hoặc chờ hoàn tất trước khi đóng.")
        elif not self.checking_exit:
            self.checking_exit = True
            self.setEnabled(False)
            self.page().runJavaScript(
                "typeof onExit === 'function' ? onExit() : null", self.check_exit)

    def check_exit(self, result):
        self.checking_exit = False
        self.setEnabled(True)
        if result == "stats":
            QMessageBox.information(self, "Thống kê", "Hãy lưu hoặc hoàn tác số liệu đang sửa trước khi thoát.")
            return
        if result == "release":
            QMessageBox.information(self, "Phát hành", "Hãy lưu hoặc đóng nội dung phát hành đang sửa trước khi thoát.")
            return
        if result == "busy":
            QMessageBox.information(self, "TriTon", "Hãy đợi thao tác hiện tại hoàn tất.")
            return
        try:
            if result:
                self.projects.db.autosave(json.loads(result))
        except Exception as exc:
            if QMessageBox.question(self, "Chưa lưu bản nháp",
                                    f"{exc}\nVẫn đóng và bỏ thay đổi chưa lưu?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        self.ready_to_exit = True
        self.close()


def main():
    STATE.mkdir(parents=True, exist_ok=not SMOKE)
    if SMOKE:
        qInstallMessageHandler(lambda typ, context, text: trace(text))
    trace("Initializing Qt")
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    QApplication.setAttribute(Qt.AA_UseSoftwareOpenGL)
    app = QApplication([sys.argv[0]])
    app.setApplicationName("TriTonStudioS18-test" if SMOKE else "TriTonStudioS06")
    lock = QLockFile(str(STATE / "studio.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock():
        if not SMOKE:
            QMessageBox.information(None, "TriTon", "Dự án đang được mở trong cửa sổ khác.")
        return 1
    trace("Creating browser")
    window = Studio()
    # S12 retains unreferenced media for review. Never discard it at startup.
    trace("Showing window")
    window.show()
    if SMOKE:
        QTimer.singleShot(140000, lambda: fail("Self-test did not complete within 140 seconds"))
    return app.exec_()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        if SMOKE:
            (STATE.parent / "triton-test-error.txt").write_text(traceback.format_exc(), encoding="utf-8")
        raise
