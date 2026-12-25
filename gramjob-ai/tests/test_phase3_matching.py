"""Phase 3 validation tests covering relevance thresholds, 12-category isolation, multilingual matching, fairness, and baseline comparison."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.ranking_metrics import (
    evaluate_on_synthetic_scenarios,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.vacancy_filter import validate_vacancy
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import normalize_skill_text
from src.skills.taxonomy import EMPLOYMENT_CATEGORIES


def _load_synthetic_data() -> tuple[list[CandidateProfile], list[JobVacancy]]:
    synth_dir = PROJECT_ROOT / "data" / "synthetic"
    cands = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]
    return cands, jobs


def test_no_formal_education_not_penalized_for_practical_jobs() -> None:
    matcher = HybridJobMatcher()
    cand = CandidateProfile(
        candidate_id="C_NO_EDU",
        education_level="none",
        practical_skills=["mason", "brickwork", "site cleaning"],
        experience_years=5.0,
        preferred_job_categories=["Construction and daily-wage work"],
        preferred_employment_types=["daily_wage"],
        village="Kannalam",
        district="Villupuram",
        state="Tamil Nadu",
        pin_code="604204",
    )
    practical_job = JobVacancy(
        job_id="J_MASON",
        title="Construction Mason",
        description="Brickwork, plastering, and site cleaning daily wage work.",
        category="Construction and daily-wage work",
        required_skills=["mason", "brickwork"],
        minimum_education="none",
        requires_formal_education=False,
        employer_verified=True,
        village_or_city="Kannalam",
        district="Villupuram",
        state="Tamil Nadu",
        pin_code="604204",
        daily_wage_inr=750,
        employment_type="daily_wage",
        application_deadline="2027-01-31",
    )
    recs = matcher.recommend_jobs_for_candidate(cand, [practical_job], reference_date=date(2026, 12, 25))
    assert len(recs) == 1
    assert recs[0].job_id == "J_MASON"
    assert recs[0].matching_score >= 85.0
    assert "no formal degree required" in recs[0].explanation


def test_mandatory_qualification_enforced_only_when_required() -> None:
    matcher = HybridJobMatcher()
    no_deg_cand = CandidateProfile(
        candidate_id="C_NOD",
        education_level="higher_secondary",
        professional_skills=["Python", "SQL", "FastAPI"],
        preferred_job_categories=["IT and software"],
        village="Chennai",
        state="Tamil Nadu",
    )
    grad_cand = no_deg_cand.model_copy(update={"candidate_id": "C_GRAD", "education_level": "graduate"})
    mandatory_deg_job = JobVacancy(
        job_id="J_DEG",
        title="Software Engineer",
        description="Python FastAPI SQL backend role.",
        category="IT and software",
        required_skills=["Python", "SQL", "FastAPI"],
        minimum_education="graduate",
        requires_formal_education=True,
        employer_verified=True,
        village_or_city="Chennai",
        state="Tamil Nadu",
    )
    score_no_deg = matcher.recommend_jobs_for_candidate(no_deg_cand, [mandatory_deg_job])[0].matching_score
    score_grad = matcher.recommend_jobs_for_candidate(grad_cand, [mandatory_deg_job])[0].matching_score
    assert score_grad > score_no_deg


def test_no_suitable_jobs_found_returns_clear_status() -> None:
    matcher = HybridJobMatcher(min_score_threshold=45.0)
    tailor = CandidateProfile(
        candidate_id="C_TAILOR",
        education_level="none",
        practical_skills=["தையல்", "நெசவு"],
        preferred_job_categories=["Tailoring and handicrafts"],
        village="Tiruppur",
        state="Tamil Nadu",
    )
    unrelated_it_job = JobVacancy(
        job_id="J_IT_ONLY",
        title="Senior DevOps Kubernetes Engineer",
        description="AWS Kubernetes Terraform Python CI/CD.",
        category="IT and software",
        required_skills=["AWS", "Kubernetes", "Python"],
        minimum_education="graduate",
        requires_formal_education=True,
        employer_verified=True,
        village_or_city="Tiruppur",
        state="Tamil Nadu",
        employment_type="full_time",
    )
    resp = matcher.recommend_with_status(tailor, [unrelated_it_job])
    assert resp.status == "no_suitable_jobs_found"
    assert "No suitable jobs found" in resp.message
    assert resp.recommendations == []
    assert resp.filtered_below_threshold == 1


def test_multilingual_regional_skills_match_english_jobs() -> None:
    matcher = HybridJobMatcher()
    tamil_tailor = CandidateProfile(
        candidate_id="C_TAMIL",
        education_level="none",
        practical_skills=["தையல்", "நெசவு"],
        preferred_languages=["Tamil"],
        village="Tiruppur",
        district="Tiruppur",
        state="Tamil Nadu",
    )
    hindi_cook = CandidateProfile(
        candidate_id="C_HINDI",
        education_level="primary",
        practical_skills=["खाना बनाना", "रसोइया"],
        preferred_languages=["Hindi"],
        village="Dharmapuri",
        district="Dharmapuri",
        state="Tamil Nadu",
    )
    telugu_nurse = CandidateProfile(
        candidate_id="C_TELUGU",
        education_level="higher_secondary",
        practical_skills=["ఆరోగ్య సేవ", "నర్సింగ్"],
        preferred_languages=["Telugu"],
        village="Nellore",
        state="Andhra Pradesh",
    )
    kannada_agri = CandidateProfile(
        candidate_id="C_KANNADA",
        education_level="none",
        practical_skills=["ಕೃಷಿ", "ಬೇಸಾಯ"],
        preferred_languages=["Kannada"],
        village="Hosadurga",
        state="Karnataka",
    )

    _, jobs = _load_synthetic_data()
    t_recs = matcher.recommend_jobs_for_candidate(tamil_tailor, jobs, reference_date=date(2026, 12, 25))
    h_recs = matcher.recommend_jobs_for_candidate(hindi_cook, jobs, reference_date=date(2026, 12, 25))
    te_recs = matcher.recommend_jobs_for_candidate(telugu_nurse, jobs, reference_date=date(2026, 12, 25))
    ka_recs = matcher.recommend_jobs_for_candidate(kannada_agri, jobs, reference_date=date(2026, 12, 25))

    assert [r.job_id for r in t_recs] == ["SYN_JOB_006"]  # No unrelated jobs leaked
    assert [r.job_id for r in h_recs] == ["SYN_JOB_003"]
    assert [r.job_id for r in te_recs] == ["SYN_JOB_010"]
    assert [r.job_id for r in ka_recs] == ["SYN_JOB_002"]


def test_excludes_expired_unverified_and_incomplete_vacancies() -> None:
    matcher = HybridJobMatcher()
    cand = CandidateProfile(candidate_id="C1", practical_skills=["driving"], village="Chennai", state="Tamil Nadu")

    expired_job = JobVacancy(
        job_id="J_EXP", title="Driver", description="Local delivery driver", required_skills=["driving"],
        employer_verified=True, village_or_city="Chennai", state="Tamil Nadu", application_deadline="2025-01-01",
    )
    unverified_job = JobVacancy(
        job_id="J_UNV", title="Driver", description="Local delivery driver", required_skills=["driving"],
        employer_verified=False, village_or_city="Chennai", state="Tamil Nadu", application_deadline="2027-01-31",
    )
    incomplete_job = JobVacancy(
        job_id="J_INC", title="Driver", description="", required_skills=[],
        employer_verified=True, village_or_city=None, state=None,
    )
    valid_job = JobVacancy(
        job_id="J_OK", title="Delivery Driver", description="Local delivery driver", required_skills=["driving"],
        employer_verified=True, village_or_city="Chennai", state="Tamil Nadu", application_deadline="2027-01-31",
    )

    assert validate_vacancy(expired_job, reference_date=date(2026, 12, 25))[0] is False
    assert validate_vacancy(unverified_job, reference_date=date(2026, 12, 25))[0] is False
    assert validate_vacancy(incomplete_job, reference_date=date(2026, 12, 25))[0] is False

    recs = matcher.recommend_jobs_for_candidate(
        cand, [expired_job, unverified_job, incomplete_job, valid_job], reference_date=date(2026, 12, 25)
    )
    assert [r.job_id for r in recs] == ["J_OK"]


def test_daily_wage_vs_monthly_salary_comparison() -> None:
    matcher = HybridJobMatcher()
    cand = CandidateProfile(
        candidate_id="C_WAGE",
        practical_skills=["mason", "brickwork"],
        expected_salary_monthly_inr=18000,
        village="Kannalam",
        state="Tamil Nadu",
        preferred_employment_types=["daily_wage"],
    )
    good_wage_job = JobVacancy(
        job_id="J_WAGE_HIGH", title="Mason", description="Brickwork masonry",
        category="Construction and daily-wage work", required_skills=["mason", "brickwork"],
        employer_verified=True, village_or_city="Kannalam", state="Tamil Nadu",
        daily_wage_inr=750, employment_type="daily_wage",  # 750 * 26 = 19,500 >= 18,000
    )
    low_wage_job = good_wage_job.model_copy(update={"job_id": "J_WAGE_LOW", "daily_wage_inr": 400})  # 10,400 < 18,000
    recs = matcher.recommend_jobs_for_candidate(cand, [low_wage_job, good_wage_job])
    assert recs[0].job_id == "J_WAGE_HIGH"
    assert recs[0].matching_score > recs[1].matching_score


def test_location_local_nearby_town_and_relocation_preferences() -> None:
    matcher = HybridJobMatcher()
    base_cand = CandidateProfile(
        candidate_id="C_LOC",
        education_level="iti_diploma",
        practical_skills=["machine operator", "electrical"],
        preferred_employment_types=["full_time", "permanent"],
        village="Hosur",
        district="Krishnagiri",
        state="Tamil Nadu",
        pin_code="635109",
    )
    strict_local = base_cand.model_copy(update={"mobility_mode": "strictly_local", "preferred_working_distance_km": 10, "willing_to_relocate": False})
    nearby_town = base_cand.model_copy(update={"mobility_mode": "nearby_towns", "preferred_working_distance_km": 30, "willing_to_relocate": False})
    relocator = base_cand.model_copy(update={"mobility_mode": "willing_to_relocate", "willing_to_relocate": True})

    local_job = JobVacancy(
        job_id="J_LOCAL", title="Machine Operator", description="Industrial machine operator and electrical work",
        category="Factory and manufacturing", required_skills=["machine operator", "electrical"],
        employer_verified=True, village_or_city="Hosur", district="Krishnagiri", state="Tamil Nadu", pin_code="635109", employment_type="permanent",
    )
    nearby_job = local_job.model_copy(update={"job_id": "J_NEAR", "village_or_city": "Dharmapuri", "district": "Dharmapuri", "pin_code": "636701"})
    out_of_state_job = local_job.model_copy(update={"job_id": "J_KA", "village_or_city": "Bengaluru", "district": "Bengaluru", "state": "Karnataka", "pin_code": "560058"})

    strict_recs = {r.job_id: r.matching_score for r in matcher.recommend_jobs_for_candidate(strict_local, [local_job, nearby_job, out_of_state_job])}
    nearby_recs = {r.job_id: r.matching_score for r in matcher.recommend_jobs_for_candidate(nearby_town, [local_job, nearby_job, out_of_state_job])}
    reloc_recs = {r.job_id: r.matching_score for r in matcher.recommend_jobs_for_candidate(relocator, [local_job, nearby_job, out_of_state_job])}

    assert strict_recs["J_LOCAL"] > nearby_recs["J_NEAR"]
    assert nearby_recs["J_NEAR"] > strict_recs["J_NEAR"]
    assert reloc_recs["J_KA"] > strict_recs["J_KA"]


def test_incomplete_profile_and_protected_attributes_invariance() -> None:
    matcher = HybridJobMatcher()
    _, jobs = _load_synthetic_data()

    # Candidate with missing occupation, categories, salary, PIN, and distance still gets relevant match
    sparse_cand = CandidateProfile(candidate_id="C_SPARSE", practical_skills=["housekeeping"])
    recs = matcher.recommend_jobs_for_candidate(sparse_cand, jobs, top_k=5, reference_date=date(2026, 12, 25))
    assert [r.job_id for r in recs] == ["SYN_JOB_009"]
    assert recs[0].matching_score >= 60.0

    # Protected characteristics do not exist on CandidateProfile and cannot affect rankings
    for protected_field in ("gender", "caste", "religion", "age", "age_group"):
        assert protected_field not in CandidateProfile.model_fields


def test_all_12_categories_isolated_without_cross_category_leakage() -> None:
    matcher = HybridJobMatcher(min_score_threshold=45.0)
    cands, jobs = _load_synthetic_data()
    assert set(j.category for j in jobs) == set(EMPLOYMENT_CATEGORIES)

    # Verify specific non-overlapping aliases do not leak across categories
    assert normalize_skill_text("brickwork and site cleaning") == ["SKILL_CONSTRUCTION_MASONRY"]
    assert set(normalize_skill_text("tractor driver for paddy harvesting")) == {"SKILL_AGRI_FARMING", "SKILL_AGRI_TRACTOR_MACHINERY"}
    assert normalize_skill_text("Python backend for logistics platform") == ["SKILL_IT_SOFTWARE"]

    # Each of the 12 category jobs must match its intended category without pulling unrelated sectors to #1
    expected_top_job = {
        "SYN_CAND_001": "SYN_JOB_001",  # Construction and daily-wage work
        "SYN_CAND_002": "SYN_JOB_002",  # Agriculture and farming
        "SYN_CAND_003": "SYN_JOB_003",  # Hotel and catering
        "SYN_CAND_004": "SYN_JOB_004",  # Driving and delivery
        "SYN_CAND_005": "SYN_JOB_005",  # IT and software
        "SYN_CAND_006": "SYN_JOB_006",  # Tailoring and handicrafts
        "SYN_CAND_007": "SYN_JOB_007",  # Retail and sales
        "SYN_CAND_008": "SYN_JOB_008",  # Factory and manufacturing
        "SYN_CAND_009": "SYN_JOB_006",  # Tamil tailoring -> Tailoring
        "SYN_CAND_010": "SYN_JOB_009",  # Household and domestic work
        "SYN_CAND_011": "SYN_JOB_010",  # Healthcare and support services
        "SYN_CAND_012": "SYN_JOB_011",  # Office and administration
    }
    cand_map = {c.candidate_id: c for c in cands}
    for cid, expected_jid in expected_top_job.items():
        recs = matcher.recommend_jobs_for_candidate(cand_map[cid], jobs, top_k=5, reference_date=date(2026, 12, 25))
        assert recs, f"Expected relevant match for {cid}"
        assert recs[0].job_id == expected_jid

    # Also test Government employment category directly
    govt_cand = CandidateProfile(
        candidate_id="C_GOVT",
        education_level="higher_secondary",
        practical_skills=["panchayat", "data entry"],
        preferred_job_categories=["Government employment"],
        preferred_employment_types=["temporary"],
        village="Villupuram",
        district="Villupuram",
        state="Tamil Nadu",
    )
    govt_recs = matcher.recommend_jobs_for_candidate(govt_cand, jobs, top_k=5, reference_date=date(2026, 12, 25))
    assert govt_recs[0].job_id == "SYN_JOB_012"


def test_reverse_job_to_candidate_matching_for_all_12_categories() -> None:
    matcher = HybridJobMatcher(min_score_threshold=45.0)
    cands, jobs = _load_synthetic_data()
    for job in jobs:
        top_cands = matcher.recommend_candidates_for_job(job, cands, top_k=5, reference_date=date(2026, 12, 25))
        assert 1 <= len(top_cands) <= 5
        assert top_cands[0].matching_score >= top_cands[-1].matching_score


def test_hybrid_beats_baseline_on_synthetic_scenarios() -> None:
    comparison = evaluate_on_synthetic_scenarios(PROJECT_ROOT)
    base = comparison["baseline_keyword"]
    hyb = comparison["hybrid_phase3"]
    assert hyb["precision_at_5"] > base["precision_at_5"]
    assert hyb["recall_at_5"] > base["recall_at_5"]
    assert hyb["ndcg_at_5"] > base["ndcg_at_5"]
    assert hyb["top1_hit_rate"] > base["top1_hit_rate"]
    assert precision_at_k([1, 0, 1, 0, 0], 5) == 0.4
    assert recall_at_k([1, 0, 1, 0, 0], 2, 5) == 1.0
    assert ndcg_at_k([1, 0, 0, 0, 0], 5) == 1.0
