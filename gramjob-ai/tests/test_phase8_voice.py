"""Unit tests for Phase 8 Multilingual Voice AI (STT, TTS, Profile & Vacancy Extraction)."""

from __future__ import annotations

import io
from pathlib import Path
import sys
import wave

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.preprocessing.schemas import JobVacancy, MatchRecommendation
from src.voice.audio_utils import (
    TARGET_SAMPLE_RATE,
    assess_audio_quality,
    decode_audio_to_float32,
    preprocess_audio_for_stt,
    scrub_sensitive_text_for_speech,
)
from src.voice.language_manager import (
    GRAMJOB_VOICE_LANGUAGES,
    get_indic_conformer_dir,
    get_language_spec,
    get_licensing_audit,
    get_piper_voice_path,
    get_voice_models_root,
    get_voice_prompt,
    is_code_mixed_hint,
    normalize_language_code,
)
from src.voice.profile_extractor import extract_candidate_from_transcript, extract_vacancy_from_transcript
from src.voice.speech_to_text import (
    GramJobSpeechToText,
    compute_character_error_rate,
    compute_word_error_rate,
    get_default_stt_model_dir,
    measure_native_script_ratio,
)
from src.voice.text_to_speech import GramJobTextToSpeech, split_text_into_understandable_chunks


def test_language_registry_and_commercial_hindi_licensing() -> None:
    expected = {"ta", "hi", "te", "kn", "ml", "bn", "mr", "gu", "en"}
    assert set(GRAMJOB_VOICE_LANGUAGES.keys()) == expected
    assert normalize_language_code("Tamil") == "ta"
    assert normalize_language_code("ta-IN") == "ta"
    assert normalize_language_code("ta-en") == "ta"
    assert is_code_mixed_hint("ta-en") is True
    assert normalize_language_code("हिन्दी") == "hi"
    assert get_language_spec("Telugu").whisper_code == "te"

    # Commercial licensing check: Hindi default uses Kokoro-82M (Apache-2.0 weights), not non-commercial Piper rohan
    audit = get_licensing_audit()
    for code in expected:
        assert audit["tts_voices_by_language"][code]["commercial_use_allowed"] is True
        assert get_voice_prompt("consent_notice", code)
        assert get_voice_prompt("registration_intro", code)
    assert "Apache-2.0" in audit["tts_voices_by_language"]["hi"]["voice_weights_license"]
    assert "GPL-3.0" in audit["tts_runtimes"]["piper-tts (OHF-voice/piper1-gpl)"]["license"]


def test_privacy_consent_and_pii_scrubbing() -> None:
    stt = GramJobSpeechToText()
    dummy_audio = np.ones(TARGET_SAMPLE_RATE, dtype=np.float32) * 0.1
    denied = stt.transcribe(dummy_audio, language_hint="ta", consent_granted=False, sample_rate=TARGET_SAMPLE_RATE)
    assert denied.status == "consent_required"
    assert denied.text == ""
    assert denied.raw_audio_retained is False
    assert "சம்மதிக்கிறீர்களா" in (denied.clarification_prompt or "")

    scrubbed = scrub_sensitive_text_for_speech(
        "Call 9876543210 or share Aadhaar 1234 5678 9012 or mail worker@example.com for Villupuram job."
    )
    assert "9876543210" not in scrubbed
    assert "1234 5678 9012" not in scrubbed
    assert "worker@example.com" not in scrubbed
    assert "Villupuram" in scrubbed


def test_audio_quality_and_silent_or_uncertain_speech_guards() -> None:
    silent = np.zeros(TARGET_SAMPLE_RATE, dtype=np.float32)
    rep_silent = assess_audio_quality(silent, TARGET_SAMPLE_RATE)
    assert rep_silent.is_silent is True

    stt = GramJobSpeechToText()
    silent_res = stt.transcribe(silent, language_hint="en", consent_granted=True, sample_rate=TARGET_SAMPLE_RATE)
    assert silent_res.status == "needs_repeat"
    assert silent_res.needs_repeat is True
    assert silent_res.needs_confirmation is True

    class _LowConfSeg:
        start = 0.0
        end = 1.5
        text = "garbled unclear words"
        avg_logprob = -1.65
        no_speech_prob = 0.40

    class _LowConfInfo:
        language = "ta"
        language_probability = 0.45

    class _FakeLowConfEngine:
        def transcribe(self, *args, **kwargs):
            return [_LowConfSeg()], _LowConfInfo()

    speech_wave = 0.25 * np.sin(2.0 * np.pi * 220.0 * np.linspace(0.0, 1.5, int(1.5 * TARGET_SAMPLE_RATE))).astype(np.float32)
    pre = preprocess_audio_for_stt(speech_wave, TARGET_SAMPLE_RATE)
    assert pre.shape == speech_wave.shape

    uncertain_stt = GramJobSpeechToText(backend_engine=_FakeLowConfEngine())
    res = uncertain_stt.transcribe(speech_wave, language_hint="ta", consent_granted=True, sample_rate=TARGET_SAMPLE_RATE)
    assert res.status in {"uncertain_transcript", "needs_repeat"}
    assert res.needs_repeat is True
    assert res.needs_confirmation is True


