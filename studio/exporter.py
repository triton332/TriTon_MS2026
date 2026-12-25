"""Stream an offline poster, visualizer measurements and source PCM to FFmpeg."""
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .mv import Compositor, layer_names
from .background import BackgroundReader, prepare, sequence_index
from .composition import opacity
from .visualizer import draw as draw_advanced_visualizer
from .render_quality import validate_policy, choose_encoder, video_args, audio_rate, target_rate, check_space, verify_streams

SIZES = ((1280, 720), (1920, 1080), (2560, 1440), (3840, 2160))
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
BARS = 154


class Cancelled(Exception):
    pass


def size_for(cfg):
    width, height = SIZES[cfg["res"]]
    aspect = cfg.get("aspect", 0)
    if type(aspect) is not int or aspect not in (0, 1, 2):
        raise ValueError("Tỷ lệ không hợp lệ.")
    return ((width, height), (height, height * 5 // 4), (height, width))[aspect]


def validate(cfg):
    for key, allowed in dict(res=range(4), fps=(24, 30, 60), rate=(4, 6, 12),
                             mode=(0, 1), channels=(1, 2), hz=(44100, 48000)).items():
        if type(cfg.get(key)) is not int or cfg[key] not in allowed:
            raise ValueError(f"Thông số không hợp lệ ({key})")
    size_for(cfg)
    validate_policy(cfg)
    layer_names(cfg)
    if type(cfg.get("samples")) is not int or not 1 <= cfg["samples"] <= cfg["hz"] * 1800:
        raise ValueError("Thời lượng hỗ trợ tối đa 30 phút.")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", cfg.get("color", "")):
        raise ValueError("Màu không hợp lệ.")
    return (cfg["samples"] * cfg["fps"] + cfg["hz"] - 1) // cfg["hz"]


def probe(path, cfg, frames):
    result = subprocess.run([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)
    ], capture_output=True, check=True, timeout=45, creationflags=HIDDEN)
    streams = {s["codec_type"]: s for s in json.loads(result.stdout)["streams"]}
    return verify_streams(streams,cfg,frames,size_for(cfg))


def encode(folder, dest, cfg, stop, progress, media_root=None):
    """Each bar height is measured by the same JS function as the live preview."""
    started = time.monotonic()
    frames = validate(cfg)
    w, h = size_for(cfg)
    check_space(dest,cfg,(w,h),cfg["samples"]/cfg["hz"])
    codec = choose_encoder(cfg,(w,h),stop)
    if stop.is_set():
        raise Cancelled
    if dest.exists():
        raise FileExistsError("Tệp đã có. Hãy chọn tên khác.")
    pcm = folder / "source.pcm"
    if pcm.stat().st_size != cfg["samples"] * cfg["channels"] * 2:
        raise ValueError("Thiếu dữ liệu âm thanh.")
    heights = np.fromfile(folder / "heights.bin", dtype=np.uint8).reshape(frames, BARS)
    with Image.open(folder / "poster.jpg", formats=("JPEG",)) as image:
        if image.size != (w, h) and (cfg.get("aspect", 0) or image.size != (1440, 810)):
            raise ValueError("Kích thước nền không hợp lệ.")
        background = image.convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    seq = cfg.get("mv", {}).get("sequence")
    if seq:
        prepare(folder, media_root, seq, stop)
    reader = BackgroundReader(folder, seq, (w,h), cfg["fps"]) if seq else None
    compositor = Compositor(folder, cfg, (w, h)) if "mv" in cfg else None
    ratio = w / 1440
    columns = [round((212 + i * 6.6) * ratio) for i in range(BARS)]
    width = max(2, round(3.5 * ratio))
    offset = (h - 810 * ratio) / 2
    center = round(offset + 614 * ratio)
    bottom = round(offset + 678 * ratio)
    fps = str(cfg["fps"])
    previous_key = previous_bytes = None
    reused = 0
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".triton-") as tmp:
        stage = Path(tmp) / "result.mp4"
        command = [
            "ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{w}x{h}", "-r", fps, "-i", "pipe:0", "-f", "s16le", "-ar",
            str(cfg["hz"]), "-ac", str(cfg["channels"]), "-i", str(pcm),
            "-map", "0:v", "-map", "1:a", *video_args(codec,cfg,(w,h)),
            "-c:a", "aac", "-b:a", f"{audio_rate(cfg)}k", "-movflags", "+faststart", str(stage),
        ]
        with (folder / "encoder.log").open("wb") as log:
            proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                    stderr=log, creationflags=HIDDEN)
            try:
                last = -1
                for index, row in enumerate(heights):
                    if stop.is_set():
                        raise Cancelled
                    key = None if reader else compositor.frame_key(index,row) if compositor else row.tobytes()
                    if key is not None and key == previous_key:
                        reused += 1
                    else:
                        base = background
                        if reader:
                            layer = compositor.layers["layers"][0] if compositor and compositor.layers else None
                            if layer is None or opacity(layer,index,cfg["fps"]):
                                base = reader.get(sequence_index(index,cfg["fps"],layer["start"] if layer else 0))
                        frame = compositor.background(base, index) if compositor else base.copy()
                        def draw_visualizer(target, alpha=1):
                            advanced=cfg.get("mv",{}).get("visualizer")
                            if advanced is not None:
                                draw_advanced_visualizer(target,advanced,row,alpha)
                                return
                            canvas = target if alpha == 1 else target.copy()
                            draw = ImageDraw.Draw(canvas)
                            for x, level in zip(columns, row):
                                length = max(1, round(int(level) * ratio))
                                y = bottom - length if cfg["mode"] else center - length // 2
                                draw.rounded_rectangle((x, y, x+width-1, y+length-1),
                                                       radius=width//2, fill=cfg["color"])
                            if alpha < 1:
                                target.paste(Image.blend(target, canvas, alpha))
                        if compositor and compositor.layers is not None:
                            compositor.overlay(frame, index, draw_visualizer)
                        else:
                            draw_visualizer(frame)
                            if compositor:
                                compositor.overlay(frame, index)
                        previous_bytes=frame.tobytes()
                        previous_key=key
                    proc.stdin.write(previous_bytes)
                    percent = min(99, int(100 * (index+1) / frames))
                    if last != percent:
                        progress(percent)
                        last = percent
                proc.stdin.close()
                if proc.wait(timeout=90):
                    raise RuntimeError("FFmpeg không thể tạo video.")
            except BrokenPipeError as exc:
                raise RuntimeError(f"FFmpeg ({codec}) dừng sớm. Nếu đang dùng Auto GPU, thử lại CPU.") from exc
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
                try:
                    proc.stdin.close()
                except BrokenPipeError:
                    pass
                if reader:
                    reader.close()
        if stop.is_set():
            raise Cancelled
        timing = probe(stage, cfg, frames)
        if stop.is_set():
            raise Cancelled
        # Windows rename fails on collision. On POSIX publish by exclusive link.
        if os.name == "nt":
            stage.rename(dest)
        else:
            os.link(stage, dest)
        progress(100)
        elapsed=max(.001,time.monotonic()-started)
        return {"encoder":codec,"requested_backend":cfg.get("backend","cpu"),
                "quality":cfg.get("quality","standard"),"rate_mbps":target_rate(cfg,(w,h)),
                "audio_kbps":audio_rate(cfg),"width":w,"height":h,"fps":cfg["fps"],
                "frames":frames,"reused_frames":reused,"elapsed_s":round(elapsed,3),
                "render_fps":round(frames/elapsed,2),"file_bytes":dest.stat().st_size,**timing}
