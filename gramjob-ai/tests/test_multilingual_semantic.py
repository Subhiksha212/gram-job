"""Tests for multilingual Sentence Transformer integration with Phase 3 Hybrid and Phase 4 ML matchers."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import (
    SemanticSimilarityEncoder,
    clear_semantic_caches,
    get_default_local_model_dir,
    get_semantic_cache_stats,
)
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def test_sentence_transformer_weights_verified_and_active() -> None:
    model_dir = get_default_local_model_dir()
    assert (model_dir / "model.safetensors").exists(), "MiniLM weights should be downloaded locally."
    enc = SemanticSimilarityEncoder(backend="sentence_transformer", model_path_or_name=model_dir, allow_fallback_to_tfidf=False)
    assert enc.active_backend == "sentence_transformer"
    vecs = enc.encode_texts(["தையல் வேலை", "Tailoring work"])
    assert vecs.shape == (2, 384)


def test_hybrid_and_ml_ranker_support_sentence_transformer_and_tamil_to_english() -> None:
    hyb_st = HybridJobMatcher(min_score_threshold=45.0, use_sentence_transformer=True)
    ml_st = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=True)
    assert hyb_st.active_semantic_backend == "sentence_transformer"
    assert ml_st.active_semantic_backend == "tfidf+sentence_transformer"

    tamil_cand = CandidateProfile(
        candidate_id="C_TA_ST",
        education_level="none",
        practical_skills=["தையல் மற்றும் துணி தைக்கும் வேலை"],
        preferred_languages=["Tamil"],
        village="Tiruppur",
        state="Tamil Nadu",
    )
    tailor_job = JobVacancy(
        job_id="J_TA_ST",
        title="Garment Tailor & Stitching Operator",
        description="Operate sewing machine for cotton garments.",
        category="Tailoring and handicrafts",
        required_skills=["tailoring", "stitching"],
        employer_verified=True,
        village_or_city="Tiruppur",
        state="Tamil Nadu",
    )
    it_job = JobVacancy(
        job_id="J_IT_ST",
        title="Junior Python Developer",
        description="FastAPI SQL backend software development.",
        category="IT and software",
        required_skills=["Python", "SQL"],
        minimum_education="graduate",
        requires_formal_education=True,
        employer_verified=True,
        village_or_city="Chennai",
        state="Tamil Nadu",
    )

    hyb_recs = hyb_st.recommend_jobs_for_candidate(tamil_cand, [it_job, tailor_job], reference_date=date(2026, 12, 25))
    ml_recs = ml_st.recommend_jobs_for_candidate(tamil_cand, [it_job, tailor_job], reference_date=date(2026, 12, 25))
    assert [r.job_id for r in hyb_recs] == ["J_TA_ST"]
    assert [r.job_id for r in ml_recs] == ["J_TA_ST"]


def test_multilingual_eval_report_generated_cleanly() -> None:
    report_path = PROJECT_ROOT / "data" / "processed" / "multilingual_semantic_eval_report.json"
    assert report_path.exists(), "Run multilingual_semantic_eval.py to generate the comparison report."
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["model_verification"]["disk_info"]["readme_license"] == "apache-2.0"
    assert report["raw_cross_lingual_9_languages"]["minilm_accuracy"] > report["raw_cross_lingual_9_languages"]["tfidf_accuracy"]


def test_calibrated_minilm_ranker_artifact_and_singleton_cache() -> None:
    minilm_model_path = PROJECT_ROOT / "models" / "gramjob_ml_ranker_minilm.joblib"
    existing_model_path = get_default_ranker_path()
    assert existing_model_path.exists()
    assert minilm_model_path.exists(), "Run retrain_minilm.py to generate gramjob_ml_ranker_minilm.joblib."

    # Singleton cache ensures MiniLM is loaded only once across multiple matchers
    clear_semantic_caches()
    r1 = MLJobRanker.load(minilm_model_path, use_sentence_transformer=True)
    r2 = MLJobRanker.load(minilm_model_path, use_sentence_transformer=True)
    stats = get_semantic_cache_stats()
    assert stats["loaded_models"] == 1

    # Verify embedding cache hits on repeated encode
    _ = r1.dense_encoder.encode_texts(["தையல் வேலை", "Garment tailor"])  # type: ignore[union-attr]
    cached_count = get_semantic_cache_stats()["cached_embeddings"]
    assert cached_count >= 2
    _ = r2.dense_encoder.encode_texts(["தையல் வேலை", "Garment tailor"])  # type: ignore[union-attr]
    assert get_semantic_cache_stats()["cached_embeddings"] == cached_count

    # Verify calibrated 5-way report metrics confirm synthetic Precision@5 calibration fix
    retrain_report = json.loads((PROJECT_ROOT / "data" / "processed" / "minilm_retraining_report.json").read_text(encoding="utf-8"))
    new_st_stress = retrain_report["synthetic_rural_stress_5way_comparison"]["4_new_ml_minilm"]
    assert new_st_stress["overall_14_rural_and_urban_profiles"]["precision_at_5"] >= 0.85
    assert new_st_stress["overall_14_rural_and_urban_profiles"]["ndcg_at_5"] == 1.0
    assert new_st_stress["no_formal_education"]["ndcg_at_5"] == 1.0
