"""Multilingual language registry, model-license metadata, and accessible voice prompts.

Supports all 9 target GramJob languages:
Tamil, Hindi, Telugu, Kannada, Malayalam, Bengali, Marathi, Gujarati, and English.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LanguageSpec:
    """Language configuration for STT, TTS, and accessible e-Sevai prompts."""

    iso_code: str
    english_name: str
    native_name: str
    whisper_code: str
    piper_repo_prefix: str
    piper_voice_id: str
    piper_model_license: str
    piper_commercial_ok: bool
    aliases: tuple[str, ...]
    tts_backend: str = "piper"
    tts_voice_id: str | None = None
    tts_model_license: str | None = None
    tts_commercial_ok: bool | None = None
    indic_conformer_repo: str | None = None


GRAMJOB_VOICE_LANGUAGES: dict[str, LanguageSpec] = {
    "ta": LanguageSpec(
        iso_code="ta",
        english_name="Tamil",
        native_name="தமிழ்",
        whisper_code="ta",
        piper_repo_prefix="ta/ta_IN/google/medium/ta_IN-google-medium",
        piper_voice_id="ta_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-65)",
        piper_commercial_ok=True,
        aliases=("ta", "ta-in", "ta_in", "tam", "tamil", "தமிழ்"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-ta-onnx",
    ),
    "hi": LanguageSpec(
        iso_code="hi",
        english_name="Hindi",
        native_name="हिन्दी",
        whisper_code="hi",
        piper_repo_prefix="hi/hi_IN/rohan/medium/hi_IN-rohan-medium",
        piper_voice_id="hi_IN-rohan-medium",
        piper_model_license="IITM IndicTTS License (Research / Non-Commercial)",
        piper_commercial_ok=False,
        aliases=("hi", "hi-in", "hi_in", "hin", "hindi", "हिन्दी", "हिंदी"),
        tts_backend="kokoro",
        tts_voice_id="kokoro-82m:hf_alpha",
        tts_model_license="Apache-2.0 (hexgrad/Kokoro-82M weights; G2P uses espeakng-loader GPL-3.0-or-later)",
        tts_commercial_ok=True,
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-hi-onnx",
    ),
    "te": LanguageSpec(
        iso_code="te",
        english_name="Telugu",
        native_name="తెలుగు",
        whisper_code="te",
        piper_repo_prefix="te/te_IN/google/medium/te_IN-google-medium",
        piper_voice_id="te_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-66)",
        piper_commercial_ok=True,
        aliases=("te", "te-in", "te_in", "tel", "telugu", "తెలుగు"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-te-onnx",
    ),
    "kn": LanguageSpec(
        iso_code="kn",
        english_name="Kannada",
        native_name="ಕನ್ನಡ",
        whisper_code="kn",
        piper_repo_prefix="kn/kn_IN/google/medium/kn_IN-google-medium",
        piper_voice_id="kn_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-79)",
        piper_commercial_ok=True,
        aliases=("kn", "kn-in", "kn_in", "kan", "kannada", "ಕನ್ನಡ"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-kn-onnx",
    ),
    "ml": LanguageSpec(
        iso_code="ml",
        english_name="Malayalam",
        native_name="മലയാളം",
        whisper_code="ml",
        piper_repo_prefix="ml/ml_IN/google/medium/ml_IN-google-medium",
        piper_voice_id="ml_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-63)",
        piper_commercial_ok=True,
        aliases=("ml", "ml-in", "ml_in", "mal", "malayalam", "മലയാളം"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-ml-onnx",
    ),
    "bn": LanguageSpec(
        iso_code="bn",
        english_name="Bengali",
        native_name="বাংলা",
        whisper_code="bn",
        piper_repo_prefix="bn/bn_BD/google/medium/bn_BD-google-medium",
        piper_voice_id="bn_BD-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-37) + CMU Indic License",
        piper_commercial_ok=True,
        aliases=("bn", "bn-in", "bn_in", "bn-bd", "bn_bd", "ben", "bengali", "bangla", "বাংলা"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-bn-onnx",
    ),
    "mr": LanguageSpec(
        iso_code="mr",
        english_name="Marathi",
        native_name="मराठी",
        whisper_code="mr",
        piper_repo_prefix="mr/mr_IN/google/medium/mr_IN-google-medium",
        piper_voice_id="mr_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-64)",
        piper_commercial_ok=True,
        aliases=("mr", "mr-in", "mr_in", "mar", "marathi", "मराठी"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-mr-onnx",
    ),
    "gu": LanguageSpec(
        iso_code="gu",
        english_name="Gujarati",
        native_name="ગુજરાતી",
        whisper_code="gu",
        piper_repo_prefix="gu/gu_IN/google/medium/gu_IN-google-medium",
        piper_voice_id="gu_IN-google-medium",
        piper_model_license="CC BY-SA 4.0 (OpenSLR-78)",
        piper_commercial_ok=True,
        aliases=("gu", "gu-in", "gu_in", "guj", "gujarati", "ગુજરાતી"),
        indic_conformer_repo="OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-gu-onnx",
    ),
    "en": LanguageSpec(
        iso_code="en",
        english_name="English",
        native_name="English",
        whisper_code="en",
        piper_repo_prefix="en/en_US/libritts_r/medium/en_US-libritts_r-medium",
        piper_voice_id="en_US-libritts_r-medium",
        piper_model_license="CC BY 4.0 (OpenSLR-141)",
        piper_commercial_ok=True,
        aliases=("en", "en-in", "en_in", "en-us", "en_us", "en-gb", "en_gb", "eng", "english"),
    ),
}

_ALIAS_TO_CODE: dict[str, str] = {
    alias.lower(): spec.iso_code
    for spec in GRAMJOB_VOICE_LANGUAGES.values()
    for alias in spec.aliases
}


def normalize_language_code(language: str | None, default: str = "en") -> str:
    """Normalize a language name or locale code (e.g. 'Tamil', 'ta-IN', 'ta-en') to a canonical code."""
    if not language or not str(language).strip():
        return default
    key = str(language).strip().lower()
    if key in {"ta-en", "ta_en", "tanglish", "ta+en"}:
        return "ta"
    if key in _ALIAS_TO_CODE:
        return _ALIAS_TO_CODE[key]
    short = key.split("-")[0].split("_")[0]
    if short in _ALIAS_TO_CODE:
        return _ALIAS_TO_CODE[short]
    raise ValueError(
        f"Unsupported GramJob voice language '{language}'. "
        f"Supported: {sorted(GRAMJOB_VOICE_LANGUAGES.keys())}"
    )


def is_code_mixed_hint(language: str | None) -> bool:
    """Return True when the caller explicitly indicates Tamil-English mixed speech."""
    if not language:
        return False
    return str(language).strip().lower() in {"ta-en", "ta_en", "tanglish", "ta+en", "tamil-english"}


def get_language_spec(language: str | None, default: str = "en") -> LanguageSpec:
    """Return full LanguageSpec for a supported Indian language or English."""
    return GRAMJOB_VOICE_LANGUAGES[normalize_language_code(language, default=default)]


def get_voice_models_root() -> Path:
    return Path(__file__).resolve().parents[2] / "models" / "voice"


def get_piper_voice_path(language: str | None, models_root: Path | None = None) -> Path:
    """Resolve the expected local `.onnx` file path for a language's Piper voice."""
    spec = get_language_spec(language)
    root = models_root or get_voice_models_root()
    return root / "tts" / spec.iso_code / f"{spec.piper_repo_prefix}.onnx"


