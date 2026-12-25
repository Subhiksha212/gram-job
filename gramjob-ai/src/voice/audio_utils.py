"""Audio decoding, noise assessment, preprocessing, and privacy helpers for GramJob Voice AI.

Supports common containers (.wav, .mp3, .m4a, .ogg, .flac, .webm) in memory using
`soundfile` and `av` (PyAV) without requiring a separate system FFmpeg installation.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
from pathlib import Path
import re
from typing import Any

import numpy as np

TARGET_SAMPLE_RATE = 16000

_PHONE_PATTERN = re.compile(r"\b(?:\+?91[-\s]?)?[6-9]\d{9}\b")
_AADHAAR_PATTERN = re.compile(r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b")
_EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


@dataclass(frozen=True)
class AudioQualityReport:
    """Signal quality diagnostics used to guard STT against silence, clipping, or noise."""

    duration_seconds: float
    sample_rate: int
    rms_level: float
    peak_level: float
    estimated_snr_db: float
    speech_activity_ratio: float
    is_too_short: bool
    is_silent: bool
    is_clipped: bool
    is_noisy: bool
    warning_reason: str | None = None


def _resample_linear(audio: np.ndarray, orig_sr: int, target_sr: int = TARGET_SAMPLE_RATE) -> np.ndarray:
    """Resample 1D float32 audio cleanly without requiring extra heavy packages."""
    if orig_sr == target_sr or audio.size == 0:
        return audio.astype(np.float32, copy=False)
    ratio = float(target_sr) / float(orig_sr)
    out_len = max(1, int(round(audio.shape[0] * ratio)))
    x_old = np.linspace(0.0, 1.0, num=audio.shape[0], endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=out_len, endpoint=False)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def decode_audio_to_float32(
    audio_input: str | Path | bytes | np.ndarray,
    *,
    sample_rate: int | None = None,
    target_sr: int = TARGET_SAMPLE_RATE,
) -> tuple[np.ndarray, int]:
    """Decode audio file path, raw bytes, or NumPy array into mono float32 at `target_sr`."""
    if isinstance(audio_input, np.ndarray):
        arr = np.asarray(audio_input, dtype=np.float32)
        if arr.ndim > 1:
            arr = arr.mean(axis=1 if arr.shape[1] <= 8 else 0)
        if np.max(np.abs(arr)) > 1.5 and arr.dtype != np.float32:
            arr = arr / 32768.0
        arr = np.clip(arr, -1.0, 1.0).astype(np.float32)
        sr = sample_rate or target_sr
        return _resample_linear(arr, sr, target_sr), target_sr

    # Try soundfile first for fast lossless WAV/FLAC/OGG decoding
    if isinstance(audio_input, (str, Path)):
        path = Path(audio_input)
        if not path.exists():
            raise FileNotFoundError(f"Audio file not found: {path}")
        raw_bytes = path.read_bytes()
    elif isinstance(audio_input, (bytes, bytearray)):
        raw_bytes = bytes(audio_input)
    else:
        raise TypeError(f"Unsupported audio_input type: {type(audio_input)!r}")

    if not raw_bytes:
        return np.zeros(0, dtype=np.float32), target_sr

    try:
        import soundfile as sf

        data, orig_sr = sf.read(io.BytesIO(raw_bytes), dtype="float32", always_2d=False)
        arr = np.asarray(data, dtype=np.float32)
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        return _resample_linear(arr, int(orig_sr), target_sr), target_sr
    except Exception:
        pass

    # Fallback to PyAV (supports MP3, M4A, AAC, OGG, Opus, WebM, WAV without external ffmpeg binary)
    try:
        import av

        with av.open(io.BytesIO(raw_bytes)) as container:
            audio_streams = [s for s in container.streams if s.type == "audio"]
            if not audio_streams:
                raise ValueError("No audio stream found in input media.")
            resampler = av.AudioResampler(format="flt", layout="mono", rate=target_sr)
            chunks: list[np.ndarray] = []
            for frame in container.decode(audio_streams[0]):
                resampled = resampler.resample(frame)
                frames = resampled if isinstance(resampled, list) else [resampled]
                for rf in frames:
                    if rf is not None:
                        chunks.append(rf.to_ndarray().reshape(-1))
            if not chunks:
                return np.zeros(0, dtype=np.float32), target_sr
            arr = np.concatenate(chunks).astype(np.float32)
            return np.clip(arr, -1.0, 1.0), target_sr
    except Exception as exc:
        raise ValueError(f"Could not decode audio input in supported formats: {exc}") from exc


def assess_audio_quality(audio: np.ndarray, sample_rate: int = TARGET_SAMPLE_RATE) -> AudioQualityReport:
    """Measure duration, RMS, clipping, frame SNR, and speech-activity ratio."""
    arr = np.asarray(audio, dtype=np.float32).reshape(-1)
    n = int(arr.size)
    duration = float(n) / float(max(1, sample_rate))
    if n == 0:
        return AudioQualityReport(
            duration_seconds=0.0,
            sample_rate=sample_rate,
            rms_level=0.0,
            peak_level=0.0,
            estimated_snr_db=0.0,
            speech_activity_ratio=0.0,
            is_too_short=True,
            is_silent=True,
            is_clipped=False,
            is_noisy=False,
            warning_reason="empty_audio",
        )

    rms = float(np.sqrt(np.mean(arr * arr)))
    peak = float(np.max(np.abs(arr)))
    clipped_ratio = float(np.mean(np.abs(arr) >= 0.995))

    # Frame-level energy analysis (25 ms frames)
    frame_len = max(160, int(0.025 * sample_rate))
    num_frames = max(1, n // frame_len)
    trimmed = arr[: num_frames * frame_len].reshape(num_frames, frame_len)
    frame_rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)

    noise_floor = float(np.percentile(frame_rms, 15))
    signal_peak_rms = float(np.percentile(frame_rms, 90))
    snr_db = float(20.0 * np.log10(max(signal_peak_rms, 1e-6) / max(noise_floor, 1e-6)))

    active_thresh = max(0.008, noise_floor * 2.2)
    speech_ratio = float(np.mean(frame_rms >= active_thresh))

    is_too_short = duration < 0.35
    is_silent = rms < 0.003 or peak < 0.015
    is_clipped = clipped_ratio > 0.03
    is_noisy = (not is_silent) and (snr_db < 6.0 or (noise_floor > 0.05 and snr_db < 10.0))

    warning_reason = None
    if is_silent:
        warning_reason = "silent_or_very_quiet_audio"
    elif is_too_short:
        warning_reason = "audio_too_short"
    elif is_noisy:
        warning_reason = "high_background_noise"
    elif is_clipped:
        warning_reason = "audio_clipped"

    return AudioQualityReport(
        duration_seconds=round(duration, 3),
        sample_rate=sample_rate,
        rms_level=round(rms, 5),
        peak_level=round(peak, 5),
        estimated_snr_db=round(snr_db, 2),
        speech_activity_ratio=round(speech_ratio, 3),
        is_too_short=is_too_short,
        is_silent=is_silent,
        is_clipped=is_clipped,
        is_noisy=is_noisy,
        warning_reason=warning_reason,
    )


def preprocess_audio_for_stt(audio: np.ndarray, sample_rate: int = TARGET_SAMPLE_RATE) -> np.ndarray:
    """Apply DC removal, gentle high-pass filtering, and soft peak normalization."""
    arr = np.asarray(audio, dtype=np.float32).reshape(-1)
    if arr.size == 0:
        return arr
    # Remove DC offset
    centered = arr - float(np.mean(arr))
    # First-order high-pass filter (~60 Hz cutoff at 16 kHz) removes rumble without distorting speech
    alpha = 0.975
    try:
        from scipy.signal import lfilter

        b = np.array([alpha, -alpha], dtype=np.float32)
        a = np.array([1.0, -alpha], dtype=np.float32)
        filtered = lfilter(b, a, centered).astype(np.float32)
    except Exception:
        filtered = np.empty_like(centered)
        filtered[0] = centered[0]
        for i in range(1, centered.shape[0]):
            filtered[i] = alpha * (filtered[i - 1] + centered[i] - centered[i - 1])

    peak = float(np.max(np.abs(filtered)))
    if peak > 0.01:
        target_peak = 0.85 if peak > 0.95 or peak < 0.25 else peak
        if target_peak != peak:
            filtered = filtered * (target_peak / peak)
    return np.clip(filtered, -1.0, 1.0).astype(np.float32)


def scrub_sensitive_text_for_speech(text: str) -> str:
    """Mask phone numbers, Aadhaar-like 12-digit numbers, and emails before TTS readout."""
    if not text:
        return ""
    cleaned = _EMAIL_PATTERN.sub("[email withheld]", str(text))
    cleaned = _AADHAAR_PATTERN.sub("[ID number withheld]", cleaned)
    cleaned = _PHONE_PATTERN.sub("[phone number withheld]", cleaned)
    return cleaned
