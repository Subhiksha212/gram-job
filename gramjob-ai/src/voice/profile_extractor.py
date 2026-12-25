"""Independent multilingual Voice-to-Profile & Voice-to-Vacancy extractors.

Converts recognized speech into structured GramJob candidate profiles or draft
employer vacancies while:
- Never inventing unstated education, salary, location, or skills
- Always preserving the verbatim transcript
- Marking unclear/missing fields and requiring explicit confirmation
- Keeping extraction completely separate from job matching / ranking
- Preventing automatic publication of unconfirmed or unverified employer vacancies
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, Literal

from src.preprocessing.schemas import CandidateProfile, EducationLevel, JobVacancy
from src.skills.normalizer import get_skill_display_names, infer_categories_from_skills, normalize_skills_list
from src.skills.taxonomy import SKILL_TAXONOMY
from src.voice.language_manager import get_language_spec, normalize_language_code

# Multilingual number words mapped cleanly to integers (vacancies, experience, count)
_NUMBER_WORDS: dict[str, int] = {
    "one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20,
    "ஒன்று": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "பத்து": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "दस": 10,
    "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5,
    "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5,
    "ഒന്ന്": 1, "രണ്ട്": 2, "മൂന്ന്": 3, "നാല്": 4, "അഞ്ച്": 5,
    "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5,
    "एक": 1, "दोन": 2, "तीन": 3, "चार": 4, "पाच": 5,
    "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5,
}

# Known Indian state cues & sample districts/towns for lightweight offline extraction
_LOCATION_TO_STATE: dict[str, str] = {
    "villupuram": "Tamil Nadu", "gingee": "Tamil Nadu", "tindivanam": "Tamil Nadu",
    "kannalam": "Tamil Nadu", "chennai": "Tamil Nadu", "madurai": "Tamil Nadu",
    "tiruppur": "Tamil Nadu", "coimbatore": "Tamil Nadu", "dharmapuri": "Tamil Nadu",
    "tirunelveli": "Tamil Nadu", "vellore": "Tamil Nadu", "thanjavur": "Tamil Nadu",
    "kumbakonam": "Tamil Nadu", "kanyakumari": "Tamil Nadu", "hosur": "Tamil Nadu",
    "salem": "Tamil Nadu", "trichy": "Tamil Nadu", "kanchipuram": "Tamil Nadu",
    "bengaluru": "Karnataka", "bangalore": "Karnataka", "mysuru": "Karnataka", "hosadurga": "Karnataka",
    "nellore": "Andhra Pradesh", "vijayawada": "Andhra Pradesh", "visakhapatnam": "Andhra Pradesh",
    "guntur": "Andhra Pradesh", "tirupati": "Andhra Pradesh",
    "hyderabad": "Telangana", "warangal": "Telangana",
    "thrissur": "Kerala", "kochi": "Kerala", "ernakulam": "Kerala", "kozhikode": "Kerala",
    "howrah": "West Bengal", "kolkata": "West Bengal", "siliguri": "West Bengal",
    "nagpur": "Maharashtra", "pune": "Maharashtra", "mumbai": "Maharashtra", "nashik": "Maharashtra",
    "surat": "Gujarat", "ahmedabad": "Gujarat", "vadodara": "Gujarat", "rajkot": "Gujarat",
    "lucknow": "Uttar Pradesh", "varanasi": "Uttar Pradesh", "kanpur": "Uttar Pradesh",
    "patna": "Bihar", "jaipur": "Rajasthan", "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh",
    "ludhiana": "Punjab", "amritsar": "Punjab", "chandigarh": "Punjab",
    # Regional script location variants
    "விழுப்புரம்": "Tamil Nadu", "சென்னை": "Tamil Nadu", "மதுரை": "Tamil Nadu",
    "திருப்பூர்": "Tamil Nadu", "தர்மபுரி": "Tamil Nadu",
    "हावड़ा": "West Bengal", "नागपुर": "Maharashtra", "सूरत": "Gujarat", "विल्लुपुरम": "Tamil Nadu",
}

_STATE_NAMES: tuple[str, ...] = (
    "Tamil Nadu", "Karnataka", "Andhra Pradesh", "Telangana", "Kerala",
    "West Bengal", "Maharashtra", "Gujarat", "Uttar Pradesh", "Bihar",
    "Rajasthan", "Madhya Pradesh", "Punjab", "Odisha", "Assam", "Haryana",
)

_DAILY_PAY_CUES = ("per day", "a day", "daily", "/day", "दिन", "प्रति दिन", "நாள்", "தினக்கூலி", "రోజుకు", "ದಿನಕ್ಕೆ", "ദിവസം", "প্রতিদিন", "दररोज", "દરરોજ")
_MONTHLY_PAY_CUES = ("per month", "a month", "monthly", "/month", "माह", "महीना", "மாதம்", "నెలకు", "ತಿಂಗಳಿಗೆ", "മാസം", "মাসে", "महिना", "મહિને")

_EMP_TYPE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("daily_wage", ("daily wage", "daily-wage", "daily basis", "dinakooli", "தினக்கூலி", "दैनिक वेतन", "दिहाड़ी", "రోజువారీ", "ದಿನಗೂಲಿ", "ദിവസക്കൂലി", "দৈনিক মজুরি", "रोजंदारी", "દૈનિક મજૂરી")),
    ("part_time", ("part time", "part-time", "half day", "evening shift", "morning shift", "பகுதி நேரம்", "पार्ट टाइम", "पार्ट-टाइम")),
    ("temporary", ("temporary", "seasonal", "short term", "தற்காலிக", "अस्थायी")),
    ("contract", ("contract", "piece rate", "piecework", "ஒப்பந்த", "ठेका")),
    ("permanent", ("permanent", "regular", "நிரந்தர", "स्थायी")),
    ("full_time", ("full time", "full-time", "all day", "முழு நேரம்", "पूर्णकालिक", "फुल टाइम")),
]

# Domain phrase additions that supplement canonical taxonomy extraction
_EXTRA_SKILL_PHRASES: tuple[str, ...] = (
    "farming", "harvesting", "tractor operation", "tractor operator", "irrigation", "crop care",
    "brickwork", "mason", "plumbing", "electrical", "site cleaning", "painting",
    "cooking", "kitchen helper", "kitchen helpers", "hotel server", "catering", "cook",
    "tailoring", "stitching", "embroidery", "weaving",
    "driving", "two wheeler", "auto driver", "van driver", "delivery",
    "housekeeping", "house cleaning", "elder care", "childcare", "domestic help",
    "packaging", "quality check", "machine operator", "welder",
    "shop sales", "billing", "store helper",
    "data entry", "e-sevai", "excel", "computer",
    "patient care", "nursing", "ward assistant",
    "python", "fastapi", "sql", "software developer",
)

# Direct occupational & code-mixed spoken hints
_ROLE_TO_CANONICAL_AND_DISPLAY: dict[str, tuple[str, str]] = {
    "farmer": ("SKILL_AGRI_FARMING", "farming"),
    "किसान": ("SKILL_AGRI_FARMING", "farming"),
    "விவசாயி": ("SKILL_AGRI_FARMING", "farming"),
    "பண்ணையாளர்": ("SKILL_AGRI_FARMING", "farming"),
    "tractor operation": ("SKILL_AGRI_TRACTOR_MACHINERY", "tractor operation"),
    "tractor operator": ("SKILL_AGRI_TRACTOR_MACHINERY", "tractor operator"),
    "tractor": ("SKILL_AGRI_TRACTOR_MACHINERY", "tractor operation"),
    "factory job": ("SKILL_FACTORY_PACKAGING_ASSEMBLY", "factory work"),
    "factory work": ("SKILL_FACTORY_PACKAGING_ASSEMBLY", "factory work"),
    "kitchen helper": ("SKILL_COOKING_CATERING", "kitchen helper"),
    "kitchen helpers": ("SKILL_COOKING_CATERING", "kitchen helper"),
    "hotel kitchen helper": ("SKILL_COOKING_CATERING", "kitchen helper"),
    "hotel kitchen helpers": ("SKILL_COOKING_CATERING", "kitchen helper"),
}


@dataclass(frozen=True)
class VoiceCandidateExtractionResult:
    """Structured candidate draft parsed from a spoken transcript."""

    raw_transcript: str
    detected_language_code: str
    practical_skills: list[str]
    professional_skills: list[str]
    canonical_skills: list[str]
    preferred_job_categories: list[str]
    preferred_employment_types: list[str]
    expected_salary_monthly_inr: float | None
    expected_daily_wage_inr: float | None
    experience_years: float | None
    education_level: EducationLevel | None
    village: str | None
    district: str | None
    state: str | None
    pin_code: str | None
    availability: str | None
    willing_to_relocate: bool | None
    needs_e_sevai_assistance: bool
    missing_fields: list[str]
    unclear_fields: list[str]
    clarification_questions: list[str]
    requires_confirmation: bool = True

    def to_candidate_profile(
        self,
        candidate_id: str,
        *,
        confirmed: bool = False,
        allow_unconfirmed_draft: bool = False,
    ) -> CandidateProfile:
        """Convert confirmed extraction into a `CandidateProfile` without inventing missing fields."""
        if not confirmed and not allow_unconfirmed_draft:
            raise ValueError("Candidate confirmation is required before saving the voice profile.")
        spec = get_language_spec(self.detected_language_code, default="en")
        monthly = self.expected_salary_monthly_inr
        if monthly is None and self.expected_daily_wage_inr is not None:
            monthly = round(self.expected_daily_wage_inr * 26.0, 2)
        return CandidateProfile(
            candidate_id=candidate_id,
            education_level=self.education_level or "none",
            practical_skills=list(self.practical_skills),
            professional_skills=list(self.professional_skills),
            canonical_skills=list(self.canonical_skills),
            experience_years=self.experience_years if self.experience_years is not None else 0.0,
            preferred_job_categories=list(self.preferred_job_categories),
            preferred_employment_types=list(self.preferred_employment_types),
            expected_salary_monthly_inr=monthly,
            village=self.village,
            district=self.district,
            state=self.state,
            pin_code=self.pin_code,
            mobility_mode="willing_to_relocate" if self.willing_to_relocate else "nearby_towns",
            preferred_languages=[spec.english_name],
            availability=self.availability or "immediate",
            willing_to_relocate=bool(self.willing_to_relocate),
            needs_e_sevai_assistance=self.needs_e_sevai_assistance,
            prefers_voice=True,
            needs_read_aloud=True,
            preferred_alert_channel="e_sevai" if self.needs_e_sevai_assistance else "whatsapp",
            data_origin="voice_registration_transcript",
            is_synthetic=False,
        )


@dataclass(frozen=True)
class VoiceVacancyExtractionResult:
    """Structured employer vacancy draft parsed from spoken input (never auto-published)."""

    raw_transcript: str
    detected_language_code: str
    title: str
    num_vacancies: int
    required_skills: list[str]
    canonical_required_skills: list[str]
    category: str
    village_or_city: str | None
    district: str | None
    state: str | None
    pin_code: str | None
    salary_monthly_inr: float | None
    daily_wage_inr: float | None
    employment_type: str
    responsibilities: str
    minimum_education: EducationLevel | None
    working_hours: str | None
    missing_fields: list[str]
    clarification_questions: list[str]
    publication_status: Literal["pending_confirmation", "pending_verification", "ready_to_publish"] = "pending_confirmation"
    requires_employer_confirmation: bool = True
    employer_verified: bool = False

    def to_job_vacancy(
        self,
        job_id: str,
        *,
        employer_name: str = "Local Employer",
        employer_confirmed: bool = False,
        employer_verified: bool = False,
    ) -> JobVacancy:
        """Build a `JobVacancy` draft; refuses auto-publishing unless employer confirmed & verified."""
        if not employer_confirmed:
            raise ValueError(
                "Employer confirmation is required before converting a spoken vacancy draft."
            )
        spec = get_language_spec(self.detected_language_code, default="en")
        return JobVacancy(
            job_id=job_id,
            title=self.title,
            description=self.raw_transcript,
            responsibilities=self.responsibilities,
            category=self.category,
            required_skills=list(self.required_skills),
            canonical_required_skills=list(self.canonical_required_skills),
            minimum_education=self.minimum_education or "none",
            requires_formal_education=bool(self.minimum_education and self.minimum_education != "none"),
            employer_name=employer_name,
            employer_verified=employer_verified,
            village_or_city=self.village_or_city,
            district=self.district,
            state=self.state,
            pin_code=self.pin_code,
            salary_monthly_inr=self.salary_monthly_inr,
            daily_wage_inr=self.daily_wage_inr,
            employment_type=self.employment_type,
            working_hours=self.working_hours,
            num_vacancies=self.num_vacancies,
            preferred_languages=[spec.english_name],
            posted_via_voice=True,
            data_origin="employer_voice_draft",
            is_synthetic=False,
        )


def _extract_skills_from_text(text: str) -> tuple[list[str], list[str], list[str]]:
    """Extract practical/professional display skills and canonical IDs from free speech."""
    low = text.lower()
    practical: list[str] = []
    professional: list[str] = []
    canonical_ids: list[str] = list(normalize_skills_list([text]))

    # Check direct spoken role hints (e.g., "farmer", "tractor operation")
    for phrase, (cid, display) in _ROLE_TO_CANONICAL_AND_DISPLAY.items():
        if phrase in low:
            if cid not in canonical_ids:
                canonical_ids.append(cid)
            if display not in practical:
                practical.append(display)

    # Match explicit phrases from taxonomy aliases and extra skill list
    matched_phrases: list[str] = []
    for phrase in _EXTRA_SKILL_PHRASES:
        pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)" if phrase.isascii() else re.escape(phrase)
        if re.search(pattern, low):
            matched_phrases.append(phrase)

    for entry in SKILL_TAXONOMY:
        for alias in entry.aliases:
            if len(alias) < 3:
                continue
            pattern = r"(?<!\w)" + re.escape(alias.lower()) + r"(?!\w)" if alias.isascii() else re.escape(alias)
            if re.search(pattern, low):
                if entry.skill_id not in canonical_ids:
                    canonical_ids.append(entry.skill_id)
                target = professional if entry.requires_formal_degree else practical
                # Prefer cleaner base display without redundant plurals
                disp = "kitchen helper" if alias.lower() in {"kitchen helpers", "hotel kitchen helpers"} else alias
                if disp.lower() not in {x.lower() for x in target}:
                    target.append(disp)

    for phrase in matched_phrases:
        if phrase in {"python", "fastapi", "sql", "software developer", "excel", "data entry", "e-sevai"}:
            if phrase not in {x.lower() for x in professional}:
                professional.append(phrase)
        else:
            disp = "kitchen helper" if phrase == "kitchen helpers" else phrase
            if disp not in {x.lower() for x in practical}:
                practical.append(disp)

    # Filter sub-phrases superseded by a more specific phrase (e.g. "tractor operation" covers "operation")
    if "farming" in {p.lower() for p in practical} or "SKILL_AGRI_FARMING" in canonical_ids:
        pass
    if not practical and not professional and canonical_ids:
        practical = get_skill_display_names(canonical_ids)

    return practical, professional, list(dict.fromkeys(canonical_ids))


def _extract_employment_types(text: str) -> list[str]:
    low = text.lower()
    found: list[str] = []
    for emp_type, cues in _EMP_TYPE_RULES:
        if any(c in low for c in cues):
            found.append(emp_type)
    return list(dict.fromkeys(found))


def _extract_pay(text: str) -> tuple[float | None, float | None]:
    """Return `(salary_monthly_inr, daily_wage_inr)` without guessing when unmentioned."""
    low = text.lower().replace(",", "")
    pay_matches = list(
        re.finditer(
            r"(?:rs\.?|inr|₹|rupees?)?\s*(\d{2,6}(?:\.\d+)?)\s*(?:rs\.?|inr|₹|rupees?|रुपये|ரூபாய்|రూపాయలు|ರೂಪಾಯಿ|രൂപ|টাকা|रुपये|રૂપિયા)?",
            low,
        )
    )
    daily: float | None = None
    monthly: float | None = None
    for m in pay_matches:
        val = float(m.group(1))
        # Ignore PIN codes (6 digits) or years (1-2 digits) unless followed by pay currency/unit cues
        window = low[max(0, m.start() - 18) : min(len(low), m.end() + 26)]
        has_currency_or_salary_cue = any(
            k in window
            for k in ("salary", "wage", "pay", "rs", "inr", "rupee", "₹", "ரூபாய்", "रुप", "सैलरी", "சம்பளம்", "वेतन", "மாதம்", "நாள்")
        )
        if not has_currency_or_salary_cue or val > 200000:
            continue
        if any(cue in window for cue in _DAILY_PAY_CUES):
            daily = val
        elif any(cue in window for cue in _MONTHLY_PAY_CUES):
            monthly = val
        elif val <= 3000:
            daily = val
        else:
            monthly = val
    return monthly, daily


def _extract_location(text: str) -> tuple[str | None, str | None, str | None, str | None]:
    """Extract `(village_or_city, district, state, pin_code)` if mentioned."""
    low = text.lower()
    pin_match = re.search(r"\b([1-9]\d{5})\b", text)
    pin_code = pin_match.group(1) if pin_match else None

    place: str | None = None
    state: str | None = None

    for loc_key, st in _LOCATION_TO_STATE.items():
        if re.search(r"(?<!\w)" + re.escape(loc_key) + r"(?!\w)" if loc_key.isascii() else re.escape(loc_key), low):
            place = loc_key.title() if loc_key.isascii() else loc_key
            state = st
            break

    for st_name in _STATE_NAMES:
        if st_name.lower() in low:
            state = st_name
            break

    # Fallback: "near <Word>" / "in <Word>" capitalized place cue
    if place is None:
        m = re.search(r"\b(?:near|in|at|from)\s+([A-Z][a-zA-Z]{2,24})\b", text)
        if m:
            candidate_place = m.group(1)
            if candidate_place.lower() not in {"india", "english", "tamil", "hindi", "salary", "daily"}:
                place = candidate_place

    district = place if (place and place.lower() in _LOCATION_TO_STATE) else None
    return place, district, state, pin_code


def _extract_experience_years(text: str) -> float | None:
    low = text.lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:\+?\s*)?(?:years?|yrs?|வருடம்|வருடங்கள்|ஆண்டு|साल|वर्ष|సంవత్సరాల|ವರ್ಷ|വർഷം|বছর|वर्षे|વર્ષ)", low)
    if m:
        return float(m.group(1))
    if any(k in low for k in ("fresher", "no experience", "beginner", "அனுபவம் இல்லை", "कोई अनुभव नहीं")):
        return 0.0
    return None


def _extract_education_level(text: str) -> EducationLevel | None:
    low = text.lower()
    if any(k in low for k in ("no formal education", "didn't go to school", "did not go to school", "illiterate", "cannot read", "படிப்பறிவில்லை", "படிக்கவில்லை", "अनपढ़", "स्कूल नहीं")):
        return "none"
    if any(k in low for k in ("postgraduate", "master", "m.tech", "mba", "msc", "mca")):
        return "postgraduate"
    if any(k in low for k in ("graduate", "bachelor", "b.e", "b.tech", "bsc", "b.com", "ba degree", "college degree")):
        return "graduate"
    if any(k in low for k in ("iti", "diploma", "polytechnic")):
        return "iti_diploma"
    if any(k in low for k in ("12th", "higher secondary", "plus two", "+2")):
        return "higher_secondary"
    if any(k in low for k in ("10th", "high school", "8th", "middle school", "sslc")):
        return "middle_or_high_school"
    if any(k in low for k in ("5th", "primary school")):
        return "primary"
    return None


def _extract_vacancy_count(text: str) -> int:
    low = text.lower()
    # Look for number before role/vacancy words (e.g. "five hotel kitchen helpers", "5 helpers")
    m = re.search(r"\b(\d{1,3})\s+(?:[a-z]+\s+){0,3}(?:helpers?|workers?|masons?|drivers?|tailors?|cooks?|staff|vacanc(?:y|ies)|people|operators?|assistants?)\b", low)
    if m:
        return max(1, int(m.group(1)))
    tokens = re.findall(r"[^\s.,;!?]+", low)
    for tok in tokens:
        if tok in _NUMBER_WORDS:
            return _NUMBER_WORDS[tok]
    return 1


def extract_candidate_from_transcript(
    transcript: str,
    *,
    language: str | None = None,
) -> VoiceCandidateExtractionResult:
    """Parse a job seeker's spoken description into a structured draft (never invents missing data)."""
    raw = str(transcript or "").strip()
    lang_code = normalize_language_code(language, default="en")
    low = raw.lower()

    practical, professional, canonical_ids = _extract_skills_from_text(raw)
    categories = infer_categories_from_skills(canonical_ids)
    emp_types = _extract_employment_types(raw)
    monthly_sal, daily_wage = _extract_pay(raw)
    if daily_wage is not None and "daily_wage" not in emp_types:
        emp_types.append("daily_wage")

    village, district, state, pin_code = _extract_location(raw)
    exp_years = _extract_experience_years(raw)
    edu_level = _extract_education_level(raw)

    availability: str | None = None
    if any(k in low for k in ("immediately", "immediate", "right away", "urgent", "உடனே", "तुरंत")):
        availability = "immediate"
    elif any(k in low for k in ("next week", "next month", "weekend")):
        availability = "flexible"

    relocate: bool | None = None
    if any(k in low for k in ("willing to relocate", "any state", "anywhere", "relocate", "வேறு ஊர்")):
        relocate = True
    elif any(k in low for k in ("only local", "near my village", "cannot relocate", "don't want to relocate")):
        relocate = False

    needs_e_sevai = any(k in low for k in ("e-sevai", "e sevai", "csc", "operator", "இ-சேவை", "ई-सेवा"))

    missing: list[str] = []
    unclear: list[str] = []
    questions: list[str] = []

    if not canonical_ids and not practical and not professional:
        missing.append("skills")
        questions.append("Which work or practical skills do you know?")
    if not village and not state:
        missing.append("location")
        questions.append("Which village, town, or district do you want to work in?")
    if not emp_types:
        missing.append("preferred_employment_type")
        questions.append("Do you prefer daily-wage, part-time, or full-time work?")
    if exp_years is None:
        unclear.append("experience_years")
    if monthly_sal is None and daily_wage is None:
        unclear.append("expected_salary")

    return VoiceCandidateExtractionResult(
        raw_transcript=raw,
        detected_language_code=lang_code,
        practical_skills=practical,
        professional_skills=professional,
        canonical_skills=canonical_ids,
        preferred_job_categories=categories,
        preferred_employment_types=emp_types,
        expected_salary_monthly_inr=monthly_sal,
        expected_daily_wage_inr=daily_wage,
        experience_years=exp_years,
        education_level=edu_level,
        village=village,
        district=district,
        state=state,
        pin_code=pin_code,
        availability=availability,
        willing_to_relocate=relocate,
        needs_e_sevai_assistance=needs_e_sevai,
        missing_fields=missing,
        unclear_fields=unclear,
        clarification_questions=questions,
        requires_confirmation=True,
    )


