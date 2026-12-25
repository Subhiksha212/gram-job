"""Phase 4 tests: split isolation, reproducible features, joblib persistence, semantic encoder, and ML ranker fairness."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.matching.ml_ranker import MLJobRanker
from src.matching.semantic_encoder import SemanticSimilarityEncoder, get_default_local_model_dir
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.training.features import PAIR_FEATURE_NAMES, build_feature_matrix_for_pairs


def test_role_radar_splits_have_zero_profile_or_gold_leakage() -> None:
    rr_dir = PROJECT_ROOT / "data" / "processed" / "role_radar"
    train_df = pd.read_csv(rr_dir / "pairs_train.csv")
    val_df = pd.read_csv(rr_dir / "pairs_val.csv")
    test_df = pd.read_csv(rr_dir / "pairs_test.csv")
    gold_df = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))

    gold_pids = {str(pid).split("_", 1)[0] for pid in gold_df["pair_id"]}
    tr_pids = set(train_df["profile_id"].astype(str))
    va_pids = set(val_df["profile_id"].astype(str))
    te_pids = set(test_df["profile_id"].astype(str))

    assert tr_pids.isdisjoint(va_pids)
    assert tr_pids.isdisjoint(te_pids)
    assert va_pids.isdisjoint(te_pids)
    assert tr_pids.isdisjoint(gold_pids)
    assert va_pids.isdisjoint(gold_pids)
    assert te_pids.isdisjoint(gold_pids)


def test_feature_matrix_reproducible_and_fair() -> None:
    for forbidden in ("gender", "caste", "religion", "age"):
        assert all(forbidden not in feat for feat in PAIR_FEATURE_NAMES)

    cand = CandidateProfile(
        candidate_id="C1",
        education_level="none",
        practical_skills=["தையல்", "நெசவு"],
        village="Tiruppur",
        state="Tamil Nadu",
    )
    job = JobVacancy(
        job_id="J1",
        title="Garment Tailor",
        description="Tailoring and stitching",
        category="Tailoring and handicrafts",
        required_skills=["tailoring", "stitching"],
        minimum_education="none",
        requires_formal_education=False,
        employer_verified=True,
        village_or_city="Tiruppur",
        state="Tamil Nadu",
    )
    X1 = build_feature_matrix_for_pairs([(cand, job)])
    X2 = build_feature_matrix_for_pairs([(cand, job)])
    assert X1.shape == (1, len(PAIR_FEATURE_NAMES))
    assert np.allclose(X1, X2)
    edu_idx = PAIR_FEATURE_NAMES.index("education_compatibility")
    assert X1[0, edu_idx] == 1.0  # No penalty when formal education is not required


def test_semantic_encoder_tfidf_and_fallback() -> None:
    enc_tf = SemanticSimilarityEncoder(backend="tfidf")
    sims = enc_tf.similarity_one_to_many("tailor stitching cotton", ["garment tailor stitching", "python backend sql"])
    assert sims[0] > sims[1]

    # Non-existent local weights cleanly fall back to tfidf when allowed
    enc_fb = SemanticSimilarityEncoder(backend="sentence_transformer", model_path_or_name="nonexistent_dir_xyz", allow_fallback_to_tfidf=True)
    assert enc_fb.active_backend == "tfidf"


def test_ml_ranker_joblib_save_load_and_fairness(tmp_path: Path) -> None:
    synth_dir = PROJECT_ROOT / "data" / "synthetic"
    cands = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]

    # Train lightweight deterministic Ridge estimator on small synthetic feature pairs for unit test
    X_dummy = np.array([
        [1, 1, 1, 0.8, 0.8, 1, 1, 1, 1, 1, 1, 0.8],
        [0, 0, 0, 0.0, 0.0, 0, 0.2, 0.2, 1, 0.5, 0.2, 0.0],
    ], dtype=np.float32)
    y_dummy = np.array([92.0, 25.0], dtype=np.float64)
    model = Ridge(alpha=1.0).fit(X_dummy, y_dummy)

    ranker = MLJobRanker(model=model, use_sentence_transformer=False)
    save_path = tmp_path / "test_ranker.joblib"
    ranker.save(save_path)
    assert save_path.exists()

    reloaded = MLJobRanker.load(save_path, use_sentence_transformer=False)
    # Check candidate with no formal education (`SYN_CAND_009`, Tamil tailoring)
    tamil_tailor = next(c for c in cands if c.candidate_id == "SYN_CAND_009")
    recs = reloaded.recommend_jobs_for_candidate(tamil_tailor, jobs, top_k=5, reference_date=date(2026, 12, 25))
    assert [r.job_id for r in recs] == ["SYN_JOB_006"]
    assert recs[0].matching_score >= 65.0

    # Check "No suitable jobs found"
    it_only = [j for j in jobs if j.category == "IT and software"]
    resp = reloaded.recommend_with_status(tamil_tailor, it_only, reference_date=date(2026, 12, 25))
    assert resp.status == "no_suitable_jobs_found"
    assert resp.recommendations == []


def test_optional_sentence_transformer_if_cached() -> None:
    model_dir = get_default_local_model_dir()
    if not (model_dir / "model.safetensors").exists():
        return  # Optional model not downloaded in offline CI environment
    enc = SemanticSimilarityEncoder(backend="sentence_transformer", model_path_or_name=model_dir, allow_fallback_to_tfidf=False)
    assert enc.active_backend == "sentence_transformer"
    sims = enc.similarity_one_to_many("தையல் மற்றும் துணி தைத்தல்", ["Garment tailor and sewing machine operator", "Python backend engineer"])
    assert sims[0] > sims[1]


def test_saved_production_ml_ranker_artifact_loads_and_preserves_inclusivity() -> None:
    artifact = PROJECT_ROOT / "models" / "gramjob_ml_ranker.joblib"
    assert artifact.exists(), "Run train_ranker.py before running Phase 4 tests."
    ranker = MLJobRanker.load(artifact, use_sentence_transformer=False)

    synth_dir = PROJECT_ROOT / "data" / "synthetic"
    cands = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]

    # No-formal-education mason + Tamil farmer + Python graduate all get accurate #1 matches
    cand_map = {c.candidate_id: c for c in cands}
    assert ranker.recommend_jobs_for_candidate(cand_map["SYN_CAND_001"], jobs, reference_date=date(2026, 12, 25))[0].job_id == "SYN_JOB_001"
    assert ranker.recommend_jobs_for_candidate(cand_map["SYN_CAND_002"], jobs, reference_date=date(2026, 12, 25))[0].job_id == "SYN_JOB_002"
    assert ranker.recommend_jobs_for_candidate(cand_map["SYN_CAND_005"], jobs, reference_date=date(2026, 12, 25))[0].job_id == "SYN_JOB_005"