def test_candidate_voice_profile_extraction_never_invents_fields() -> None:
    spoken = "I am a farmer. I know harvesting and tractor operation. I am looking for daily-wage work near Villupuram."
    ext = extract_candidate_from_transcript(spoken, language="en")

    assert ext.raw_transcript == spoken
    assert ext.requires_confirmation is True
    assert "farming" in ext.practical_skills
    assert "harvesting" in ext.practical_skills
    assert "tractor operation" in ext.practical_skills
    assert "Agriculture and farming" in ext.preferred_job_categories
    assert "daily_wage" in ext.preferred_employment_types
    assert ext.village == "Villupuram"
    assert ext.state == "Tamil Nadu"
    assert ext.expected_salary_monthly_inr is None
    assert ext.experience_years is None
    assert ext.education_level is None

    with pytest.raises(ValueError):
        ext.to_candidate_profile("VC_1", confirmed=False)

    prof = ext.to_candidate_profile("VC_1", confirmed=True)
    assert prof.education_level == "none"
    assert prof.prefers_voice is True


def test_employer_voice_vacancy_extraction_and_confirmation_guard() -> None:
    spoken = "We need five hotel kitchen helpers near Villupuram. Salary is 700 rupees per day."
    vac_ext = extract_vacancy_from_transcript(spoken, language="en")

    assert vac_ext.raw_transcript == spoken
    assert vac_ext.num_vacancies == 5
    assert "kitchen helper" in vac_ext.required_skills
    assert vac_ext.category == "Hotel and catering"
    assert vac_ext.village_or_city == "Villupuram"
    assert vac_ext.daily_wage_inr == 700.0
    assert vac_ext.salary_monthly_inr is None
    assert vac_ext.employment_type == "daily_wage"
    assert vac_ext.publication_status == "pending_confirmation"
    assert vac_ext.employer_verified is False

    with pytest.raises(ValueError):
        vac_ext.to_job_vacancy("VJ_1", employer_confirmed=False)

    draft = vac_ext.to_job_vacancy("VJ_1", employer_confirmed=True, employer_verified=False)
    assert draft.employer_verified is False
    assert draft.posted_via_voice is True
    assert draft.num_vacancies == 5


def test_long_text_chunking_wer_cer_and_native_script_metric() -> None:
    long_text = (
        "Welcome to GramJob assisted registration. "
        "Please speak slowly and tell us your practical skills, expected wage, and nearby village or town, "
        "so we can find suitable local daily wage or full time employment without requiring certificates."
    )
    chunks = split_text_into_understandable_chunks(long_text, max_chars=90)
    assert len(chunks) >= 2
    assert all(len(c) <= 95 for c in chunks)
    assert compute_word_error_rate("I know tractor operation", "i know tractor operation.") == 0.0
    assert compute_character_error_rate("farmer", "farmer") == 0.0
    assert measure_native_script_ratio("నాకు వ్యవసాయం తెలుసు", "te") == 1.0
    assert measure_native_script_ratio("Devanagari देवनागरी", "te") == 0.0


