"""GramJob Phase 8: Independent Multilingual Voice AI package (STT, Profile Extraction, TTS)."""

from src.voice.audio_utils import (
    AudioQualityReport,
    assess_audio_quality,
    decode_audio_to_float32,
    preprocess_audio_for_stt,
    scrub_sensitive_text_for_speech,
)
from src.voice.language_manager import (
    GRAMJOB_VOICE_LANGUAGES,
    LanguageSpec,
    get_language_spec,
    get_licensing_audit,
    get_voice_prompt,
    normalize_language_code,
)
from src.voice.profile_extractor import (
    VoiceCandidateExtractionResult,
    VoiceVacancyExtractionResult,
    extract_candidate_from_transcript,
    extract_vacancy_from_transcript,
)
from src.voice.speech_to_text import (
    GramJobSpeechToText,
    TranscriptionResult,
    clear_stt_caches,
    compute_character_error_rate,
    compute_word_error_rate,
    measure_native_script_ratio,
)
from src.voice.text_to_speech import (
    GramJobTextToSpeech,
    TTSResult,
    clear_tts_caches,
)

__all__ = [
    "AudioQualityReport",
    "GRAMJOB_VOICE_LANGUAGES",
    "GramJobSpeechToText",
    "GramJobTextToSpeech",
    "LanguageSpec",
    "TTSResult",
    "TranscriptionResult",
    "VoiceCandidateExtractionResult",
    "VoiceVacancyExtractionResult",
    "assess_audio_quality",
    "clear_stt_caches",
    "clear_tts_caches",
    "compute_character_error_rate",
    "compute_word_error_rate",
    "decode_audio_to_float32",
    "extract_candidate_from_transcript",
    "extract_vacancy_from_transcript",
    "get_language_spec",
    "get_licensing_audit",
    "get_voice_prompt",
    "measure_native_script_ratio",
    "normalize_language_code",
    "preprocess_audio_for_stt",
    "scrub_sensitive_text_for_speech",
]
