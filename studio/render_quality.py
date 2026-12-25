"""S18 runtime encoder choice and measured export quality. No project schema change."""
from fractions import Fraction
import math
import subprocess
import shutil

HIDDEN=getattr(subprocess,"CREATE_NO_WINDOW",0)
GPU=("h264_nvenc","h264_qsv","h264_amf")

def validate_policy(cfg):
    if cfg.get("backend","cpu") not in ("cpu","auto"):
        raise ValueError("Bộ mã hóa không hợp lệ.")
    if cfg.get("quality","standard") not in ("standard","high"):
        raise ValueError("Chất lượng xuất không hợp lệ.")

def target_rate(cfg,size):
    if cfg.get("quality","standard")=="standard":
        return cfg["rate"]
    return max(cfg["rate"], min(80, math.ceil(size[0]*size[1]*cfg["fps"]*.18/1_000_000)))

def audio_rate(cfg):
    return 192 if cfg.get("quality","standard")=="high" else 128

def video_args(codec,cfg,size):
    args=["-c:v",codec]
    if codec=="libx264":
        args += ["-preset","fast" if cfg.get("quality")=="high" else "veryfast","-threads","4"]
    return args+["-pix_fmt","yuv420p","-b:v",f"{target_rate(cfg,size)}M"]

def probe_encoder(codec,cfg,size,runner=None):
    # Do not trust encoder listings: actually initialize and encode a frame
    # at the requested resolution/fps. CPU is the safe default.
    runner=runner or subprocess.run
    w,h=size
    command=["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",f"color=c=black:s={w}x{h}:r={cfg['fps']}",
             "-frames:v","1",*video_args(codec,cfg,size),"-f","null","-"]
    try:
        result=runner(command,capture_output=True,timeout=12,creationflags=HIDDEN)
        return result.returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False

def choose_encoder(cfg,size,stop,probe=None):
    probe=probe or probe_encoder
    validate_policy(cfg)
    if cfg.get("backend","cpu")=="auto":
        for codec in GPU:
            if stop.is_set():break
            if probe(codec,cfg,size):
                return codec
    return "libx264"

def estimate_bytes(cfg,size,seconds):
    # VBR target is advisory, not a guaranteed bound; include mux margin.
    return math.ceil(seconds*(target_rate(cfg,size)*1_000_000+audio_rate(cfg)*1000)/8*1.15)+32*1024**2

def check_space(dest,cfg,size,seconds):
    if shutil.disk_usage(dest.parent).free < estimate_bytes(cfg,size,seconds):
        raise ValueError("Không đủ dung lượng ước tính ở thư mục xuất. Chọn ổ khác hoặc giảm bitrate.")

def verify_streams(streams,cfg,frames,size):
    v,a=streams["video"],streams["audio"]
    expected=cfg["samples"]/cfg["hz"]
    frame_time=1/cfg["fps"]
    # AAC has a block granularity of 1024 samples. Compare to the source
    # separately from exact frame count and frame-domain duration.
    audio_tol=1024/cfg["hz"]+.004
    if (v["codec_name"]!="h264" or a["codec_name"]!="aac"
        or (v["width"],v["height"])!=size or int(v["nb_frames"])!=frames
        or Fraction(v["avg_frame_rate"])!=cfg["fps"]
        or v.get("pix_fmt")!="yuv420p"
        or int(a["sample_rate"])!=cfg["hz"] or int(a["channels"])!=cfg["channels"]
        or abs(float(v["duration"])-frames*frame_time)>.004
        or abs(float(a["duration"])-expected)>audio_tol
        or abs(float(v.get("start_time","0"))-float(a.get("start_time","0")))>frame_time+.004):
        raise ValueError("Thông số hoặc thời gian A/V MP4 sau khi xuất không khớp.")
    return {"video_seconds":float(v["duration"]),"audio_seconds":float(a["duration"]),
            "av_delta_ms":round(abs(float(v["duration"])-float(a["duration"]))*1000,2)}
