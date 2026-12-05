"""FFmpeg and FFprobe availability and subprocess helpers."""

import json
from pathlib import Path
import shutil
import subprocess
from typing import Any, Optional


def get_ffmpeg_path() -> Optional[str]:
    """Return path to ffmpeg executable if present on PATH."""
    return shutil.which("ffmpeg")


def get_ffprobe_path() -> Optional[str]:
    """Return path to ffprobe executable if present on PATH."""
    return shutil.which("ffprobe")


def is_ffmpeg_available() -> bool:
    """Return True if ffmpeg is available on system PATH."""
    return get_ffmpeg_path() is not None


def probe_video_with_ffprobe(video_path: Path) -> dict[str, Any]:
    """Probe video stream metadata using ffprobe with safe argument lists."""
    ffprobe_bin = get_ffprobe_path()
    if ffprobe_bin is None:
        return {}

    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=15)
        payload = json.loads(result.stdout or "{}")
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        return {}

    streams = payload.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    fmt = payload.get("format", {})

    if not video_stream:
        return {}

    fps_val: Optional[float] = None
    raw_rate = video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate")
    if isinstance(raw_rate, str) and "/" in raw_rate:
        num_str, den_str = raw_rate.split("/", 1)
        try:
            num, den = float(num_str), float(den_str)
            if den > 0:
                fps_val = round(num / den, 4)
        except ValueError:
            fps_val = None

    duration_val: Optional[float] = None
    raw_duration = video_stream.get("duration") or fmt.get("duration")
    if raw_duration is not None:
        try:
            duration_val = float(raw_duration)
        except (TypeError, ValueError):
            duration_val = None

    total_frames_val: Optional[int] = None
    raw_frames = video_stream.get("nb_frames")
    if raw_frames is not None:
        try:
            total_frames_val = int(raw_frames)
        except (TypeError, ValueError):
            total_frames_val = None

    return {
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "fps": fps_val,
        "duration_seconds": duration_val,
        "total_frames": total_frames_val,
        "video_codec": video_stream.get("codec_name"),
    }
