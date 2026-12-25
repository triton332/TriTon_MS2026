"""Motion, caption timing, and local output records for the desktop editor."""
from bisect import bisect_right
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from PIL import Image

from . import releases
from .composition import validate_composition, opacity
from .background import validate_sequence
from .animation import validate_animation, camera_pose, layer_alpha, dip_amount
from .visualizer import validate_visualizer
from .typography import validate_typography, animate_plate, progress as text_progress


def require(flag):
    if not flag:
        raise ValueError("Thông số thiết kế hoặc phụ đề không hợp lệ.")


def integer(v, start, end):
    return type(v) is int and start <= v <= end


def validate_design(design):
    require(isinstance(design, dict))
    require(integer(design.get("motion"), 0, 3) and integer(design.get("logo"), 0, 2))
    require(integer(design.get("preset"), 0, 4))
    layouts = design.get("layouts")
    require(type(layouts) is list and len(layouts) == 3)
    for layout in layouts:
        require(type(layout) is dict)
        for key in ("title", "artist", "caption"):
            layer = layout.get(key)
            require(type(layer) is dict)
            for item, lo, hi in (("x", 0, 1000), ("y", 0, 1000), ("size", 14, 140),
                                 ("font", 0, 2), ("ink", 0, 5)):
                require(integer(layer.get(item), lo, hi))
    if "sequence" in design:
        validate_sequence(design["sequence"])
    if "composition" in design:
        validate_composition(design["composition"])
    if "animation" in design:
        require("composition" in design)
        validate_animation(design["animation"])
    if "visualizer" in design:
        require("composition" in design)
        validate_visualizer(design["visualizer"])
    if "typography" in design:
        require("composition" in design)
        validate_typography(design["typography"])
    cues = design.get("cues")
    require(type(cues) is list and len(cues) <= 1000)
    previous = -1
    for cue in cues:
        require(type(cue) is list and len(cue) == 2)
        require(integer(cue[0], previous + 1, 1800000))
        require(type(cue[1]) is str and len(cue[1]) <= 300 and "\n" not in cue[1])
        previous = cue[0]


def layer_names(config):
    """All paths are derived locally, never from project-provided strings."""
    if "mv" not in config:
        return set()
    mv = config["mv"]
    require(type(mv) is dict and integer(mv.get("motion"), 0, 3))
    require(integer(mv.get("logo"), 0, 2) and type(mv.get("hasLogo")) is bool)
    cues = mv.get("cues")
    require(type(cues) is list and len(cues) <= 1000 and integer(mv.get("top"), 0, 4096))
    if "typography" in mv:
        require("composition" in mv)
        validate_typography(mv["typography"])
        anchors=mv.get("textAnchors")
        require(type(anchors) is dict and set(anchors)==set(mv["typography"]["layers"]))
        for xy in anchors.values():
            require(type(xy) is list and len(xy)==2 and all(integer(v,0,1000) for v in xy))
    else:
        require("textAnchors" not in mv)
    if "visualizer" in mv:
        require("composition" in mv)
        validate_visualizer(mv["visualizer"])
    if "animation" in mv:
        require("composition" in mv)
        validate_animation(mv["animation"])
    if "sequence" in mv:
        validate_sequence(mv["sequence"])
    if "composition" in mv:
        validate_composition(mv["composition"])
        names = {"cover.png", "title.png", "artist.png"}
    else:
        names = {"type.png"}
    if mv["hasLogo"]:
        names.add("logo.png")
    previous = -1
    for i, cue in enumerate(cues):
        require(type(cue) is list and len(cue) == 2 and integer(cue[0], previous+1, 1800000))
        require(type(cue[1]) is bool)
        if cue[1]:
            names.add(f"cue-{i}.png")
        previous = cue[0]
    return names


def camera(mode, seconds):
    # Smooth periodic movement. Return scale and horizontal crop fraction.
    phase = (1 - math.cos(math.pi * seconds / 10)) / 2
    return ((1, .5), (1 + .08 * phase, .5), (1.08 - .08 * phase, .5),
            (1.10, phase))[mode]


def plate(folder, name, width, height, top=0, full=False):
    with Image.open(folder / name, formats=("PNG",)) as img:
        require(img.width == width and top + img.height <= height)
        if full:
            require(img.height == height)
        rgba = img.convert("RGBA")
        rect = rgba.getbbox()
        if not rect:
            return None
        return rgba.crop(rect), rect[0], rect[1]+top


