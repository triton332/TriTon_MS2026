"""Check the three one-second videos made by the packaged self-test."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from zipfile import ZipFile

import numpy as np


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def verify(folder):
    files = list(folder.glob("*.mp4"))
    check(len(files) == 3, "Unexpected output count")
    db = sqlite3.connect((folder / "exports.sqlite3").as_uri() + "?mode=ro", uri=True)
    try:
        rows = [json.loads(row[0]) for row in db.execute("SELECT record FROM exports")]
    finally:
        db.close()
    check(len(rows) == 3 and {r["aspect"] for r in rows} == {0, 1, 2}, "History count")
    check({r["file"] for r in rows} == {path.name for path in files}, "History paths")
    check(len({r["id"] for r in rows}) == 1, "Multiple source IDs")
    with ZipFile(next(folder.glob("*.triton"))) as archive:
        doc = json.loads(archive.read("project.json"))
        check(doc["format"] == "TriTon/2", "Unexpected project format")
        selected = next(r for r in doc["tracks"] if r["id"] == doc["selected"])
        check(selected["id"] == rows[0]["id"], "History does not match project")
        check(selected["design"]["cues"] == [[200, "Kiểm thử có dấu"], [700, ""]], "LRC mismatch")
    for row in rows:
        file = folder / row["file"]
        width, height = row["size"]
        aspect = row["aspect"]
        check((width, height) == [(1280, 720), (720, 900), (720, 1280)][aspect], "Bad size")
        centre = round(height * [.914, .823, .806][aspect])
        crop = f"crop={width//2}:72:{width//4}:{centre-36}"
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(file), "-an",
            "-vf", crop, "-pix_fmt", "gray", "-f", "rawvideo", "-"
        ], timeout=45)
        pixels = np.frombuffer(raw, dtype=np.uint8).reshape(30, 72, width//2)
        lit = np.flatnonzero((pixels > 190).sum(axis=(1, 2)) > 120).tolist()
        check(lit == list(range(6, 21)), f"Unexpected caption frames {lit}")
        print(f"Caption timing OK {width}x{height}, frames 6-20")
    print("One source, three history records, portable archive OK")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