def get_indic_conformer_dir(language: str | None, models_root: Path | None = None) -> Path:
    """Resolve the local directory for a language's AI4Bharat IndicConformer INT8 ONNX model."""
    spec = get_language_spec(language)
    root = models_root or get_voice_models_root()
    return root / "stt" / "indicconformer" / spec.iso_code


def get_licensing_audit() -> dict[str, object]:
    """Return accurate per-model and per-runtime licensing details for privacy & legal compliance."""
    voices = {}
    for code, spec in GRAMJOB_VOICE_LANGUAGES.items():
        if spec.tts_backend == "kokoro":
            voices[code] = {
                "voice_id": spec.tts_voice_id,
                "voice_weights_license": spec.tts_model_license,
                "commercial_use_allowed": bool(spec.tts_commercial_ok),
                "non_commercial_fallback": {
                    "voice_id": spec.piper_voice_id,
                    "license": spec.piper_model_license,
                    "commercial_use_allowed": spec.piper_commercial_ok,
                },
            }
        else:
            voices[code] = {
                "voice_id": spec.piper_voice_id,
                "voice_weights_license": spec.piper_model_license,
                "commercial_use_allowed": spec.piper_commercial_ok,
            }
    return {
        "stt_models": {
            "Systran/faster-whisper-small": {"license": "MIT", "commercial_use_allowed": True},
            "OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-*-onnx": {
                "license": "MIT (converted from AI4Bharat IndicConformer MIT)",
                "commercial_use_allowed": True,
            },
        },
        "tts_runtimes": {
            "piper-tts (OHF-voice/piper1-gpl)": {
                "license": "GPL-3.0-or-later",
                "redistribution_obligation": "Distributing or modifying Piper binaries/linked espeak-ng code triggers GPL-3.0-or-later obligations; OpenSLR CC BY-SA 4.0 voices also require attribution & ShareAlike.",
            },
            "kokoro (hexgrad/Kokoro-82M) + espeakng-loader": {
                "model_and_python_package_license": "Apache-2.0",
                "g2p_dependency_license": "espeak-ng / espeakng-loader (GPL-3.0-or-later for non-English G2P)",
            },
        },
        "tts_voices_by_language": voices,
    }


