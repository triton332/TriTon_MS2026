from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from typing import Callable, Optional
from pydub import AudioSegment
from moviepy import AudioFileClip, VideoClip
from proglog import ProgressBarLogger
from .frame_gen import draw_waveform_frame
from .logger import logger


class UILogger(ProgressBarLogger):
    """Chuyển tiến độ MoviePy sang callback UI (0..100)."""
    def __init__(self, progress_cb: Optional[Callable[[int], None]] = None):
        super().__init__()
        self.progress_cb = progress_cb

    def bars_callback(self, bar, attr, value, old_value=None):
        if bar == 'frame_index' and attr == 'index':
            total = self.bars[bar].get('total') or 0
            if total and self.progress_cb:
                p = int(value / total * 100)
                self.progress_cb(min(max(p, 0), 99))


def load_audio_mono_norm(path: Path):
    logger.info(f"Loading audio: {path}")
    audio = AudioSegment.from_file(path)
    sr = audio.frame_rate
    samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
    if audio.channels == 2:
        samples = samples.reshape((-1, 2)).mean(axis=1)
    samples = samples / (np.max(np.abs(samples)) or 1.0)
    return samples.astype('float32'), sr


def render_waveform_video(audio_path: Path, output_path: Path, *,
                          width=1280, height=720, fps=30,
                          bg="#141420", fg="#00ffcc", window_sec=0.8,
                          bitrate_kbps=6000, codec='libx264',
                          progress_cb: Optional[Callable[[int], None]] = None,
                          preview_cb: Optional[Callable[[float], None]] = None):
    audio_path = Path(audio_path)
    output_path = Path(output_path)

    logger.info(f"Render start → audio={audio_path}, out={output_path}, {width}x{height}@{fps}fps, bitrate={bitrate_kbps}k")

    samples, sr = load_audio_mono_norm(audio_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        raise FileExistsError(output_path)
    with TemporaryDirectory(dir=output_path.parent) as work, AudioFileClip(str(audio_path)) as audio_clip:
        staged = Path(work) / "video.mp4"
        duration = audio_clip.duration

        def make_frame(t):
            if preview_cb:
                preview_cb(min(max(t / duration, 0.0), 1.0))
            return draw_waveform_frame(samples, sr, t, width, height,
                                       bg=bg, fg=fg, window_sec=window_sec)

        with VideoClip(make_frame, duration=duration).with_audio(audio_clip) as video:
            video.write_videofile(
                str(staged), fps=fps, codec=codec, audio_codec="aac",
                bitrate=f"{bitrate_kbps}k", threads=4, logger=UILogger(progress_cb),
                temp_audiofile_path=work,
            )

        if not staged.is_file() or not staged.stat().st_size:
            raise RuntimeError("Encoder produced no video")
        if output_path.exists():
            raise FileExistsError(output_path)
        staged.rename(output_path)

    logger.info("Render completed")
    if progress_cb:
        progress_cb(100)
