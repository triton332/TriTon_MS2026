"""S12: bounded, local-only visual sources. No soundtrack is read or mixed."""
import hashlib
import io
import json
import math
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
MAX_FILE = 120 * 1024 * 1024
IMAGE_LIMIT = 10 * 1024 * 1024
MAX_MS = 1800000
REF = re.compile(r"[0-9a-f]{64}")
FORMATS = {"mov", "mp4", "m4a", "3gp", "3g2", "mj2", "matroska", "webm"}


def check(ok):
    if not ok:
        raise ValueError("Nguồn nền hoặc thông số thời gian không hợp lệ.")


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


def validate_sequence(seq):
    check(type(seq) is dict and set(seq) == {"version", "clips", "repeat", "shade"})
    check(type(seq["version"]) is int and seq["version"] == 1 and type(seq["repeat"]) is bool)
    check(integer(seq["shade"], 0, 75))
    clips = seq["clips"]
    check(type(clips) is list and 1 <= len(clips) <= 12)
    for clip in clips:
        check(type(clip) is dict and clip.get("kind") in ("image", "video"))
        check(type(clip.get("ref")) is str and REF.fullmatch(clip["ref"]))
        check(type(clip.get("name")) is str and 1 <= len(clip["name"]) <= 200)
        if clip["kind"] == "image":
            check(set(clip) == {"kind", "ref", "name", "duration"})
            check(integer(clip["duration"], 100, MAX_MS))
        else:
            check(set(clip) == {"kind", "ref", "name", "duration", "in", "out"})
            check(integer(clip["duration"], 100, MAX_MS))
            check(integer(clip["in"], 0, clip["duration"]-100))
            check(integer(clip["out"], clip["in"]+100, clip["duration"]))
    check(len(clips) == 1 or all(c["kind"] == "image" for c in clips))
    check(sum(length(c) for c in clips) <= MAX_MS)
    return {c["ref"] for c in clips}


def length(clip):
    return clip["duration"] if clip["kind"] == "image" else clip["out"] - clip["in"]


def schedule(seq, index, fps):
    """Quantize each source segment to whole output frames; hold final frame or loop."""
    counts = [(length(c)*fps+999)//1000 for c in seq["clips"]]
    total = sum(counts)
    index = index % total if seq["repeat"] else min(index, total-1)
    for n, count in enumerate(counts):
        if index < count:
            return n, index, count
        index -= count
    raise AssertionError("schedule")


def command_run(args, timeout=20):
    try:
        return subprocess.run(args, capture_output=True, check=True, timeout=timeout,
                              creationflags=HIDDEN).stdout
    except FileNotFoundError as exc:
        raise ValueError("Cần FFmpeg và FFprobe trong PATH.") from exc
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError("Không thể đọc nguồn nền bằng FFmpeg.") from exc


def file_hash(path):
    h = hashlib.sha256()
    check(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= MAX_FILE)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(384*1024), b""):
            h.update(block)
    return h.hexdigest()


def input_format(path):
    # Restrict the demuxer before probing. Never interpret playlist/concat files.
    with path.open("rb") as f:
        header=f.read(16)
    if header[4:8]==b"ftyp":
        return "mov"
    if header[:4]==b"\x1a\x45\xdf\xa3":
        return "matroska"
    raise ValueError("Chọn video MP4/MOV có ftyp hoặc WebM/MKV.")


def sequence_index(index, fps, start):
    return max(0,index-(start*fps+999)//1000)


def inspect(path, kind):
    check(path.is_file() and not path.is_symlink())
    size = path.stat().st_size
    check(0 < size <= (IMAGE_LIMIT if kind == "image" else MAX_FILE))
    if kind == "image":
        with Image.open(path, formats=("PNG", "JPEG", "WEBP")) as im:
            check(im.width*im.height <= 36000000 and im.width > 0 and im.height > 0)
            check(getattr(im, "n_frames", 1) == 1)
            im.load()
            return dict(width=im.width, height=im.height, bytes=size)
    check(kind == "video")
    raw = command_run(["ffprobe","-v","error","-protocol_whitelist","file,pipe",
                       "-f",input_format(path),"-show_streams","-show_format","-of","json",str(path)])
    doc = json.loads(raw)
    fmt = doc["format"]
    check(set(fmt["format_name"].split(",")) <= FORMATS)
    stream = next((s for s in doc["streams"] if s["codec_type"] == "video" and
                   not s.get("disposition", {}).get("attached_pic")), None)
    check(stream is not None and doc["streams"].index(stream) ==
          next(i for i,s in enumerate(doc["streams"]) if s["codec_type"]=="video"))
    w, h = stream["width"], stream["height"]
    check(integer(w, 1, 4096) and integer(h, 1, 4096) and w*h <= 4096*2160)
    duration = float(stream.get("duration") or fmt["duration"])
    check(math.isfinite(duration) and .1 <= duration <= 1800)
    return dict(width=w,height=h,duration=int(duration*1000),bytes=size)


def scale_filter(size):
    w,h = size
    return f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h},setsar=1"


