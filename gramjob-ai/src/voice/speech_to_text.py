"""Consent-aware, offline multilingual Speech-to-Text (STT) for GramJob.

Supports two complementary commercial-permitted MIT offline ASR paths on CPU:
1. **AI4Bharat IndicConformer INT8 ONNX** (`OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-*-onnx`,
   MIT license, ~137.7 MB per language) via `onnx_asr` for native Unicode scripts across
   Telugu, Kannada, Malayalam, Bengali, Gujarati, Tamil, Hindi, and Marathi.
2. **Faster-Whisper Small INT8** (`Systran/faster-whisper-small`, MIT license) for English,
   automatic language identification, Tamil-English code-mixed speech, and low-RAM fallback.

Includes:
- Explicit consent enforcement (`consent_granted=True`) and zero permanent raw audio storage
- Bounded singleton LRU model caching + low-memory optional IndicConformer loading
- Frame-level acoustic confidence & noise/silence guards (never silently accepting uncertain speech)
- Code-mixed Tamil-English bilingual decoding with tail-speech recovery
- WER, CER, and native-script Unicode correctness evaluation helpers
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import gc
import math
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Literal
import unicodedata

import numpy as np
import psutil

from src.voice.audio_utils import (
    AudioQualityReport,
    TARGET_SAMPLE_RATE,
    assess_audio_quality,
    decode_audio_to_float32,
    preprocess_audio_for_stt,
)
from src.voice.language_manager import (
    GRAMJOB_VOICE_LANGUAGES,
    get_indic_conformer_dir,
    get_voice_models_root,
    get_voice_prompt,
    is_code_mixed_hint,
    normalize_language_code,
)

_STT_MODEL_LOCK = threading.Lock()
_STT_MODEL_CACHE: dict[tuple[str, str, str], Any] = {}
_INDIC_MODEL_CACHE: OrderedDict[str, Any] = OrderedDict()
_MAX_INDIC_MODELS_IN_RAM = 1

_NATIVE_INDIC_CODES = ("te", "kn", "ml", "bn", "gu", "ta", "hi", "mr")
_WHISPER_TRANSLITERATION_PRONE_CODES = frozenset({"te", "kn", "ml", "bn", "gu"})

_DEFAULT_TA_EN_BILINGUAL_PROMPT = (
    "எனக்கு farming, factory job, tractor ஓட்டுவது, daily wage work வேலை வேண்டும். "
    "I know tractor, driving, tailoring, mason, cook, hotel kitchen helper வேலை."
)

# Unicode script ranges (base codepoint block) for verifying native-script outputs
_UNICODE_RANGES: dict[str, tuple[int, int]] = {
    "hi": (0x0900, 0x097F),  # Devanagari
    "mr": (0x0900, 0x097F),  # Devanagari
    "bn": (0x0980, 0x09FF),  # Bengali
    "gu": (0x0A80, 0x0AFF),  # Gujarati
    "ta": (0x0B80, 0x0BFF),  # Tamil
    "te": (0x0C00, 0x0C7F),  # Telugu
    "kn": (0x0C80, 0x0CFF),  # Kannada
    "ml": (0x0D00, 0x0D7F),  # Malayalam
    "en": (0x0041, 0x007A),  # Basic Latin letters (case-checked separately)
}

TranscriptionStatus = Literal[
    "ok",
    "consent_required",
    "needs_repeat",
    "uncertain_transcript",
]


@dataclass(frozen=True)
class TranscriptSegment:
    """Single decoded speech segment with confidence metrics."""

    start_sec: float
    end_sec: float
    text: str
    avg_logprob: float
    no_speech_prob: float


@dataclass(frozen=True)
class TranscriptionResult:
    """Structured STT output with confidence, language info, and repeat prompts."""

    status: TranscriptionStatus
    text: str
    detected_language_code: str | None
    detected_language_name: str | None
    language_probability: float
    confidence_score: float
    avg_no_speech_prob: float
    needs_confirmation: bool
    needs_repeat: bool
    clarification_prompt: str | None
    segments: list[TranscriptSegment] = field(default_factory=list)
    audio_quality: AudioQualityReport | None = None
    model_name: str = "Systran/faster-whisper-small"
    inference_latency_ms: float = 0.0
    raw_audio_retained: bool = False


def get_default_stt_model_dir() -> Path:
    return get_voice_models_root() / "stt" / "faster-whisper-small"


def _normalize_text_for_wer(text: str) -> str:
    """Unicode-safe normalization for computing WER/CER across Indian scripts and English."""
    norm = unicodedata.normalize("NFC", str(text or "")).lower().strip()
    cleaned_chars = []
    for ch in norm:
        cat = unicodedata.category(ch)
        if cat.startswith(("L", "N", "M")) or ch.isspace():
            cleaned_chars.append(ch)
        else:
            cleaned_chars.append(" ")
    return re.sub(r"\s+", " ", "".join(cleaned_chars)).strip()


def compute_word_error_rate(reference: str, hypothesis: str) -> float:
    """Compute Word Error Rate (WER) after Unicode-safe punctuation/whitespace normalization."""
    ref_clean = _normalize_text_for_wer(reference)
    hyp_clean = _normalize_text_for_wer(hypothesis)
    if not ref_clean:
        return 0.0 if not hyp_clean else 1.0
    try:
        from jiwer import wer

        return round(float(wer(ref_clean, hyp_clean)), 4)
    except Exception:
        ref_words = ref_clean.split()
        hyp_words = hyp_clean.split()
        m, n = len(ref_words), len(hyp_words)
        dp = list(range(n + 1))
        for i in range(1, m + 1):
            prev = dp[:]
            dp[0] = i
            for j in range(1, n + 1):
                cost = 0 if ref_words[i - 1] == hyp_words[j - 1] else 1
                dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev[j - 1] + cost)
        return round(float(dp[n]) / float(m), 4)


def compute_character_error_rate(reference: str, hypothesis: str) -> float:
    """Compute Character Error Rate (CER) after Unicode-safe normalization."""
    ref_clean = _normalize_text_for_wer(reference)
    hyp_clean = _normalize_text_for_wer(hypothesis)
    if not ref_clean:
        return 0.0 if not hyp_clean else 1.0
    try:
        from jiwer import cer

        return round(float(cer(ref_clean, hyp_clean)), 4)
    except Exception:
        m, n = len(ref_clean), len(hyp_clean)
        dp = list(range(n + 1))
        for i in range(1, m + 1):
            prev = dp[:]
            dp[0] = i
            for j in range(1, n + 1):
                cost = 0 if ref_clean[i - 1] == hyp_clean[j - 1] else 1
                dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev[j - 1] + cost)
        return round(float(dp[n]) / float(m), 4)


def measure_native_script_ratio(text: str, language_code: str) -> float:
    """Measure the fraction of alphabetic characters matching the expected native Unicode script."""
    code = normalize_language_code(language_code, default="en")
    if code not in _UNICODE_RANGES:
        return 0.0
    lo, hi = _UNICODE_RANGES[code]
    total_alpha = 0
    matched = 0
    for ch in str(text or ""):
        if ch.isalpha():
            total_alpha += 1
            cp = ord(ch)
            if code == "en":
                if (0x0041 <= cp <= 0x005A) or (0x0061 <= cp <= 0x007A):
                    matched += 1
            elif lo <= cp <= hi:
                matched += 1
    if total_alpha == 0:
        return 0.0
    return round(float(matched) / float(total_alpha), 4)


def _get_cached_whisper_model(
    model_path_or_name: str,
    device: str = "cpu",
    compute_type: str = "int8",
    cpu_threads: int = 4,
    local_files_only: bool = True,
) -> Any:
    """Load and cache `faster_whisper.WhisperModel` once per model configuration."""
    key = (model_path_or_name, device, compute_type)
    with _STT_MODEL_LOCK:
        model = _STT_MODEL_CACHE.get(key)
        if model is None:
            from faster_whisper import WhisperModel

            model = WhisperModel(
                model_path_or_name,
                device=device,
                compute_type=compute_type,
                cpu_threads=cpu_threads,
                local_files_only=local_files_only,
            )
            _STT_MODEL_CACHE[key] = model
        return model


def _get_cached_indic_conformer(lang_code: str, indic_dir: Path, cpu_threads: int = 4) -> Any:
    """Load and LRU-cache AI4Bharat IndicConformer INT8 ONNX via `onnx_asr`."""
    key = f"{lang_code}:{indic_dir.resolve()}"
    with _STT_MODEL_LOCK:
        if key in _INDIC_MODEL_CACHE:
            _INDIC_MODEL_CACHE.move_to_end(key)
            return _INDIC_MODEL_CACHE[key]
        import onnx_asr
        import onnxruntime as ort

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = max(1, int(cpu_threads))
        sess_opts.inter_op_num_threads = 1
        sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

        model = onnx_asr.load_model(
            "nemo-conformer-ctc",
            path=str(indic_dir),
            quantization="int8",
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        while len(_INDIC_MODEL_CACHE) >= _MAX_INDIC_MODELS_IN_RAM:
            _INDIC_MODEL_CACHE.popitem(last=False)
            gc.collect()
        _INDIC_MODEL_CACHE[key] = model
        return model


def clear_stt_caches() -> None:
    """Release cached STT models from memory (helpful on low-memory machines)."""
    with _STT_MODEL_LOCK:
        _INDIC_MODEL_CACHE.clear()
        _STT_MODEL_CACHE.clear()


def _detect_speech_end_seconds(audio: np.ndarray, sample_rate: int = TARGET_SAMPLE_RATE) -> float:
    """Estimate timestamp of last active speech frame using short-time RMS energy."""
    if audio.size == 0:
        return 0.0
    frame_len = max(160, int(0.025 * sample_rate))
    num_frames = audio.shape[0] // frame_len
    if num_frames == 0:
        return float(audio.shape[0]) / float(sample_rate)
    trimmed = audio[: num_frames * frame_len].reshape(num_frames, frame_len)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)
    noise_floor = float(np.percentile(rms, 15))
    thresh = max(0.010, noise_floor * 2.5)
    active = np.where(rms >= thresh)[0]
    if active.size == 0:
        return 0.0
    return round(float((int(active[-1]) + 1) * frame_len) / float(sample_rate), 3)


class GramJobSpeechToText:
    """Offline multilingual Speech-to-Text engine with IndicConformer + Whisper + consent guards."""

    def __init__(
        self,
        model_path_or_name: str | Path | None = None,
        *,
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int | None = None,
        min_confidence: float = 0.42,
        max_no_speech_prob: float = 0.65,
        local_files_only: bool = True,
        enable_indic_conformer: bool = True,
        low_memory_threshold_mb: float = 350.0,
        backend_engine: Any | None = None,
    ) -> None:
        default_dir = get_default_stt_model_dir()
        if model_path_or_name is None:
            self.model_path_or_name = str(default_dir if default_dir.exists() else "Systran/faster-whisper-small")
        else:
            self.model_path_or_name = str(model_path_or_name)
        self.device = device
        self.compute_type = compute_type
        self.cpu_threads = int(cpu_threads or min(4, max(1, os.cpu_count() or 4)))
        self.min_confidence = float(min_confidence)
        self.max_no_speech_prob = float(max_no_speech_prob)
        self.local_files_only = local_files_only
        self.enable_indic_conformer = enable_indic_conformer
        self.low_memory_threshold_mb = float(low_memory_threshold_mb)
        self._injected_engine = backend_engine

    def _get_whisper_model(self) -> Any:
        if self._injected_engine is not None:
            return self._injected_engine
        return _get_cached_whisper_model(
            self.model_path_or_name,
            device=self.device,
            compute_type=self.compute_type,
            cpu_threads=self.cpu_threads,
            local_files_only=self.local_files_only,
        )

    def _indic_conformer_available(self, lang_code: str) -> Path | None:
        if not self.enable_indic_conformer or self._injected_engine is not None:
            return None
        if lang_code not in _NATIVE_INDIC_CODES:
            return None
        indic_dir = get_indic_conformer_dir(lang_code)
        if not (indic_dir / "model.int8.onnx").exists():
            return None
        # Optional low-RAM guard: skip loading new IndicConformer if already low on free system RAM
        key = f"{lang_code}:{indic_dir.resolve()}"
        if key not in _INDIC_MODEL_CACHE:
            avail_mb = psutil.virtual_memory().available / (1024.0 * 1024.0)
            if avail_mb < self.low_memory_threshold_mb:
                return None
        return indic_dir

    def _transcribe_indic_conformer(
        self,
        cleaned_audio: np.ndarray,
        sample_rate: int,
        lang_code: str,
        indic_dir: Path,
    ) -> tuple[str, float, float]:
        """Run AI4Bharat IndicConformer CTC INT8 ONNX via `recognize_batch` with token logprob confidence."""
        adapter = _get_cached_indic_conformer(lang_code, indic_dir, cpu_threads=self.cpu_threads)
        asr = adapter.asr
        waveforms = np.expand_dims(cleaned_audio.astype(np.float32), axis=0)
        waveforms_len = np.array([cleaned_audio.shape[0]], dtype=np.int64)
        res = next(asr.recognize_batch(waveforms, waveforms_len))
        text = str(getattr(res, "text", "") or "").strip()
        logprobs = [float(lp) for lp in (getattr(res, "logprobs", None) or [])]
        if text and logprobs:
            probs = [max(0.0, min(1.0, math.exp(lp))) for lp in logprobs]
            confidence = float(np.mean(probs))
            blank_ratio = 0.1
        else:
            confidence = 0.0
            blank_ratio = 1.0
        return text, confidence, blank_ratio

    def warmup(self, languages: list[str] | tuple[str, ...] = ("en",)) -> None:
        """Pre-load Whisper and/or IndicConformer models for fast warm inference."""
        _ = self._get_whisper_model()
        for lang in languages:
            code = normalize_language_code(lang)
            indic_dir = self._indic_conformer_available(code)
            if indic_dir is not None:
                _get_cached_indic_conformer(code, indic_dir, cpu_threads=self.cpu_threads)

    def _run_whisper(
        self,
        cleaned_audio: np.ndarray,
        *,
        whisper_lang: str | None,
        beam_size: int,
        domain_prompt: str | None,
    ) -> tuple[str, str | None, float, float, float, list[TranscriptSegment]]:
        model = self._get_whisper_model()
        raw_segments, info = model.transcribe(
            cleaned_audio,
            language=whisper_lang,
            task="transcribe",
            beam_size=beam_size,
            vad_filter=False,
            condition_on_previous_text=False,
            initial_prompt=domain_prompt,
        )

        segments_list: list[TranscriptSegment] = []
        texts: list[str] = []
        weighted_logprob_sum = 0.0
        weighted_nospeech_sum = 0.0
        total_dur = 0.0

        for seg in raw_segments:
            seg_text = str(getattr(seg, "text", "") or "").strip()
            start = float(getattr(seg, "start", 0.0))
            end = float(getattr(seg, "end", start + 0.5))
            dur = max(0.2, end - start)
            avg_lp = float(getattr(seg, "avg_logprob", -0.5))
            no_sp = float(getattr(seg, "no_speech_prob", 0.0))
            if seg_text:
                texts.append(seg_text)
            segments_list.append(
                TranscriptSegment(
                    start_sec=round(start, 2),
                    end_sec=round(end, 2),
                    text=seg_text,
                    avg_logprob=round(avg_lp, 4),
                    no_speech_prob=round(no_sp, 4),
                )
            )
            weighted_logprob_sum += avg_lp * dur
            weighted_nospeech_sum += no_sp * dur
            total_dur += dur

        full_text = " ".join(texts).strip()
        detected_raw = getattr(info, "language", None) or whisper_lang
        detected_prob = float(getattr(info, "language_probability", 1.0 if whisper_lang else 0.0))
        try:
            detected_code = normalize_language_code(detected_raw) if detected_raw else whisper_lang
        except ValueError:
            detected_code = detected_raw

        if total_dur > 0.0:
            mean_logprob = weighted_logprob_sum / total_dur
            mean_no_speech = weighted_nospeech_sum / total_dur
            token_prob = max(0.0, min(1.0, math.exp(mean_logprob)))
            confidence = token_prob * (1.0 - 0.55 * mean_no_speech)
        else:
            mean_no_speech = 1.0
            confidence = 0.0

        return full_text, detected_code, detected_prob, confidence, mean_no_speech, segments_list

    def transcribe(
        self,
        audio_input: str | Path | bytes | np.ndarray,
        *,
        language_hint: str | None = None,
        consent_granted: bool = False,
        sample_rate: int | None = None,
        domain_prompt: str | None = None,
        beam_size: int = 3,
        code_mix: bool = False,
        backend_preference: Literal["auto", "indic_conformer", "whisper"] = "auto",
    ) -> TranscriptionResult:
        """Transcribe audio in memory after verifying consent, audio quality, and script fidelity."""
        code_mix_requested = bool(code_mix or is_code_mixed_hint(language_hint))
        hint_code = normalize_language_code(language_hint) if language_hint else None
        prompt_lang = hint_code or "en"

        if not consent_granted:
            return TranscriptionResult(
                status="consent_required",
                text="",
                detected_language_code=hint_code,
                detected_language_name=(
                    GRAMJOB_VOICE_LANGUAGES[hint_code].english_name if hint_code in GRAMJOB_VOICE_LANGUAGES else None
                ),
                language_probability=0.0,
                confidence_score=0.0,
                avg_no_speech_prob=1.0,
                needs_confirmation=True,
                needs_repeat=False,
                clarification_prompt=get_voice_prompt("consent_notice", prompt_lang),
                model_name=Path(self.model_path_or_name).name,
                raw_audio_retained=False,
            )

        t0 = time.perf_counter()
        raw_audio, sr = decode_audio_to_float32(audio_input, sample_rate=sample_rate)
        quality = assess_audio_quality(raw_audio, sample_rate=sr)

        if quality.is_silent or quality.is_too_short:
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return TranscriptionResult(
                status="needs_repeat",
                text="",
                detected_language_code=hint_code,
                detected_language_name=(
                    GRAMJOB_VOICE_LANGUAGES[hint_code].english_name if hint_code in GRAMJOB_VOICE_LANGUAGES else None
                ),
                language_probability=0.0,
                confidence_score=0.0,
                avg_no_speech_prob=1.0,
                needs_confirmation=True,
                needs_repeat=True,
                clarification_prompt=get_voice_prompt("repeat_unclear", prompt_lang),
                audio_quality=quality,
                model_name=Path(self.model_path_or_name).name,
                inference_latency_ms=latency_ms,
                raw_audio_retained=False,
            )

        cleaned_audio = preprocess_audio_for_stt(raw_audio, sample_rate=sr)

        # Route 1: Monolingual IndicConformer INT8 ONNX (native Unicode script for all 8 Indic languages)
        use_indic_direct = (
            not code_mix_requested
            and backend_preference in ("auto", "indic_conformer")
            and hint_code in _NATIVE_INDIC_CODES
            and self._indic_conformer_available(hint_code) is not None
        )
        if use_indic_direct:
            indic_dir = self._indic_conformer_available(hint_code)
            assert indic_dir is not None
            try:
                full_text, conf, blank_ratio = self._transcribe_indic_conformer(
                    cleaned_audio, sr, hint_code, indic_dir
                )
                detected_code = hint_code
                detected_prob = 1.0
                mean_no_speech = round(max(0.0, min(1.0, blank_ratio * 0.5)), 4)
                model_used = f"ai4bharat-indicconformer-{hint_code}-onnx-int8"
                segments_list = [
                    TranscriptSegment(
                        start_sec=0.0,
                        end_sec=quality.duration_seconds,
                        text=full_text,
                        avg_logprob=round(math.log(max(conf, 1e-4)), 4),
                        no_speech_prob=mean_no_speech,
                    )
                ]
                return self._finalize_result(
                    full_text=full_text,
                    detected_code=detected_code,
                    detected_prob=detected_prob,
                    confidence=conf,
                    mean_no_speech=mean_no_speech,
                    segments_list=segments_list,
                    quality=quality,
                    prompt_lang=prompt_lang,
                    model_used=model_used,
                    t0=t0,
                )
            except Exception:
                # Fall back seamlessly to Whisper if ONNX execution encounters an issue
                pass

        # Route 2: Tamil-English Code-Mixed Decoding (Whisper bilingual prompt + acoustic tail recovery)
        if code_mix_requested:
            eff_prompt = domain_prompt or _DEFAULT_TA_EN_BILINGUAL_PROMPT
            full_text, detected_code, detected_prob, confidence, mean_no_speech, segments_list = self._run_whisper(
                cleaned_audio,
                whisper_lang="ta",
                beam_size=beam_size,
                domain_prompt=eff_prompt,
            )
            # Recover trailing Tamil audio if Whisper stops early on an English-first mixed clip
            speech_end = _detect_speech_end_seconds(cleaned_audio, sr)
            covered_end = segments_list[-1].end_sec if segments_list else 0.0
            if (speech_end - covered_end) >= 0.45:
                tail_start_idx = max(0, int((covered_end - 0.10) * sr))
                tail_audio = cleaned_audio[tail_start_idx:]
                ta_dir = self._indic_conformer_available("ta")
                if ta_dir is not None and tail_audio.size >= int(0.35 * sr):
                    try:
                        tail_txt, tail_conf, _ = self._transcribe_indic_conformer(tail_audio, sr, "ta", ta_dir)
                        if tail_txt and tail_txt not in full_text:
                            full_text = f"{full_text} {tail_txt}".strip()
                            confidence = max(confidence, 0.5 * (confidence + tail_conf))
                    except Exception:
                        pass

            return self._finalize_result(
                full_text=full_text,
                detected_code="ta-en",
                detected_prob=detected_prob,
                confidence=confidence,
                mean_no_speech=mean_no_speech,
                segments_list=segments_list,
                quality=quality,
                prompt_lang="ta",
                model_used=f"{Path(self.model_path_or_name).name}+code_mix_ta_en",
                t0=t0,
            )

        # Route 3: Faster-Whisper Small (English, Auto-Detect, or Low-RAM Fallback)
        whisper_lang = GRAMJOB_VOICE_LANGUAGES[hint_code].whisper_code if hint_code else None
        full_text, detected_code, detected_prob, confidence, mean_no_speech, segments_list = self._run_whisper(
            cleaned_audio,
            whisper_lang=whisper_lang,
            beam_size=beam_size,
            domain_prompt=domain_prompt,
        )

        # Auto-detected Indic script correction if Whisper detected te/kn/ml/bn/gu without an initial hint
        if (
            backend_preference == "auto"
            and detected_code in _WHISPER_TRANSLITERATION_PRONE_CODES
            and self._indic_conformer_available(detected_code) is not None
        ):
            indic_dir = self._indic_conformer_available(detected_code)
            assert indic_dir is not None
            try:
                ic_text, ic_conf, ic_blank = self._transcribe_indic_conformer(cleaned_audio, sr, detected_code, indic_dir)
                if ic_text:
                    return self._finalize_result(
                        full_text=ic_text,
                        detected_code=detected_code,
                        detected_prob=detected_prob,
                        confidence=ic_conf,
                        mean_no_speech=round(min(1.0, ic_blank * 0.5), 4),
                        segments_list=segments_list,
                        quality=quality,
                        prompt_lang=detected_code,
                        model_used=f"ai4bharat-indicconformer-{detected_code}-onnx-int8",
                        t0=t0,
                    )
            except Exception:
                pass

        return self._finalize_result(
            full_text=full_text,
            detected_code=detected_code,
            detected_prob=detected_prob,
            confidence=confidence,
            mean_no_speech=mean_no_speech,
            segments_list=segments_list,
            quality=quality,
            prompt_lang=prompt_lang,
            model_used=Path(self.model_path_or_name).name,
            t0=t0,
        )

    def _finalize_result(
        self,
        *,
        full_text: str,
        detected_code: str | None,
        detected_prob: float,
        confidence: float,
        mean_no_speech: float,
        segments_list: list[TranscriptSegment],
        quality: AudioQualityReport,
        prompt_lang: str,
        model_used: str,
        t0: float,
    ) -> TranscriptionResult:
        if quality.is_noisy:
            confidence *= 0.72
        if quality.is_clipped:
            confidence *= 0.85
        if not full_text:
            confidence = 0.0

        confidence = round(max(0.0, min(1.0, confidence)), 4)
        mean_no_speech = round(max(0.0, min(1.0, mean_no_speech)), 4)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        if detected_code == "ta-en":
            detected_name = "Tamil-English Mixed"
            resp_lang = "ta"
        elif detected_code in GRAMJOB_VOICE_LANGUAGES:
            detected_name = GRAMJOB_VOICE_LANGUAGES[detected_code].english_name
            resp_lang = detected_code
        else:
            detected_name = detected_code
            resp_lang = prompt_lang

        if not full_text or mean_no_speech > self.max_no_speech_prob or (quality.is_noisy and confidence < self.min_confidence):
            return TranscriptionResult(
                status="needs_repeat",
                text=full_text,
                detected_language_code=detected_code,
                detected_language_name=detected_name,
                language_probability=round(detected_prob, 4),
                confidence_score=confidence,
                avg_no_speech_prob=mean_no_speech,
                needs_confirmation=True,
                needs_repeat=True,
                clarification_prompt=get_voice_prompt("repeat_unclear", resp_lang),
                segments=segments_list,
                audio_quality=quality,
                model_name=model_used,
                inference_latency_ms=latency_ms,
                raw_audio_retained=False,
            )

        if confidence < self.min_confidence:
            return TranscriptionResult(
                status="uncertain_transcript",
                text=full_text,
                detected_language_code=detected_code,
                detected_language_name=detected_name,
                language_probability=round(detected_prob, 4),
                confidence_score=confidence,
                avg_no_speech_prob=mean_no_speech,
                needs_confirmation=True,
                needs_repeat=True,
                clarification_prompt=get_voice_prompt("repeat_unclear", resp_lang),
                segments=segments_list,
                audio_quality=quality,
                model_name=model_used,
                inference_latency_ms=latency_ms,
                raw_audio_retained=False,
            )

        return TranscriptionResult(
            status="ok",
            text=full_text,
            detected_language_code=detected_code,
            detected_language_name=detected_name,
            language_probability=round(detected_prob, 4),
            confidence_score=confidence,
            avg_no_speech_prob=mean_no_speech,
            needs_confirmation=True,
            needs_repeat=False,
            clarification_prompt=None,
            segments=segments_list,
            audio_quality=quality,
            model_name=model_used,
            inference_latency_ms=latency_ms,
            raw_audio_retained=False,
        )