def paste(frame, item, dy=0, alpha=1.0):
    if item:
        pixels, x, y = item
        mask = pixels.getchannel("A")
        if alpha < 1:
            mask = mask.point(lambda v: round(v * alpha))
        frame.paste(pixels, (x, y+dy), mask)


class Compositor:
    """Load at most one caption at a time, including when exporting long projects."""
    def __init__(self, folder, config, size):
        self.folder, self.size = folder, size
        self.mv, self.fps = config["mv"], config["fps"]
        self.layers = self.mv.get("composition")
        self.animation = self.mv.get("animation", {})
        self.duration = config.get("samples", 1800*48000)*1000/config.get("hz",48000)
        self.parts = {}
        if self.layers is not None:
            for key in ("cover", "title", "artist"):
                self.parts[key] = plate(folder, key + ".png", *size, full=True)
        else:
            self.type = plate(folder, "type.png", *size, full=True)
        self.logo = plate(folder, "logo.png", *size, full=True) if self.mv["hasLogo"] else None
        self.stamps = [c[0] * self.fps for c in self.mv["cues"]]
        self.active, self.caption = -1, None
        self.typography=self.mv.get("typography",{}).get("layers",{})

    def frame_key(self,index,levels):
        """Exact consecutive-frame reuse, disabled for dynamic backgrounds.
        No quantization of audio or motion; advancing frame key while moving."""
        if self.mv["motion"] or self.animation or (self.logo and self.mv["logo"]):
            return None
        current=bisect_right(self.stamps,index*1000)-1
        rows=self.layers["layers"] if self.layers else []
        alphas=tuple(opacity(r,index,self.fps) for r in rows)
        for key,typ in self.typography.items():
            if typ["motion"]=="none" or not typ["strength"]:
                continue
            row=next(r for r in rows if r["id"]==key)
            if not opacity(row,index,self.fps):
                continue
            if key=="caption" and (current<0 or not self.mv["cues"][current][1]):
                continue
            start=row["start"];end=min(self.duration,row["end"] if row["end"] is not None else self.duration)
            if key=="caption":
                start=max(start,self.mv["cues"][current][0])
                if current+1<len(self.mv["cues"]):end=min(end,self.mv["cues"][current+1][0])
            if text_progress(index*1000/self.fps,start,end,typ["ms"])<1:
                return None
        return (levels.tobytes(),current,alphas)

    def background(self, source, index):
        w, h = self.size
        z, fraction = camera(self.mv["motion"], index / self.fps)
        yfraction=.5
        pose=camera_pose(self.animation.get("camera",[]), index,self.fps)
        if pose is not None:
            z,fraction,yfraction=pose
        alpha = layer_alpha(self.layers["layers"][0],index,self.fps,self.animation,self.duration) if self.layers else 1
        if alpha == 0:
            return Image.new("RGB", self.size, "#101114")
        if z == 1:
            frame = source.copy()
        else:
            matrix = (1/z, 0, w*(1-1/z)*fraction, 0, 1/z, h*(1-1/z)*yfraction)
            frame = source.transform(self.size, Image.Transform.AFFINE, matrix,
                                     Image.Resampling.BILINEAR)
        if self.animation:
            t=self.animation["transition"]
            dip=dip_amount(self.mv.get("sequence"),t,index,self.fps,
                           self.layers["layers"][0]["start"])
            if dip:
                frame=Image.blend(frame,Image.new("RGB",self.size,t["kind"]),dip)
        return frame if alpha == 1 else Image.blend(Image.new("RGB", self.size, "#101114"), frame, alpha)

    def overlay(self, frame, index, draw_visualizer=None):
        seconds = index / self.fps
        wave = (1-math.cos(seconds*math.pi/3)) / 2
        style = self.mv["logo"]
        dy = round(self.size[0] / 1440 * 17 * wave) if style == 1 else 0
        current = bisect_right(self.stamps, index * 1000) - 1
        if self.active != current:
            self.active, self.caption = current, None
            if current >= 0 and self.mv["cues"][current][1]:
                self.caption = plate(self.folder, f"cue-{current}.png", *self.size,
                                     top=self.mv["top"])
        logo_alpha = 1-.45*wave if style == 2 else 1
        if self.layers is None:
            paste(frame, self.logo, dy, logo_alpha)
            paste(frame, self.type)
            paste(frame, self.caption)
            return
        for row in self.layers["layers"][1:]:
            alpha = layer_alpha(row,index,self.fps,self.animation,self.duration)
            if alpha == 0:
                continue
            key = row["id"]
            if key == "visualizer" and draw_visualizer is not None:
                draw_visualizer(frame, alpha)
            elif key == "logo":
                paste(frame, self.logo, dy, alpha*logo_alpha)
            elif key == "caption" or key in self.parts:
                item=self.caption if key=="caption" else self.parts[key]
                if key in self.typography and item:
                    start=row["start"];end=min(self.duration,row["end"] if row["end"] is not None else self.duration)
                    if key=="caption" and current>=0:
                        start=max(start,self.mv["cues"][current][0])
                        if current+1<len(self.mv["cues"]):end=min(end,self.mv["cues"][current+1][0])
                    item,extra=animate_plate(item,self.typography[key],self.mv["textAnchors"][key],self.size,index*1000/self.fps,start,end)
                    alpha*=extra
                paste(frame,item,alpha=alpha)