def test_native_script_indic_stt_all_9_languages_and_code_mixed() -> None:
    assert get_default_stt_model_dir().exists()
    assert get_piper_voice_path("en").exists()
    assert (get_voice_models_root() / "tts" / "hi_kokoro" / "kokoro-v1_0.pth").exists()
    for code in ("ta", "hi", "te", "kn", "ml", "bn", "mr", "gu"):
        assert (get_indic_conformer_dir(code) / "model.int8.onnx").exists()

    tts = GramJobTextToSpeech()
    stt = GramJobSpeechToText()

    # Verify native script output (no Devanagari transliteration!) for all 9 target languages
    samples = {
        "en": "Hotel kitchen helper near Villupuram paying 700 rupees per day.",
        "ta": "விழுப்புரம் அருகே விவசாயம் வேலை.",
        "hi": "विल्लुपुरम के पास खेती और रसोई का काम।",
        "te": "నెల్లూరు దగ్గర వ్యవసాయం పని.",
        "kn": "ಹೊಸದುರ್ಗ ಹತ್ತಿರ ಕೃಷಿ ಕೆಲಸ.",
        "ml": "തൃശ്ശൂർ അടുത്ത് കൃഷി ജോലി.",
        "bn": "হাওড়া এলাকায় কারখানার কাজ।",
        "mr": "नागपूर जवळ कामाची संधी.",
        "gu": "સુરત પાસે ઘરકામની નોકરી.",
    }
    for code, sample in samples.items():
        tts_res = tts.synthesize(sample, language=code, speaking_speed=0.95)
        assert tts_res.commercial_use_allowed is True
        assert tts_res.duration_seconds > 0.3
        with wave.open(io.BytesIO(tts_res.wav_bytes), "rb") as wf:
            assert wf.getnchannels() == 1
            assert wf.getframerate() == tts_res.sample_rate

        stt_res = stt.transcribe(tts_res.wav_bytes, language_hint=code, consent_granted=True)
        assert stt_res.status == "ok"
        assert measure_native_script_ratio(stt_res.text, code) >= 0.85

    # Low-memory / optional IndicConformer fallback check -> runs cleanly with Whisper alone
    stt_low_ram = GramJobSpeechToText(enable_indic_conformer=False)
    fb_res = stt_low_ram.transcribe(tts.synthesize("tractor operation", language="en").wav_bytes, language_hint="en", consent_granted=True)
    assert fb_res.status == "ok"

    # Tamil-English code-mixed speech preservation test
    pause = np.zeros(int(0.12 * TARGET_SAMPLE_RATE), dtype=np.float32)
    for parts, expected_skill_id, expected_emp in [
        ([("ta", "எனக்கு"), ("en", "farming"), ("ta", "வேலை வேண்டும்")], "SKILL_AGRI_FARMING", None),
        ([("ta", "எனக்கு"), ("en", "factory job"), ("ta", "வேலை வேண்டும்")], "SKILL_FACTORY_PACKAGING_ASSEMBLY", None),
        ([("en", "I know tractor"), ("ta", "ஓட்டுவது")], "SKILL_AGRI_TRACTOR_MACHINERY", None),
        ([("ta", "எனக்கு"), ("en", "daily wage work"), ("ta", "வேலை வேண்டும்")], None, "daily_wage"),
    ]:
        segs = []
        for lc, txt in parts:
            wb = tts.synthesize(txt, language=lc, speaking_speed=0.95).wav_bytes
            a, _ = decode_audio_to_float32(wb, target_sr=TARGET_SAMPLE_RATE)
            segs.extend([a, pause])
        mixed_audio = np.concatenate(segs)
        tr_m = stt.transcribe(mixed_audio, language_hint="ta-en", consent_granted=True, sample_rate=TARGET_SAMPLE_RATE)
        assert tr_m.status == "ok"
        assert measure_native_script_ratio(tr_m.text, "ta") > 0.0
        assert measure_native_script_ratio(tr_m.text, "en") > 0.0
        ext_m = extract_candidate_from_transcript(tr_m.text, language="ta")
        if expected_skill_id:
            assert expected_skill_id in ext_m.canonical_skills
        if expected_emp:
            assert expected_emp in ext_m.preferred_employment_types

    # Warm vs slow/fast speed + FLAC/OGG format + job/recommendation readout
    slow_res = tts.synthesize("Short daily wage check.", language="en", speaking_speed=0.75)
    fast_res = tts.synthesize("Short daily wage check.", language="en", speaking_speed=1.35)
    assert slow_res.duration_seconds > fast_res.duration_seconds

    arr, sr = decode_audio_to_float32(slow_res.wav_bytes)
    import soundfile as sf
    for fmt in ("FLAC", "OGG"):
        fb = io.BytesIO()
        sf.write(fb, arr, sr, format=fmt)
        d_arr, d_sr = decode_audio_to_float32(fb.getvalue())
        assert d_sr == TARGET_SAMPLE_RATE and d_arr.size > 0

    job = JobVacancy(
        job_id="J_TTS",
        title="Farm Harvesting Worker",
        description="Seasonal paddy harvesting in Villupuram.",
        category="Agriculture and farming",
        required_skills=["harvesting"],
        village_or_city="Villupuram",
        state="Tamil Nadu",
        daily_wage_inr=650,
    )
    assert "650" in tts.read_job_vacancy(job, language="en").text_spoken
    rec = MatchRecommendation(
        candidate_id="C1",
        job_id="J_TTS",
        matching_score=91.0,
        matching_skills=["harvesting"],
        missing_required_skills=[],
        location_compatibility="same_district",
        employment_type_compatibility="exact_match",
        explanation="Score 91/100",
        read_aloud_summary="Farm Harvesting Worker in Villupuram. Pay is 650 rupees per day.",
    )
    assert tts.read_recommendation(rec, language="en").duration_seconds > 0.5
    assert tts.read_registration_instructions(language="ta").duration_seconds > 1.0
