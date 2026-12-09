"""Measurement passes shared by analyze_video.py and index_raw.py."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

import cv2
import numpy as np

from .ffmpeg import extract_audio_wav, probe


def fingerprint(path: Path) -> str:
    st = path.stat()
    return f"{st.st_size}-{int(st.st_mtime)}"


def load_cached(out_dir: Path, name: str, fp: str):
    f = out_dir / name
    if f.exists():
        data = json.loads(f.read_text(encoding="utf-8"))
        if data.get("_fingerprint") == fp:
            return data
    return None


def save_json(out_dir: Path, name: str, data: dict, fp: str):
    data["_fingerprint"] = fp
    (out_dir / name).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ frame statistics

def frame_stats(path: Path, width: int = 160, max_rate: float = 15.0) -> dict:
    """Sequential pass: per sampled frame brightness, saturation and difference to previous sample."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(fps / max_rate)))
    times, bright, sat, diff = [], [], [], []
    prev = None
    i = 0
    while True:
        if i % step:
            if not cap.grab():
                break
            i += 1
            continue
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        small = cv2.resize(frame, (width, max(2, int(h * width / w))), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        gray = hsv[..., 2].astype(np.float32)
        times.append(i / fps)
        bright.append(float(gray.mean()))
        sat.append(float(hsv[..., 1].mean()))
        diff.append(float(np.abs(gray - prev).mean()) if prev is not None else 0.0)
        prev = gray
        i += 1
    cap.release()
    return {"fps": fps, "step": step, "t": times, "brightness": bright, "saturation": sat, "diff": diff}


# ------------------------------------------------------------------ shots

def detect_shots(path: Path, duration: float) -> list[tuple[float, float]]:
    try:
        from scenedetect import AdaptiveDetector, detect

        scenes = detect(str(path), AdaptiveDetector())
        shots = [(s.get_seconds(), e.get_seconds()) for s, e in scenes]
    except Exception as e:  # pragma: no cover
        print(f"  (scenedetect lỗi: {e}; coi cả video là 1 shot)")
        shots = []
    return shots or [(0.0, duration)]


def _window(stats: dict, key: str, a: float, b: float) -> list[float]:
    t = stats["t"]
    return [v for ti, v in zip(t, stats[key]) if a <= ti <= b]


def classify_cut(stats: dict, t: float) -> str:
    """'cut' (hard), 'gradual' (fade/dissolve) or 'flash' — heuristic from the diff profile."""
    d = _window(stats, "diff", t - 0.5, t + 0.5)
    b = _window(stats, "brightness", t - 0.5, t + 0.5)
    if not d:
        return "cut"
    s = _window(stats, "saturation", t - 0.5, t + 0.5)
    if b and s and any(bv > 225 and sv < 35 for bv, sv in zip(b, s)) and max(b) - min(b) > 70:
        return "flash"  # near-white, desaturated frame around the cut
    total = sum(d) or 1.0
    return "cut" if max(d) / total > 0.4 else "gradual"


def shot_motion(stats: dict, a: float, b: float) -> float:
    d = _window(stats, "diff", a + 0.15, b - 0.15)
    return round(statistics.median(d), 2) if d else 0.0


def edge_fades(stats: dict) -> dict:
    b, t = stats["brightness"], stats["t"]
    if len(b) < 4:
        return {"fade_in_from_black": False, "fade_out_to_black": False}
    return {"fade_in_from_black": b[0] < 20 and max(b[: max(2, len(b) // 20)]) > 40,
            "fade_out_to_black": b[-1] < 20 and max(b[-max(2, len(b) // 20):]) > 40}


# ------------------------------------------------------------------ audio

def transcribe(path: Path, work: Path, model_name: str = "small", language: str | None = None) -> dict:
    wav = work / "audio16k.wav"
    if not wav.exists() and not extract_audio_wav(path, wav, 16000):
        return {"available": False, "reason": "video không có âm thanh"}
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return {"available": False, "reason": "chưa cài faster-whisper"}
    # Pass decoded samples instead of a path: faster-whisper's own decoder (PyAV) breaks on newer PyAV.
    import soundfile as sf

    audio, sr = sf.read(str(wav), dtype="float32")
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != 16000:
        return {"available": False, "reason": f"wav phải là 16 kHz (đang {sr})"}
    model = None
    last = None
    for device, ctype in (("cuda", "float16"), ("cpu", "int8")):
        try:
            model = WhisperModel(model_name, device=device, compute_type=ctype)
            segs, info = model.transcribe(audio, language=language, word_timestamps=True, vad_filter=True)
            segments = []
            for s in segs:  # generator: errors (e.g. missing CUDA DLLs) surface here
                segments.append({
                    "start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)}
                              for w in (s.words or [])],
                })
            return {"available": True, "model": model_name, "device": device, "language": info.language,
                    "segments": segments}
        except Exception as e:
            last = e
            continue
    return {"available": False, "reason": f"whisper lỗi: {last}"}


def beats(path: Path, work: Path) -> dict:
    wav = work / "audio22k.wav"
    if not wav.exists() and not extract_audio_wav(path, wav, 22050):
        return {"available": False, "reason": "video không có âm thanh"}
    try:
        import librosa
    except ImportError:
        return {"available": False, "reason": "chưa cài librosa"}
    y, sr = librosa.load(str(wav), sr=22050, mono=True)
    if len(y) < sr:
        return {"available": False, "reason": "âm thanh quá ngắn"}
    tempo, frames = librosa.beat.beat_track(y=y, sr=sr)
    bt = librosa.frames_to_time(frames, sr=sr).tolist()
    rms = librosa.feature.rms(y=y)[0]
    return {"available": True, "bpm": round(float(np.atleast_1d(tempo)[0]), 1),
            "beats": [round(b, 3) for b in bt], "loudness_rms_mean": round(float(rms.mean()), 4)}


def beat_alignment(cuts: list[float], beat_times: list[float], tol: float = 0.1) -> dict | None:
    if not cuts or len(beat_times) < 4:
        return None
    bt = np.array(beat_times)
    hits = sum(1 for c in cuts if np.min(np.abs(bt - c)) <= tol)
    interval = float(np.median(np.diff(bt)))
    chance = min(1.0, 2 * tol / interval) if interval > 0 else 0
    return {"cuts_on_beat_ratio": round(hits / len(cuts), 2), "random_chance_ratio": round(chance, 2),
            "beat_interval": round(interval, 3)}


def speech_ratio(tr: dict, duration: float) -> float:
    if not tr.get("available") or not duration:
        return 0.0
    return round(sum(s["end"] - s["start"] for s in tr["segments"]) / duration, 2)


def text_in(tr: dict, a: float, b: float) -> str:
    if not tr.get("available"):
        return ""
    return " ".join(s["text"] for s in tr["segments"] if s["end"] > a and s["start"] < b).strip()


def stats_summary(values: list[float]) -> dict:
    if not values:
        return {}
    return {"count": len(values), "mean": round(statistics.mean(values), 2),
            "median": round(statistics.median(values), 2), "min": round(min(values), 2),
            "max": round(max(values), 2)}


def media_info(path: Path) -> dict:
    return probe(path).to_dict()
