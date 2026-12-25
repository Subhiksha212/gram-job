"""Tests for false-positive root-cause fixes, role classification, negative matching, and improved rankers."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.negative_matching_eval import evaluate_negative_and_nomatch_suite
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import map_role_radar_to_category, normalize_skill_text


def test_role_and_title_override_employer_industry() -> None:
    cat = map_role_radar_to_category(
        role_family_hint="frontend",
        industry="Motor Vehicle Manufacturing, Renewable Energy Semiconductor Manufacturing, and Utilities",
        title="Frontend Software Engineer",
    )
    assert cat == "IT and software"

    tailor_cat = map_role_radar_to_category(None, industry="Retail", title="Garment Tailor")
    assert tailor_cat == "Tailoring and handicrafts"


def test_removed_broad_aliases_prevent_cross_category_triggering() -> None:
    # Daily wage in agriculture must NOT trigger construction masonry
    assert normalize_skill_text("Daily wage paddy harvesting and irrigation worker") == ["SKILL_AGRI_FARMING"]
    # Garment factory packaging must NOT trigger tailoring or CNC welding
    assert normalize_skill_text("Garment factory packaging and quality check helper") == ["SKILL_FACTORY_PACKAGING_ASSEMBLY"]
    # CNC machinist / welder must stay distinct from packaging
    assert normalize_skill_text("CNC machine operator and welder") == ["SKILL_FACTORY_MACHINE_WELDING"]


def test_required_vs_transferable_vs_preferred_skills() -> None:
    matcher = HybridJobMatcher(min_score_threshold=45.0)
    job = JobVacancy(
        job_id="J_SKILL_TEST",
        title="Garment Tailor",
        description="Stitching cotton shirts and operating sewing machine.",
        responsibilities="Cut fabric and stitch garments cleanly.",
        category="Tailoring and handicrafts",
        required_skills=["tailoring", "stitching"],
        preferred_skills=["embroidery"],
        employer_verified=True,
        village_or_city="Tiruppur",
        state="Tamil Nadu",
    )
    core_cand = CandidateProfile(
        candidate_id="C_CORE",
        education_level="none",
        practical_skills=["தையல்", "stitching"],
        village="Tiruppur",
        state="Tamil Nadu",
    )
    pref_cand = core_cand.model_copy(update={"candidate_id": "C_PREF", "practical_skills": ["தையல்", "stitching", "embroidery"]})
    trans_only_cand = core_cand.model_copy(update={"candidate_id": "C_TRANS", "practical_skills": [], "transferable_skills": ["tailoring", "stitching"]})

    s_core = matcher.recommend_jobs_for_candidate(core_cand, [job])[0].matching_score
    s_pref = matcher.recommend_jobs_for_candidate(pref_cand, [job])[0].matching_score
    s_trans = matcher.recommend_jobs_for_candidate(trans_only_cand, [job])[0].matching_score
    assert s_pref >= s_core > s_trans


def test_controlled_negative_matching_and_no_match_detection() -> None:
    imp_st_path = PROJECT_ROOT / "models" / "gramjob_ml_ranker_improved_minilm.joblib"
    imp_tf_path = PROJECT_ROOT / "models" / "gramjob_ml_ranker_improved_tfidf.joblib"
    assert imp_st_path.exists() and imp_tf_path.exists()

    hybrid_tf = HybridJobMatcher(min_score_threshold=45.0, use_sentence_transformer=False)
    ranker_tf = MLJobRanker.load(imp_tf_path, use_sentence_transformer=False)
    ranker_st = MLJobRanker.load(imp_st_path, use_sentence_transformer=True)

    neg_eval = evaluate_negative_and_nomatch_suite([
        ("hybrid_tfidf", hybrid_tf),
        ("improved_ml_tfidf", ranker_tf),
        ("improved_ml_minilm", ranker_st),
    ])
    for key in ("hybrid_tfidf", "improved_ml_tfidf", "improved_ml_minilm"):
        assert neg_eval[key]["negative_rejection_rate"] == 1.0
        assert neg_eval[key]["no_match_detection_accuracy"] == 1.0
        assert neg_eval[key]["leaked_false_positives"] == []


def test_improved_eval_report_zero_stress_false_positives_and_negatives() -> None:
    report_path = PROJECT_ROOT / "data" / "processed" / "improved_matching_eval_report.json"
    assert report_path.exists(), "Run train_improved_rankers.py first."
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert report["role_classification_check"]["linkedin_4238704831_category_after_fix"] == "IT and software"
    for model_key in ("3_improved_ml_tfidf", "4_improved_ml_minilm"):
        assert report["synthetic_fp_fn_4way"][model_key]["false_positive_count"] == 0
        assert report["synthetic_fp_fn_4way"][model_key]["false_negative_count"] == 0
        assert report["synthetic_rural_stress_4way"][model_key]["overall_14_rural_and_urban_profiles"]["precision_at_5"] == 1.0
        assert report["synthetic_rural_stress_4way"][model_key]["no_formal_education"]["ndcg_at_5"] == 1.0
