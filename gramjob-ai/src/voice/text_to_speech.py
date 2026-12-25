"""Offline multilingual Text-to-Speech (TTS) module for GramJob.

Uses Piper VITS ONNX voices (`piper_tts`, local CPU inference) across 9 languages:
Tamil, Hindi, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, and English.
Prioritizes clarity, configurable speaking speed, long-text chunking, PII scrubbing,
and simple e-Sevai / job-readout formatting without modifying matching or DB layers.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import io
from pathlib import Path
import re
import threading
import time
from typing import Any
import wave

import numpy as np

from src.preprocessing.schemas import JobVacancy, MatchRecommendation
from src.voice.audio_utils import scrub_sensitive_text_for_speech
from src.voice.language_manager import (
    get_language_spec,
    get_piper_voice_path,
    get_voice_models_root,
    get_voice_prompt,
    normalize_language_code,
)

_TTS_CACHE_LOCK = threading.Lock()
_TTS_VOICE_CACHE: OrderedDict[str, Any] = OrderedDict()
_KOKORO_CACHE: dict[str, Any] = {}
_MAX_CACHED_VOICES = 3


def clear_tts_caches() -> None:
    """Release cached Piper ONNX and Kokoro pipelines from CPU memory."""
    with _TTS_CACHE_LOCK:
        _TTS_VOICE_CACHE.clear()
        _KOKORO_CACHE.clear()


@dataclass(frozen=True)
class TTSResult:
    """Output artifact and timing/license metadata from speech synthesis."""

    language_code: str
    language_name: str
    voice_id: str
    voice_license: str
    commercial_use_allowed: bool
    speaking_speed: float
    text_spoken: str
    chunks_spoken: list[str]
    sample_rate: int
    duration_seconds: float
    inference_latency_ms: float
    wav_bytes: bytes
    output_path: str | None = None


def split_text_into_understandable_chunks(text: str, max_chars: int = 180) -> list[str]:
    """Split long announcements into short, clear spoken segments."""
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if not clean:
        return []

    # Respect English, Devanagari danda ("।"), and Tamil/Indic sentence boundaries
    sentences = [s.strip() for s in re.split(r"(?<=[.!?।])\s+", clean) if s.strip()]
    chunks: list[str] = []
    for sent in sentences:
        if len(sent) <= max_chars:
            chunks.append(sent)
            continue
        # Sub-split long sentences on commas/semicolons or word boundaries
        parts = [p.strip() for p in re.split(r"(?<=[,;:])\s+", sent) if p.strip()]
        buf = ""
        for part in parts:
            if not buf:
                buf = part
            elif len(buf) + 1 + len(part) <= max_chars:
                buf = f"{buf} {part}"
            else:
                chunks.append(buf)
                buf = part
        if buf:
            while len(buf) > max_chars:
                cut = buf.rfind(" ", 0, max_chars)
                if cut <= 0:
                    cut = max_chars
                chunks.append(buf[:cut].strip())
                buf = buf[cut:].strip()
            if buf:
                chunks.append(buf)
    return chunks


def _get_cached_piper_voice(onnx_path: Path) -> Any:
    key = str(onnx_path.resolve())
    with _TTS_CACHE_LOCK:
        if key in _TTS_VOICE_CACHE:
            _TTS_VOICE_CACHE.move_to_end(key)
            return _TTS_VOICE_CACHE[key]
        from piper_tts import PiperVoice

        voice = PiperVoice.load(str(onnx_path), use_cuda=False)
        _TTS_VOICE_CACHE[key] = voice
        while len(_TTS_VOICE_CACHE) > _MAX_CACHED_VOICES:
            _TTS_VOICE_CACHE.popitem(last=False)
        return voice


def _get_cached_kokoro_hindi(kokoro_dir: Path) -> Any:
    """Load and singleton-cache local Apache-2.0 Kokoro-82M Hindi pipeline offline."""
    key = str(kokoro_dir.resolve())
    with _TTS_CACHE_LOCK:
        cached = _KOKORO_CACHE.get(key)
        if cached is not None:
            return cached
        from kokoro import KModel, KPipeline

        kmodel = KModel(
            repo_id="hexgrad/Kokoro-82M",
            config=str(kokoro_dir / "config.json"),
            model=str(kokoro_dir / "kokoro-v1_0.pth"),
        ).to("cpu").eval()
        pipeline = KPipeline(lang_code="h", repo_id="hexgrad/Kokoro-82M", model=kmodel, device="cpu")
        _KOKORO_CACHE[key] = pipeline
        return pipeline


class GramJobTextToSpeech:
    """Offline multilingual TTS engine supporting speed control, chunking, and PII safety."""

    def __init__(
        self,
        models_root: str | Path | None = None,
        *,
        default_speed: float = 0.95,
        sentence_silence_sec: float = 0.25,
        scrub_pii: bool = True,
        allow_noncommercial_fallback: bool = False,
    ) -> None:
        self.models_root = Path(models_root) if models_root else get_voice_models_root()
        self.default_speed = float(default_speed)
        self.sentence_silence_sec = float(sentence_silence_sec)
        self.scrub_pii = scrub_pii
        self.allow_noncommercial_fallback = allow_noncommercial_fallback

    def synthesize(
        self,
        text: str,
        *,
        language: str | None = "en",
        speaking_speed: float | None = None,
        output_path: str | Path | None = None,
        max_chars_per_chunk: int = 180,
        repeat_count: int = 1,
    ) -> TTSResult:
        """Synthesize spoken WAV audio in memory (and optionally save to `output_path`)."""
        spec = get_language_spec(language, default="en")
        speed = max(0.5, min(2.0, float(speaking_speed if speaking_speed is not None else self.default_speed)))
        safe_text = scrub_sensitive_text_for_speech(text) if self.scrub_pii else str(text or "")
        chunks = split_text_into_understandable_chunks(safe_text, max_chars=max_chars_per_chunk)
        if not chunks:
            raise ValueError("Cannot synthesize empty text.")
        spoken_chunks = chunks * max(1, int(repeat_count))

        t0 = time.perf_counter()

        if spec.tts_backend == "kokoro":
            kokoro_dir = self.models_root / "tts" / "hi_kokoro"
            voice_pt = kokoro_dir / "voices" / "hf_alpha.pt"
            if (kokoro_dir / "kokoro-v1_0.pth").exists() and voice_pt.exists():
                pipeline = _get_cached_kokoro_hindi(kokoro_dir)
                sample_rate = 24000
                silence_samples = max(0, int(round(self.sentence_silence_sec * sample_rate)))
                silence_bytes = np.zeros(silence_samples, dtype=np.int16).tobytes()
                pcm_parts: list[bytes] = []
                for idx, chunk in enumerate(spoken_chunks):
                    for _, _, audio_tensor in pipeline(chunk, voice=str(voice_pt), speed=speed):
                        arr = audio_tensor.detach().cpu().numpy() if hasattr(audio_tensor, "detach") else np.asarray(audio_tensor, dtype=np.float32)
                        arr = np.clip(arr.reshape(-1), -1.0, 1.0)
                        pcm_parts.append((arr * 32767.0).astype(np.int16).tobytes())
                    if idx < len(spoken_chunks) - 1 and silence_bytes:
                        pcm_parts.append(silence_bytes)
                all_pcm = b"".join(pcm_parts)
                buf = io.BytesIO()
                with wave.open(buf, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(sample_rate)
                    wf.writeframes(all_pcm)
                wav_bytes = buf.getvalue()
                duration_sec = round(len(all_pcm) / float(2 * sample_rate), 3)
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                saved_path: str | None = None
                if output_path is not None:
                    out_file = Path(output_path)
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    out_file.write_bytes(wav_bytes)
                    saved_path = str(out_file)
                return TTSResult(
                    language_code=spec.iso_code,
                    language_name=spec.english_name,
                    voice_id=spec.tts_voice_id or "kokoro-82m:hf_alpha",
                    voice_license=spec.tts_model_license or "Apache-2.0",
                    commercial_use_allowed=bool(spec.tts_commercial_ok),
                    speaking_speed=speed,
                    text_spoken=safe_text,
                    chunks_spoken=spoken_chunks,
                    sample_rate=sample_rate,
                    duration_seconds=duration_sec,
                    inference_latency_ms=latency_ms,
                    wav_bytes=wav_bytes,
                    output_path=saved_path,
                )
            if not self.allow_noncommercial_fallback:
                raise FileNotFoundError(
                    f"Commercial Hindi Kokoro-82M weights not found at {kokoro_dir}, and non-commercial Piper fallback is disabled."
                )

        if not spec.piper_commercial_ok and not self.allow_noncommercial_fallback:
            raise PermissionError(
                f"Voice checkpoint '{spec.piper_voice_id}' has non-commercial license '{spec.piper_model_license}'."
            )

        onnx_path = get_piper_voice_path(spec.iso_code, self.models_root)
        if not onnx_path.exists():
            raise FileNotFoundError(
                f"Piper voice checkpoint for '{spec.english_name}' not found at {onnx_path}."
            )

        voice = _get_cached_piper_voice(onnx_path)
        from piper_tts.config import SynthesisConfig

        base_length = float(getattr(voice.config, "length_scale", 1.0) or 1.0)
        syn_cfg = SynthesisConfig(
            length_scale=round(base_length / speed, 4),
            sentence_silence=self.sentence_silence_sec,
            normalize_audio=True,
        )

        pcm_parts = []
        sample_rate = int(getattr(voice.config, "sample_rate", 22050))
        silence_samples = max(0, int(round(self.sentence_silence_sec * sample_rate)))
        silence_bytes = np.zeros(silence_samples, dtype=np.int16).tobytes()

        for idx, chunk in enumerate(spoken_chunks):
            for audio_chunk in voice.synthesize(chunk, syn_config=syn_cfg):
                sample_rate = int(audio_chunk.sample_rate)
                pcm_parts.append(audio_chunk.audio_int16_bytes)
            if idx < len(spoken_chunks) - 1 and silence_bytes:
                pcm_parts.append(silence_bytes)

        all_pcm = b"".join(pcm_parts)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(all_pcm)
        wav_bytes = buf.getvalue()

        duration_sec = round(len(all_pcm) / float(2 * max(1, sample_rate)), 3)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        saved_path = None
        if output_path is not None:
            out_file = Path(output_path)
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_bytes(wav_bytes)
            saved_path = str(out_file)

        return TTSResult(
            language_code=spec.iso_code,
            language_name=spec.english_name,
            voice_id=spec.piper_voice_id,
            voice_license=spec.piper_model_license,
            commercial_use_allowed=spec.piper_commercial_ok,
            speaking_speed=speed,
            text_spoken=safe_text,
            chunks_spoken=spoken_chunks,
            sample_rate=sample_rate,
            duration_seconds=duration_sec,
            inference_latency_ms=latency_ms,
            wav_bytes=wav_bytes,
            output_path=saved_path,
        )

    def read_job_vacancy(
        self,
        job: JobVacancy,
        *,
        language: str | None = "en",
        speaking_speed: float | None = None,
    ) -> TTSResult:
        """Read a job title, location, pay, and description clearly aloud."""
        place = job.village_or_city or job.district or job.state or "local area"
        pay = (
            f"Pay is {int(job.daily_wage_inr)} rupees per day."
            if job.daily_wage_inr
            else (f"Salary is {int(job.salary_monthly_inr)} rupees per month." if job.salary_monthly_inr else "")
        )
        script = f"{job.title} in {place}. {pay} {job.description}".strip()
        return self.synthesize(script, language=language, speaking_speed=speaking_speed)

    def read_recommendation(
        self,
        rec: MatchRecommendation,
        *,
        language: str | None = "en",
        speaking_speed: float | None = None,
    ) -> TTSResult:
        """Read a matching recommendation using its accessible read-aloud summary."""
        script = rec.read_aloud_summary or rec.explanation
        return self.synthesize(script, language=language, speaking_speed=speaking_speed)

    def read_registration_instructions(
        self,
        *,
        language: str | None = "en",
        speaking_speed: float | None = 0.90,
    ) -> TTSResult:
        """Speak simple registration instructions in the user's preferred language."""
        code = normalize_language_code(language, default="en")
        prompt = get_voice_prompt("registration_intro", code)
        return self.synthesize(prompt, language=code, speaking_speed=speaking_speed)

    def read_application_guidance(
        self,
        *,
        language: str | None = "en",
        speaking_speed: float | None = 0.90,
    ) -> TTSResult:
        """Speak job application and e-Sevai alert guidance in the user's preferred language."""
        code = normalize_language_code(language, default="en")
        prompt = get_voice_prompt("application_guidance", code)
        return self.synthesize(prompt, language=code, speaking_speed=speaking_speed)