class History:
    """Store only successful exports in the local profile, outside portable files."""
    def __init__(self, folder):
        self.file = Path(folder) / "exports.sqlite3"

    def connect(self):
        db = sqlite3.connect(self.file, timeout=2)
        db.execute("CREATE TABLE IF NOT EXISTS exports (id INTEGER PRIMARY KEY, record TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS snapshots ("
                   "export_id INTEGER PRIMARY KEY REFERENCES exports(id), "
                   "data BLOB NOT NULL, digest TEXT NOT NULL)")
        return db

    def add(self, config, output, size, snapshot=None, digest=None):
        data = config["record"]
        row = {k: data[k] for k in ("id", "song", "audio", "project", "source", "version", "preset")}
        if "render" in config: row["render"]=config["render"]
        row.update(path=str(output), file=output.name, size=size, aspect=config["aspect"],
                   fps=config["fps"], bitrate=config["rate"], title=config["title"],
                   captions=len(config["mv"]["cues"]),
                   duration=round(config["samples"] / config["hz"], 3),
                   created=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        db = self.connect()
        try:
            with db:
                cur = db.execute("INSERT INTO exports(record) VALUES (?)", (json.dumps(row),))
                if digest is not None:
                    releases.attach(db, cur.lastrowid, digest, dict(
                        path=str(output), file=output.name, size=size, title=row["title"],
                        project=row["project"], song=row["song"], sourceId=row["id"],
                        version=row["version"], artist=data.get("artist", "")))
                if snapshot is not None:
                    db.execute("INSERT INTO snapshots(export_id, data, digest) VALUES (?, ?, ?)",
                               (cur.lastrowid, snapshot, hashlib.sha256(snapshot).hexdigest()))
        finally:
            db.close()

    def page(self, offset, kept_only=False):
        require(integer(offset, 0, 10000000))
        db = self.connect()
        try:
            rows = [dict(json.loads(record), key=key, kept=bool(kept))
                    for key, record, kept in db.execute(
                        "SELECT e.id, e.record, s.export_id IS NOT NULL FROM exports e "
                        "LEFT JOIN snapshots s ON e.id=s.export_id "
                        "WHERE ?=0 OR s.export_id IS NOT NULL ORDER BY e.id DESC LIMIT 21 OFFSET ?",
                        (int(kept_only), offset))]
            return dict(rows=rows[:20], more=len(rows) > 20)
        finally:
            db.close()

    @staticmethod
    def checked(row):
        require(row is not None and type(row[0]) is bytes)
        require(hashlib.sha256(row[0]).hexdigest() == row[1])
        return row[0]

    def snapshot(self, key):
        require(integer(key, 1, 2**53-1))
        db = self.connect()
        try:
            return self.checked(db.execute(
                "SELECT data,digest FROM snapshots WHERE export_id=?", (key,)).fetchone())
        finally:
            db.close()

    def snapshots(self):
        db = self.connect()
        try:
            for row in db.execute("SELECT data,digest FROM snapshots"):
                yield self.checked(row)
        finally:
            db.close()

    def forget_snapshot(self, key):
        require(integer(key, 1, 2**53-1))
        db = self.connect()
        try:
            with db:
                return db.execute("DELETE FROM snapshots WHERE export_id=?", (key,)).rowcount == 1
        finally:
            db.close()
