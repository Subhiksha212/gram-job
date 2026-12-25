"""Phase 2: Generate clearly labelled synthetic supplementary dataset for GramJob.

Fills the rural, informal, daily-wage, multilingual, and non-graduate sector gaps
absent from `oksomu/role-radar-dataset`, informed by the GramJob field survey.

Strict governance:
- Every record is explicitly tagged `is_synthetic=True` and
  `data_origin="synthetic_gramjob_rural_v1"`.
- Saved strictly inside `gramjob-ai/data/synthetic/` and never mixed unlabelled
  into real datasets or survey files.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import normalize_skills_list


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _make_candidate(
    cid: str,
    education_level: str,
    practical_skills: list[str],
    professional_skills: list[str],
    experience_years: float,
    previous_occupation: str | None,
    preferred_job_categories: list[str],
    preferred_employment_types: list[str],
    expected_salary: float | None,
    village: str | None,
    district: str | None,
    state: str | None,
    pin_code: str | None,
    distance_km: float | None,
    mobility_mode: str,
    preferred_languages: list[str],
    willing_to_relocate: bool,
    prefers_voice: bool = True,
    needs_read_aloud: bool = True,
    needs_e_sevai_assistance: bool = True,
    preferred_alert_channel: str = "whatsapp",
) -> dict[str, Any]:
    canonical = normalize_skills_list([*practical_skills, *professional_skills, previous_occupation or ""])
    profile = CandidateProfile(
        candidate_id=cid,
        education_level=education_level,  # type: ignore[arg-type]
        practical_skills=practical_skills,
        professional_skills=professional_skills,
        canonical_skills=canonical,
        experience_years=experience_years,
        previous_occupation=previous_occupation,
        preferred_job_categories=preferred_job_categories,
        preferred_employment_types=preferred_employment_types,
        expected_salary_monthly_inr=expected_salary,
        village=village,
        district=district,
        state=state,
        pin_code=pin_code,
        preferred_working_distance_km=distance_km,
        mobility_mode=mobility_mode,  # type: ignore[arg-type]
        preferred_languages=preferred_languages,
        availability="immediate",
        willing_to_relocate=willing_to_relocate,
        needs_e_sevai_assistance=needs_e_sevai_assistance,
        prefers_voice=prefers_voice,
        needs_read_aloud=needs_read_aloud,
        preferred_alert_channel=preferred_alert_channel,  # type: ignore[arg-type]
        data_origin="synthetic_gramjob_rural_v1",
        is_synthetic=True,
    )
    return profile.model_dump()


def _make_job(
    jid: str,
    title: str,
    description: str,
    category: str,
    required_skills: list[str],
    minimum_education: str,
    requires_formal_education: bool,
    required_exp: float,
    employer_name: str,
    village_or_city: str,
    district: str,
    state: str,
    pin_code: str,
    salary_monthly: float | None,
    daily_wage: float | None,
    employment_type: str,
    working_hours: str,
    preferred_languages: list[str],
    posted_via_voice: bool = True,
    employer_verified: bool = True,
) -> dict[str, Any]:
    canonical = normalize_skills_list([title, description, *required_skills])
    job = JobVacancy(
        job_id=jid,
        title=title,
        description=description,
        category=category,
        required_skills=required_skills,
        canonical_required_skills=canonical,
        minimum_education=minimum_education,  # type: ignore[arg-type]
        requires_formal_education=requires_formal_education,
        required_experience_years=required_exp,
        employer_name=employer_name,
        employer_verified=employer_verified,
        village_or_city=village_or_city,
        district=district,
        state=state,
        pin_code=pin_code,
        remote_allowed=False,
        salary_monthly_inr=salary_monthly,
        daily_wage_inr=daily_wage,
        employment_type=employment_type,
        working_hours=working_hours,
        num_vacancies=3,
        preferred_languages=preferred_languages,
        application_deadline="2027-01-31",
        posted_via_voice=posted_via_voice,
        data_origin="synthetic_gramjob_rural_v1",
        is_synthetic=True,
    )
    return job.model_dump()


def generate_synthetic_supplementary_dataset() -> dict[str, Any]:
    """Build synthetic rural/multi-sector candidates, vacancies, and evaluation scenarios."""
    candidates = [
        _make_candidate("SYN_CAND_001", "none", ["கொத்தனார்", "brickwork", "site cleaning"], [], 6.0, "Mason helper", ["Construction and daily-wage work"], ["daily_wage", "temporary"], 15000, "Kannalam", "Villupuram", "Tamil Nadu", "604204", 15, "nearby_towns", ["Tamil"], False),
        _make_candidate("SYN_CAND_002", "primary", ["விவசாயம்", "harvesting", "irrigation", "tractor driver"], [], 8.0, "Farm worker", ["Agriculture and farming"], ["daily_wage", "contract"], 14000, "Gingee", "Villupuram", "Tamil Nadu", "604202", 12, "strictly_local", ["Tamil"], False),
        _make_candidate("SYN_CAND_003", "middle_or_high_school", ["खाना बनाना", "रसोइया"], [], 4.0, "रसोइया", ["Hotel and catering"], ["full_time", "permanent"], 16000, "Dharmapuri", "Dharmapuri", "Tamil Nadu", "636701", 25, "nearby_towns", ["Hindi", "Tamil"], False),
        _make_candidate("SYN_CAND_004", "higher_secondary", ["ड्राइविंग", "delivery", "two wheeler"], [], 3.0, "Auto and delivery driver", ["Driving and delivery"], ["full_time", "part_time"], 18000, "Tirunelveli", "Tirunelveli", "Tamil Nadu", "627001", 30, "nearby_towns", ["Tamil", "English"], False, prefers_voice=True, needs_read_aloud=False, needs_e_sevai_assistance=False),
        _make_candidate("SYN_CAND_005", "graduate", [], ["Python", "SQL", "backend", "FastAPI"], 1.5, "Junior Developer", ["IT and software"], ["full_time"], 35000, "Chennai", "Chennai", "Tamil Nadu", "600028", 35, "willing_to_relocate", ["English", "Tamil"], True, prefers_voice=False, needs_read_aloud=False, needs_e_sevai_assistance=False),
        _make_candidate("SYN_CAND_006", "middle_or_high_school", ["தையல்", "stitching", "embroidery"], [], 5.0, "Garment stitcher", ["Tailoring and handicrafts"], ["full_time", "part_time"], 13000, "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 10, "strictly_local", ["Tamil"], False),
        _make_candidate("SYN_CAND_007", "higher_secondary", ["shop sales", "billing", "store helper"], [], 1.0, "Counter assistant", ["Retail and sales"], ["part_time"], 8000, "Madurai", "Madurai", "Tamil Nadu", "625001", 15, "nearby_towns", ["Tamil", "English"], False, prefers_voice=False, needs_read_aloud=True, needs_e_sevai_assistance=True),
        _make_candidate("SYN_CAND_008", "iti_diploma", ["electrical", "wiring", "machine operator", "welder"], [], 4.0, "Factory technician", ["Factory and manufacturing", "Construction and daily-wage work"], ["full_time", "contract"], 20000, "Hosur", "Krishnagiri", "Tamil Nadu", "635109", 500, "willing_to_relocate", ["Tamil", "Kannada", "Hindi"], True),
        _make_candidate("SYN_CAND_009", "none", ["தையல்", "நெசவு"], [], 3.0, "தையல்காரர்", ["Tailoring and handicrafts", "Factory and manufacturing"], ["full_time", "daily_wage"], 12000, "Vadipatti", "Madurai", "Tamil Nadu", "625218", 20, "nearby_towns", ["Tamil"], False),
        _make_candidate("SYN_CAND_010", "none", ["வீட்டு வேலை"], [], 2.0, None, [], [], None, "Kanyakumari", "Kanyakumari", "Tamil Nadu", None, None, "strictly_local", ["Tamil"], False),
        _make_candidate("SYN_CAND_011", "higher_secondary", ["మరియు ఆరోగ్య సేవ", "patient care", "nursing"], [], 2.0, "Clinic helper", ["Healthcare and support services"], ["full_time"], 15000, "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 25, "nearby_towns", ["Telugu"], False),
        _make_candidate("SYN_CAND_012", "graduate", ["கணினி", "e-sevai", "data entry"], ["MS Office", "Excel"], 2.0, "e-Sevai operator", ["Office and administration"], ["full_time", "contract"], 16000, "Kumbakonam", "Thanjavur", "Tamil Nadu", "612001", 20, "nearby_towns", ["Tamil", "English"], False, prefers_voice=False, needs_read_aloud=False, needs_e_sevai_assistance=False),
    ]

    jobs = [
        _make_job("SYN_JOB_001", "Construction Mason & Daily-Wage Helper", "Need masons and general helpers for brickwork, plastering, and site cleaning. Daily payment.", "Construction and daily-wage work", ["mason", "brickwork", "daily wage"], "none", False, 1.0, "Sri Murugan Contractors", "Kannalam", "Villupuram", "Tamil Nadu", "604204", None, 750, "daily_wage", "8 AM - 5 PM", ["Tamil"]),
        _make_job("SYN_JOB_002", "Seasonal Farm Harvesting & Tractor Worker", "Hiring farm workers for paddy harvesting, irrigation, and tractor operation.", "Agriculture and farming", ["harvesting", "irrigation", "tractor operator"], "none", False, 1.0, "Kaveri Agro Farms", "Gingee", "Villupuram", "Tamil Nadu", "604202", None, 650, "daily_wage", "6 AM - 2 PM", ["Tamil"]),
        _make_job("SYN_JOB_003", "Hotel Cook & Kitchen Catering Helper", "Looking for experienced cook for South & North Indian meals in local highway hotel.", "Hotel and catering", ["cook", "catering", "kitchen helper"], "none", False, 2.0, "Annapoorna Mess & Catering", "Dharmapuri", "Dharmapuri", "Tamil Nadu", "636701", 17000, None, "full_time", "7 AM - 4 PM", ["Tamil", "Hindi"]),
        _make_job("SYN_JOB_004", "Local Grocery & Parcel Delivery Rider", "Part-time and full-time delivery drivers needed for local town parcel and shop delivery.", "Driving and delivery", ["driving", "delivery", "two wheeler"], "none", False, 0.5, "Nellai Express Delivery", "Tirunelveli", "Tirunelveli", "Tamil Nadu", "627001", 16000, None, "full_time", "9 AM - 6 PM", ["Tamil"]),
        _make_job("SYN_JOB_005", "Junior Backend Python Developer", "Build REST APIs with Python, FastAPI, and SQL for logistics platform.", "IT and software", ["Python", "SQL", "FastAPI", "backend"], "graduate", True, 1.0, "Chola Tech Solutions", "Chennai", "Chennai", "Tamil Nadu", "600028", 40000, None, "full_time", "9:30 AM - 6:30 PM", ["English"], posted_via_voice=False),
        _make_job("SYN_JOB_006", "Garment Tailor & Stitching Operator", "Need skilled tailors and stitching operators for cotton garments unit.", "Tailoring and handicrafts", ["tailoring", "stitching", "sewing machine"], "none", False, 1.0, "Kongu Garments", "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 14500, None, "full_time", "9 AM - 6 PM", ["Tamil"]),
        _make_job("SYN_JOB_007", "Part-Time Retail Shop Billing & Sales Helper", "Evening shift retail counter billing and customer assistance at supermarket.", "Retail and sales", ["shop sales", "billing", "store helper"], "middle_or_high_school", False, 0.0, "Meenakshi Super Bazaar", "Madurai", "Madurai", "Tamil Nadu", "625001", 9000, None, "part_time", "4 PM - 9 PM", ["Tamil", "English"]),
        _make_job("SYN_JOB_008", "Industrial Machine Operator & Electrical Maintenance", "Factory hiring ITI/experienced machine operators and electricians in Bengaluru industrial estate.", "Factory and manufacturing", ["machine operator", "electrical", "welder"], "iti_diploma", False, 2.0, "Deccan Precision Works", "Bengaluru", "Bengaluru Urban", "Karnataka", "560058", 22000, None, "permanent", "8 AM - 5 PM", ["Kannada", "Tamil", "Hindi"]),
        _make_job("SYN_JOB_009", "Domestic Housekeeping & Elder Care Assistant", "Trusted housekeeping and home care support needed for family residence.", "Household and domestic work", ["housekeeping", "cleaning", "elder care"], "none", False, 0.0, "Verified Household Employer", "Nagercoil", "Kanyakumari", "Tamil Nadu", "629001", 11000, None, "full_time", "8 AM - 4 PM", ["Tamil"]),
        _make_job("SYN_JOB_010", "Hospital Ward Assistant & Patient Care Helper", "Support nurses with patient care and ward cleanliness at multi-specialty clinic.", "Healthcare and support services", ["patient care", "nursing", "hospital"], "middle_or_high_school", False, 1.0, "Simhapuri Care Clinic", "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 15500, None, "full_time", "8 AM - 5 PM", ["Telugu"]),
        _make_job("SYN_JOB_011", "Village e-Sevai & Office Data Entry Operator", "Assist citizens with online forms, computer typing, and Excel records.", "Office and administration", ["computer", "data entry", "e-sevai", "excel"], "higher_secondary", False, 0.5, "Delta Citizen Service Centre", "Kumbakonam", "Thanjavur", "Tamil Nadu", "612001", 15000, None, "contract", "9:30 AM - 5:30 PM", ["Tamil", "English"], posted_via_voice=False),
        _make_job("SYN_JOB_012", "Temporary Panchayat Survey Field Assistant", "Short-term contract supporting village-level public scheme verification.", "Government employment", ["panchayat", "data entry"], "higher_secondary", False, 0.0, "District Block Development Office", "Villupuram", "Villupuram", "Tamil Nadu", "605602", 14000, None, "temporary", "10 AM - 5 PM", ["Tamil"], posted_via_voice=False),
    ]

    # Clearly labelled synthetic relevance pairs (1=good match, 0=mismatch) for scenario testing
    scenario_pairs = [
        {"candidate_id": "SYN_CAND_001", "job_id": "SYN_JOB_001", "expected_relevant": 1, "scenario": "no_formal_education_daily_wage", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_002", "job_id": "SYN_JOB_002", "expected_relevant": 1, "scenario": "farmer_agriculture", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_003", "job_id": "SYN_JOB_003", "expected_relevant": 1, "scenario": "cook_hotel", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_004", "job_id": "SYN_JOB_004", "expected_relevant": 1, "scenario": "driver_delivery", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_005", "job_id": "SYN_JOB_005", "expected_relevant": 1, "scenario": "graduate_it_job", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_006", "job_id": "SYN_JOB_006", "expected_relevant": 1, "scenario": "tailor_tailoring", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_007", "job_id": "SYN_JOB_007", "expected_relevant": 1, "scenario": "part_time_retail", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_008", "job_id": "SYN_JOB_008", "expected_relevant": 1, "scenario": "cross_state_relocation", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_009", "job_id": "SYN_JOB_006", "expected_relevant": 1, "scenario": "tamil_skill_english_job", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_010", "job_id": "SYN_JOB_009", "expected_relevant": 1, "scenario": "missing_profile_fields", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_001", "job_id": "SYN_JOB_005", "expected_relevant": 0, "scenario": "negative_mason_vs_it", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
        {"candidate_id": "SYN_CAND_002", "job_id": "SYN_JOB_005", "expected_relevant": 0, "scenario": "negative_farmer_vs_it", "is_synthetic": True, "data_origin": "synthetic_gramjob_rural_v1"},
    ]

    out_dir = get_project_root() / "data" / "synthetic"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "synthetic_candidates.json").write_text(json.dumps(candidates, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "synthetic_jobs.json").write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "synthetic_eval_scenarios.json").write_text(json.dumps(scenario_pairs, indent=2, ensure_ascii=False), encoding="utf-8")

    return {
        "candidates": len(candidates),
        "jobs": len(jobs),
        "scenario_pairs": len(scenario_pairs),
        "output_dir": str(out_dir),
    }


if __name__ == "__main__":
    summary = generate_synthetic_supplementary_dataset()
    print(json.dumps(summary, indent=2))
