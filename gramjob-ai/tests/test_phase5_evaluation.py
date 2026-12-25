"""Phase 5 comprehensive tests: reliability, duplicates, Govt guidance, 8-language stress suite, and audit."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys

import pytest
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.rural_stress_eval import evaluate_stress_suite
from src.government.guidance import (
    GovernmentGuidanceService,
    VerifiedGovtNotification,
    is_official_government_url,
)
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.vacancy_filter import filter_eligible_vacancies
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def test_duplicate_expired_unverified_and_malformed_vacancies() -> None:
    valid = JobVacancy(
        job_id="J_DUP", title="Tailor", description="Cotton tailoring", category="Tailoring and handicrafts",
        required_skills=["tailoring"], employer_name="Kongu", employer_verified=True,
        village_or_city="Tiruppur", state="Tamil Nadu", application_deadline="2027-03-01",
    )
    dup_id = valid.model_copy()
    dup_sig = valid.model_copy(update={"job_id": "J_DUP_2"})
    bad_deadline = valid.model_copy(update={"job_id": "J_BAD_DATE", "application_deadline": "not-a-date"})
    expired = valid.model_copy(update={"job_id": "J_EXP", "application_deadline": "2024-05-01"})
    unverified = valid.model_copy(update={"job_id": "J_UNV", "employer_verified": False})

    filtered = filter_eligible_vacancies(
        [valid, dup_id, dup_sig, bad_deadline, expired, unverified],
        reference_date=date(2026, 12, 25),
    )
    assert [j.job_id for j in filtered] == ["J_DUP"]

    # Negative experience or salary is rejected cleanly by Pydantic validation
    with pytest.raises(ValidationError):
        CandidateProfile(candidate_id="BAD", experience_years=-2.0)


def test_government_guidance_module_strictly_separate_and_verified() -> None:
    service = GovernmentGuidanceService()
    cand = CandidateProfile(
        candidate_id="C_GOV",
        education_level="higher_secondary",
        village="Kannalam",
        state="Tamil Nadu",
    )

    # Empty feed never invents fake vacancies
    empty_resp = service.check_eligibility(cand, [], candidate_age=22)
    assert empty_resp.status == "no_verified_notifications_loaded"
    assert empty_resp.results == []
    assert any("ncs.gov.in" in p["url"] for p in empty_resp.official_portals)

    assert is_official_government_url("https://www.tnpsc.gov.in/notifications") is True
    assert is_official_government_url("https://fake-govt-portal.com/apply") is False

    valid_notice = VerifiedGovtNotification(
        notification_id="GOV_1",
        title="Sample Reference Notice",
        issuing_authority="TNPSC",
        min_education="higher_secondary",
        min_age=18,
        max_age=32,
        official_source_url="https://www.tnpsc.gov.in/",
        application_deadline="2027-02-15",
        verified_official=True,
    )
    non_gov = valid_notice.model_copy(update={"notification_id": "FAKE_1", "official_source_url": "https://unofficial.org/"})
    unverified = valid_notice.model_copy(update={"notification_id": "UNV_1", "verified_official": False})
    expired = valid_notice.model_copy(update={"notification_id": "EXP_1", "application_deadline": "2024-01-01"})

    resp = service.check_eligibility(cand, [valid_notice, non_gov, unverified, expired], candidate_age=22, reference_date=date(2026, 12, 25))
    assert len(resp.results) == 1
    assert resp.results[0].eligible is True
    assert resp.results[0].meets_education is True
    assert resp.results[0].meets_age is True


def test_rural_stress_suite_8_languages_and_accessibility_subgroups() -> None:
    ranker = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=False)
    hybrid = HybridJobMatcher(min_score_threshold=45.0)
    stress = evaluate_stress_suite([
        ("hybrid_phase3", hybrid),
        ("ml_ranker_phase4", ranker),
    ])

    for model_key in ("hybrid_phase3", "ml_ranker_phase4"):
        for subgroup in (
            "overall_14_rural_and_urban_profiles",
            "no_formal_education",
            "limited_experience_le_0_5_yrs",
            "regional_indian_languages_8_langs",
            "non_smartphone_e_sevai_assisted",
            "incomplete_profile",
        ):
            assert stress[model_key][subgroup]["recall_at_5"] == 1.0
            assert stress[model_key][subgroup]["ndcg_at_5"] >= 0.95

    assert stress["government_guidance_check"]["rejected_non_gov_domain"] is True


def test_phase5_audit_report_integrity() -> None:
    report_path = PROJECT_ROOT / "data" / "processed" / "phase5_evaluation_report.json"
    assert report_path.exists(), "Run phase5_audit.py to generate phase5_evaluation_report.json."
    report = json.loads(report_path.read_text(encoding="utf-8"))
    audit = report["leakage_and_parity_audit"]
    assert audit["zero_train_val_profile_overlap"] is True
    assert audit["zero_train_test_profile_overlap"] is True
    assert audit["zero_val_test_profile_overlap"] is True
    assert audit["zero_gold_profile_overlap_with_splits"] is True
    assert audit["zero_target_leakage_in_features"] is True
    assert audit["zero_protected_attributes_in_features"] is True
    assert audit["reproducibility_max_abs_diff"] == 0.0
    assert audit["train_inference_feature_parity_max_diff"] < 1e-5