# Accessible voice prompts (simple, respectful wording for e-Sevai and low-literacy users)
VOICE_PROMPTS: dict[str, dict[str, str]] = {
    "en": {
        "consent_notice": "Before we record your voice, please confirm you agree to process your speech for finding jobs. Your audio will not be permanently stored.",
        "repeat_unclear": "Sorry, your voice was unclear or noisy. Please speak slowly in a quiet place, or press repeat.",
        "confirm_profile": "Please listen to your extracted job profile details and confirm if everything is correct.",
        "registration_intro": "Welcome to GramJob. Tell us the work you know, the village or town where you can work, and whether you want daily wage, part-time, or full-time work. You can ask an e-Sevai centre operator for help anytime.",
        "application_guidance": "After you confirm a suitable job, GramJob sends an alert to your phone or your nearest e-Sevai centre with the employer location and wage details.",
    },
    "ta": {
        "consent_notice": "உங்கள் குரலைப் பதிவு செய்வதற்கு முன், வேலை தேடுவதற்காக உங்கள் பேச்சைச் செயலாக்க சம்மதிக்கிறீர்களா? உங்கள் ஒலிப்பதிவு நிரந்தரமாக சேமிக்கப்படாது.",
        "repeat_unclear": "மன்னிக்கவும், உங்கள் குரல் தெளிவாக இல்லை. அமைதியான இடத்தில் மெதுவாக மீண்டும் பேசவும்.",
        "confirm_profile": "உங்கள் வேலைத் தகவல்களைக் கேட்டு, அனைத்தும் சரியாக உள்ளதா என உறுதிப்படுத்தவும்.",
        "registration_intro": "கிராம்ஜாப் தளத்திற்கு நல்வரவு. உங்களுக்குத் தெரிந்த வேலை, வேலை செய்ய விரும்பும் ஊர், மற்றும் தினக்கூலி அல்லது முழுநேர வேலை விருப்பத்தைக் கூறுங்கள். இ-சேவை மைய உதவியையும் பெறலாம்.",
        "application_guidance": "பொருத்தமான வேலையை நீங்கள் உறுதி செய்தவுடன், முதலாளியின் ஊர் மற்றும் சம்பள விவரங்கள் உங்கள் தொலைபேசி அல்லது இ-சேவை மையத்திற்கு அனுப்பப்படும்.",
    },
    "hi": {
        "consent_notice": "आवाज़ रिकॉर्ड करने से पहले कृपया पुष्टि करें कि आप नौकरी खोजने के लिए अपनी आवाज़ प्रोसेस करने की अनुमति देते हैं। आपकी रिकॉर्डिंग स्थायी रूप से सेव नहीं की जाएगी।",
        "repeat_unclear": "माफ कीजिए, आपकी आवाज़ स्पष्ट नहीं थी। कृपया शांत जगह पर धीरे-धीरे दोबारा बोलें।",
        "confirm_profile": "कृपया अपनी निकाली गई नौकरी प्रोफ़ाइल सुनें और पुष्टि करें कि सब सही है।",
        "registration_intro": "ग्रामजॉब में आपका स्वागत है। कृपया बताएं कि आप कौन सा काम जानते हैं, किस गांव या शहर में काम करना चाहते हैं, और दैनिक वेतन या पूर्णकालिक काम चाहते हैं।",
        "application_guidance": "उपयुक्त नौकरी चुनने के बाद, नियोक्ता का स्थान और वेतन विवरण आपके फोन या ई-सेवा केंद्र पर भेजा जाएगा।",
    },
    "te": {
        "consent_notice": "మీ వాయిస్ రికార్డ్ చేయడానికి ముందు, ఉద్యోగాలు వెతకడానికి మీ మాటను ప్రాసెస్ చేయడానికి మీరు అంగీకరిస్తున్నారని నిర్ధారించండి. మీ ఆడియో శాశ్వతంగా నిల్వ చేయబడదు.",
        "repeat_unclear": "క్షమించండి, మీ వాయిస్ స్పష్టంగా వినిపించలేదు. దయచేసి నిశ్శబ్దంగా ఉన్న చోట నెమ్మదిగా మళ్లీ మాట్లాడండి.",
        "confirm_profile": "మీ ఉద్యోగ ప్రొఫైల్ వివరాలను విని, అన్నీ సరిగ్గా ఉన్నాయో లేదో నిర్ధారించండి.",
        "registration_intro": "గ్రామ్‌జాబ్‌కు స్వాగతం. మీకు తెలిసిన పని, పని చేయగల ఊరు మరియు రోజువారీ కూలీ లేదా పూర్తి సమయం పని గురించి చెప్పండి.",
        "application_guidance": "మీరు సరైన ఉద్యోగాన్ని నిర్ధారించిన తర్వాత, యజమాని వివరాలు మీ ఫోన్‌కు లేదా ఈ-సేవా కేంద్రానికి పంపబడతాయి.",
    },
    "kn": {
        "consent_notice": "ನಿಮ್ಮ ಧ್ವನಿಯನ್ನು ರೆಕಾರ್ಡ್ ಮಾಡುವ ಮೊದಲು, ಉದ್ಯೋಗ ಹುಡುಕಲು ನಿಮ್ಮ ಮಾತನ್ನು ಸಂಸ್ಕರಿಸಲು ನೀವು ಒಪ್ಪುತ್ತೀರಿ ಎಂದು ದೃಢೀಕರಿಸಿ. ನಿಮ್ಮ ಆಡಿಯೋವನ್ನು ಶಾಶ್ವತವಾಗಿ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ.",
        "repeat_unclear": "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ದಯವಿಟ್ಟು ಶಾಂತ ಸ್ಥಳದಲ್ಲಿ ನಿಧಾನವಾಗಿ ಮತ್ತೆ ಮಾತನಾಡಿ.",
        "confirm_profile": "ನಿಮ್ಮ ಉದ್ಯೋಗ ಪ್ರೊಫೈಲ್ ವಿವರಗಳನ್ನು ಕೇಳಿ ಮತ್ತು ಎಲ್ಲವೂ ಸರಿಯಾಗಿದೆಯೇ ಎಂದು ದೃಢೀಕರಿಸಿ.",
        "registration_intro": "ಗ್ರಾಮ್‌ಜಾಬ್‌ಗೆ ಸ್ವಾಗತ. ನಿಮಗೆ ತಿಳಿದಿರುವ ಕೆಲಸ, ಕೆಲಸ ಮಾಡುವ ಊರು ಮತ್ತು ದಿನಗೂಲಿ ಅಥವಾ ಪೂರ್ಣಾವಧಿ ಕೆಲಸದ ಬಗ್ಗೆ ಹೇಳಿ.",
        "application_guidance": "ನೀವು ಸೂಕ್ತವಾದ ಕೆಲಸವನ್ನು ದೃಢೀಕರಿಸಿದ ನಂತರ, ಉದ್ಯೋಗದಾತರ ವಿವರಗಳನ್ನು ನಿಮ್ಮ ಫೋನ್ ಅಥವಾ ಇ-ಸೇವಾ ಕೇಂದ್ರಕ್ಕೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ.",
    },
    "ml": {
        "consent_notice": "നിങ്ങളുടെ ശബ്ദം റെക്കോർഡ് ചെയ്യുന്നതിന് മുമ്പ്, ജോലി കണ്ടെത്തുന്നതിനായി ഇത് ഉപയോഗിക്കാൻ സമ്മതിക്കുന്നുണ്ടോ എന്ന് ഉറപ്പാക്കുക. നിങ്ങളുടെ ശബ്ദം സ്ഥിരമായി സൂക്ഷിക്കുന്നതല്ല.",
        "repeat_unclear": "ക്ഷമിക്കണം, നിങ്ങളുടെ ശബ്ദം വ്യക്തമല്ലായിരുന്നു. ദയവായി ശബ്ദമില്ലാത്ത സ്ഥലത്ത് പതുക്കെ വീണ്ടും പറയുക.",
        "confirm_profile": "നിങ്ങളുടെ ജോലി വിവരങ്ങൾ കേട്ട് എല്ലാം ശരിയാണോ എന്ന് ഉറപ്പാക്കുക.",
        "registration_intro": "ഗ്രാംജോബിലേക്ക് സ്വാഗതം. നിങ്ങൾക്ക് അറിയാവുന്ന ജോലി, ജോലി ചെയ്യേണ്ട സ്ഥലം, ദിവസക്കൂലി അല്ലെങ്കിൽ മുഴുവൻ സമയ ജോലി എന്നിവ പറയുക.",
        "application_guidance": "അനുയോജ്യമായ ജോലി ഉറപ്പിച്ചാൽ തൊഴിലുടമയുടെ വിവരങ്ങൾ നിങ്ങളുടെ ഫോണിലേക്കോ അക്ഷയ/ഇ-സേവാ കേന്ദ്രത്തിലേക്കോ അയയ്ക്കും.",
    },
    "bn": {
        "consent_notice": "আপনার ভয়েস রেকর্ড করার আগে অনুগ্রহ করে নিশ্চিত করুন যে আপনি কাজ খোঁজার জন্য আপনার কথা প্রসেস করতে সম্মত। আপনার অডিও স্থায়ীভাবে সংরক্ষণ করা হবে না।",
        "repeat_unclear": "দুঃখিত, আপনার কথা স্পষ্ট শোনা যায়নি। অনুগ্রহ করে শান্ত জায়গায় ধীরে আবার বলুন।",
        "confirm_profile": "অনুগ্রহ করে আপনার প্রোফাইলের তথ্য শুনে নিশ্চিত করুন সব ঠিক আছে কিনা।",
        "registration_intro": "গ্রামজবে স্বাগতম। আপনি কোন কাজ জানেন, কোন গ্রামে বা শহরে কাজ করতে চান এবং দৈনিক মজুরি না পূর্ণকালীন কাজ চান তা বলুন।",
        "application_guidance": "উপযুক্ত কাজ নিশ্চিত করার পর নিয়োগকর্তার ঠিকানা ও বেতনের তথ্য আপনার ফোনে বা ই-সেবা কেন্দ্রে পাঠানো হবে।",
    },
    "mr": {
        "consent_notice": "तुमचा आवाज रेकॉर्ड करण्यापूर्वी कृपया काम शोधण्यासाठी तुमचा आवाज वापरण्यास तुमची संमती आहे याची खात्री करा. तुमची ऑडिओ नोंद कायमस्वरूपी जतन केली जाणार नाही.",
        "repeat_unclear": "माफ करा, तुमचा आवाज स्पष्ट नव्हता. कृपया शांत ठिकाणी हळुवारपणे पुन्हा बोला.",
        "confirm_profile": "कृपया तुमच्या प्रोफाइलची माहिती ऐकून सर्व बरोबर असल्याची खात्री करा.",
        "registration_intro": "ग्रामजॉबमध्ये आपले स्वागत आहे. तुम्हाला कोणते काम येते, कोणत्या गावात काम हवे आहे आणि रोजंदारी किंवा पूर्णवेळ काम हवे का ते सांगा.",
        "application_guidance": "योग्य कामाची खात्री केल्यानंतर मालकाचा पत्ता आणि पगाराची माहिती तुमच्या फोनवर किंवा ई-सेवा केंद्रावर पाठवली जाईल.",
    },
    "gu": {
        "consent_notice": "તમારો અવાજ રેકોર્ડ કરતાં પહેલાં, કૃપા કરીને ખાતરી કરો કે નોકરી શોધવા માટે તમારા અવાજની પ્રક્રિયા કરવા તમે સંમત છો. તમારો ઓડિયો કાયમ માટે સાચવવામાં આવશે નહીં.",
        "repeat_unclear": "માફ કરશો, તમારો અવાજ સ્પષ્ટ નહોતો. કૃપા કરીને શાંત જગ્યાએ ધીમેથી ફરી બોલો.",
        "confirm_profile": "કૃપા કરીને તમારી પ્રોફાઇલની વિગતો સાંભળીને બધું સાચું છે કે નહીં તેની ખાતરી કરો.",
        "registration_intro": "ગ્રામજોબમાં આપનું સ્વાગત છે. તમને આવડતું કામ, કામ કરવાનું ગામ કે શહેર અને દૈનિક મજૂરી કે પૂર્ણ-સમયનું કામ જણાવો.",
        "application_guidance": "યોગ્ય નોકરીની ખાતરી કર્યા પછી માલિકની વિગતો તમારા ફોન અથવા ઈ-સેવા કેન્દ્ર પર મોકલવામાં આવશે.",
    },
}


def get_voice_prompt(prompt_key: str, language: str | None = "en") -> str:
    """Return an accessible, plain-language prompt in the requested language."""
    code = normalize_language_code(language, default="en")
    lang_prompts = VOICE_PROMPTS.get(code, VOICE_PROMPTS["en"])
    return lang_prompts.get(prompt_key, VOICE_PROMPTS["en"].get(prompt_key, ""))