def ffmpeg_input(path, ms):
    return ["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
            "-threads","2","-ss",f"{ms/1000:.6f}","-f",input_format(path),"-i",str(path),"-map","0:v:0",
            "-an","-sn","-dn","-filter_threads","1"]


def still(path, size):
    with Image.open(path, formats=("PNG","JPEG","WEBP")) as image:
        check(image.width*image.height<=36000000)
        image = ImageOps.exif_transpose(image).convert("RGBA")
        bg = Image.new("RGBA",image.size,"#101114")
        bg.alpha_composite(image)
        return ImageOps.fit(bg.convert("RGB"), size, method=Image.Resampling.LANCZOS)


def darken(frame, shade):
    return frame if not shade else Image.blend(frame,Image.new("RGB",frame.size,"#101114"),shade/100)


def make_preview(path, clip, local, fps, size, shade):
    if clip["kind"] == "image":
        frame = still(path, size)
    else:
        ms = clip["in"] + min(local*1000/fps, clip["out"]-clip["in"]-1)
        raw = command_run(ffmpeg_input(path,ms)+["-vf",scale_filter(size),"-frames:v","1",
                          "-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
        check(len(raw)==size[0]*size[1]*3)
        frame = Image.frombytes("RGB",size,raw)
    data=io.BytesIO()
    darken(frame,shade).save(data,format="JPEG",quality=86)
    return data.getvalue()


def prepare(folder, root, seq, stop):
    """Freeze only referenced media in private staging; rehash before rendering."""
    refs = validate_sequence(seq)
    check(root is not None)
    for ref in refs:
        path = root / ref
        check(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= MAX_FILE)
        digest=hashlib.sha256()
        with path.open("rb") as src, (folder/ref).open("xb") as dst:
            for block in iter(lambda: src.read(384*1024),b""):
                if stop.is_set():
                    raise ValueError("Đã hủy xuất.")
                digest.update(block);dst.write(block)
        check(digest.hexdigest()==ref)
    for clip in seq["clips"]:
        info=inspect(folder/clip["ref"],clip["kind"])
        if clip["kind"]=="video":
            check(info["duration"]==clip["duration"])


class BackgroundReader:
    """Only one source decoder and one frame cached. Restart on loop boundaries."""
    def __init__(self, folder, seq, size, fps):
        validate_sequence(seq)
        self.folder,self.seq,self.size,self.fps=folder,seq,size,fps
        self.proc=None
        self.previous=None
        self.frame=None

    def close(self):
        if self.proc:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.wait(timeout=10)
            self.proc.stdout.close()
            self.proc=None

    def get(self,index):
        n,local,count=schedule(self.seq,index,self.fps)
        clip=self.seq["clips"][n]
        if self.previous==(n,local):
            return self.frame
        if clip["kind"]=="image":
            if self.previous is None or self.previous[0]!=n:
                self.close()
                self.frame=darken(still(self.folder/clip["ref"],self.size),self.seq["shade"])
        else:
            if self.proc is None or self.previous!=(n,local-1):
                self.close()
                ms=clip["in"]+local*1000/self.fps
                args=ffmpeg_input(self.folder/clip["ref"],ms)+[
                    "-vf",f"fps={self.fps},{scale_filter(self.size)},tpad=stop_mode=clone:stop_duration=1",
                    "-frames:v",str(count-local),"-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
                self.proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=HIDDEN)
            raw=self.proc.stdout.read(self.size[0]*self.size[1]*3)
            check(len(raw)==self.size[0]*self.size[1]*3)
            self.frame=darken(Image.frombytes("RGB",self.size,raw),self.seq["shade"])
        self.previous=(n,local)
        return self.frame
