"""Locate FFmpeg and probe media files."""
from __future__ import annotations

import functools
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


@functools.lru_cache(maxsize=None)
def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # pragma: no cover
        raise FFmpegError(
            "Không tìm thấy FFmpeg. Cài bằng: winget install Gyan.FFmpeg  (hoặc pip install imageio-ffmpeg)"
        ) from e


@functools.lru_cache(maxsize=None)
def ffprobe_bin() -> str | None:
    exe = shutil.which("ffprobe")
    if exe:
        return exe
    cand = Path(ffmpeg_bin()).with_name("ffprobe.exe")
    return str(cand) if cand.exists() else None


@functools.lru_cache(maxsize=None)
def ffmpeg_version() -> tuple[int, int]:
    out = subprocess.run([ffmpeg_bin(), "-version"], capture_output=True, text=True).stdout
    m = re.search(r"version\s+n?(\d+)\.(\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


@functools.lru_cache(maxsize=None)
def has_filter(name: str) -> bool:
    out = subprocess.run([ffmpeg_bin(), "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return re.search(rf"^\s*\S+\s+{re.escape(name)}\s", out, re.M) is not None


def run(args: list[str], cwd: str | Path | None = None, quiet: bool = True) -> None:
    cmd = [ffmpeg_bin(), "-hide_banner", "-y"] + (["-loglevel", "error"] if quiet else []) + args
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise FFmpegError(f"FFmpeg lỗi (exit {p.returncode}):\n{p.stderr[-3000:]}\nLệnh: {' '.join(cmd)}")


@dataclass
class MediaInfo:
    path: str
    duration: float
    width: int = 0
    height: int = 0
    fps: float = 0.0
    has_video: bool = False
    has_audio: bool = False
    rotation: int = 0

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def _parse_rate(s: str) -> float:
    try:
        if "/" in s:
            a, b = s.split("/")
            return float(a) / float(b) if float(b) else 0.0
        return float(s)
    except ValueError:
        return 0.0


@functools.lru_cache(maxsize=256)
def _probe_cached(path: str, mtime: float, size: int) -> MediaInfo:
    probe = ffprobe_bin()
    if probe:
        p = subprocess.run(
            [probe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if p.returncode != 0:
            raise FFmpegError(f"Không đọc được file media: {path}\n{p.stderr}")
        data = json.loads(p.stdout)
        info = MediaInfo(path=path, duration=float(data.get("format", {}).get("duration", 0) or 0))
        for st in data.get("streams", []):
            if st.get("codec_type") == "video" and not info.has_video:
                if st.get("disposition", {}).get("attached_pic"):
                    continue
                info.has_video = True
                info.width, info.height = int(st.get("width", 0)), int(st.get("height", 0))
                info.fps = _parse_rate(st.get("avg_frame_rate") or st.get("r_frame_rate") or "0")
                rot = st.get("tags", {}).get("rotate")
                for sd in st.get("side_data_list", []) or []:
                    if "rotation" in sd:
                        rot = sd["rotation"]
                info.rotation = int(float(rot or 0))
            elif st.get("codec_type") == "audio":
                info.has_audio = True
    else:  # parse `ffmpeg -i` output
        p = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", path], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        err = p.stderr
        if "Invalid data" in err or "No such file" in err:
            raise FFmpegError(f"Không đọc được file media: {path}\n{err[-1000:]}")
        info = MediaInfo(path=path, duration=0.0)
        m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", err)
        if m:
            info.duration = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        for line in err.splitlines():
            if "Stream #" in line and "Video:" in line and not info.has_video and "attached pic" not in line:
                info.has_video = True
                m = re.search(r",\s*(\d{2,5})x(\d{2,5})", line)
                if m:
                    info.width, info.height = int(m.group(1)), int(m.group(2))
                m = re.search(r"([\d.]+)\s*fps", line) or re.search(r"([\d.]+)\s*tbr", line)
                if m:
                    info.fps = float(m.group(1))
            elif "Stream #" in line and "Audio:" in line:
                info.has_audio = True
        m = re.search(r"rotation of\s*(-?[\d.]+)", err) or re.search(r"rotate\s*:\s*(-?\d+)", err)
        if m:
            info.rotation = int(float(m.group(1)))
    if abs(info.rotation) % 180 == 90:  # ffmpeg auto-rotates on decode → report displayed size
        info.width, info.height = info.height, info.width
    return info


def probe(path: str | Path) -> MediaInfo:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {p}")
    st = p.stat()
    return _probe_cached(str(p.resolve()), st.st_mtime, st.st_size)


def extract_audio_wav(src: str | Path, dst: str | Path, sr: int = 16000) -> bool:
    """Extract mono wav. Returns False if the source has no audio."""
    if not probe(src).has_audio:
        return False
    run(["-i", str(src), "-vn", "-ac", "1", "-ar", str(sr), "-c:a", "pcm_s16le", str(dst)])
    return True