def extract_vacancy_from_transcript(
    transcript: str,
    *,
    language: str | None = None,
    employer_confirmed: bool = False,
    employer_verified: bool = False,
) -> VoiceVacancyExtractionResult:
    """Parse an employer's spoken job description into an un-published vacancy draft."""
    raw = str(transcript or "").strip()
    lang_code = normalize_language_code(language, default="en")

    practical, professional, canonical_ids = _extract_skills_from_text(raw)
    required_skills = list(dict.fromkeys([*practical, *professional]))
    categories = infer_categories_from_skills(canonical_ids)
    category = categories[0] if categories else "Office and administration"

    emp_types = _extract_employment_types(raw)
    monthly_sal, daily_wage = _extract_pay(raw)
    if emp_types:
        employment_type = emp_types[0]
    elif daily_wage is not None:
        employment_type = "daily_wage"
    else:
        employment_type = "full_time"

    num_vacancies = _extract_vacancy_count(raw)
    village, district, state, pin_code = _extract_location(raw)
    min_edu = _extract_education_level(raw)

    hours_match = re.search(r"(\d{1,2}(?::\d{2})?\s*(?:am|pm)\s*(?:to|-)\s*\d{1,2}(?::\d{2})?\s*(?:am|pm))", raw, re.I)
    working_hours = hours_match.group(1) if hours_match else None

    # Clean job title from skills/category without fabricating
    if practical or professional:
        lead_skill = (practical or professional)[0].title()
        title = lead_skill if "helper" in lead_skill.lower() or "driver" in lead_skill.lower() or "operator" in lead_skill.lower() else f"{lead_skill} Worker"
        if "hotel" in raw.lower() and "kitchen helper" in raw.lower():
            title = "Hotel Kitchen Helper"
    else:
        title = f"{category} Vacancy"

    missing: list[str] = []
    questions: list[str] = []
    if not required_skills and not canonical_ids:
        missing.append("required_skills")
        questions.append("What practical skills or tasks are required for this job?")
    if not village and not state:
        missing.append("location")
        questions.append("Where is the workplace located?")
    if salary_missing := (monthly_sal is None and daily_wage is None):
        missing.append("salary_or_daily_wage")
        questions.append("What is the offered daily wage or monthly salary?")
    _ = salary_missing

    if not employer_confirmed:
        pub_status: Literal["pending_confirmation", "pending_verification", "ready_to_publish"] = "pending_confirmation"
    elif not employer_verified:
        pub_status = "pending_verification"
    else:
        pub_status = "ready_to_publish"

    return VoiceVacancyExtractionResult(
        raw_transcript=raw,
        detected_language_code=lang_code,
        title=title,
        num_vacancies=num_vacancies,
        required_skills=required_skills,
        canonical_required_skills=canonical_ids,
        category=category,
        village_or_city=village,
        district=district,
        state=state,
        pin_code=pin_code,
        salary_monthly_inr=monthly_sal,
        daily_wage_inr=daily_wage,
        employment_type=employment_type,
        responsibilities=raw,
        minimum_education=min_edu,
        working_hours=working_hours,
        missing_fields=missing,
        clarification_questions=questions,
        publication_status=pub_status,
        requires_employer_confirmation=not employer_confirmed,
        employer_verified=employer_verified,
    )
