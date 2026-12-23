"""Build only the runtime source ZIP. No staging directory or wildcard copies."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "README.md",
    "requirements.txt",
    "app-ui/config_manager.py",
    "app-ui/mainwindow_v13.1.py",
    "app-ui/ui_config.json",
    "app-ui/waveform_viewer_v13_1.py",
    "render_core/__init__.py",
    "render_core/exporter_v2.py",
    "render_core/frame_gen.py",
    "render_core/logger.py",
)


def build_zip(root: Path = ROOT) -> Path:
    root = root.resolve()
    for name in FILES:
        path = root / name
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing or redirected runtime file: {name}")

    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = dist / f"studio-2026_{stamp}_{uuid4().hex[:12]}.zip"
    with TemporaryDirectory(dir=dist) as temp:
        staged = Path(temp) / "build.zip"
        with ZipFile(staged, "x", compression=ZIP_DEFLATED) as archive:
            for name in FILES:
                archive.write(root / name, name)
        with ZipFile(staged) as archive:
            if archive.testzip() or archive.namelist() != list(FILES):
                raise ValueError("Invalid runtime archive")
        staged.rename(target)
    return target


if __name__ == "__main__":
    print(f"Created artifact: {build_zip().name}")
