"""Calibrate and retrain the Phase 4 GradientBoosting ML ranker on MiniLM + TF-IDF features.

Preserves the existing `models/gramjob_ml_ranker.joblib` untouched and writes the new
calibrated models separately:
- `models/gramjob_ml_ranker_tfidf_v2.joblib`
- `models/gramjob_ml_ranker_minilm.joblib`

Strict dataset governance:
- Trains ONLY on `pairs_train.csv` (LLM+static labels, gold profiles excluded).
- Tunes/selects ONLY on `pairs_val.csv`.
- Evaluates separately on `pairs_test.csv`, `gold_eval_isolated.json`, and `synthetic_stress_suite.json`.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor

from src.evaluation.phase5_audit import _grouped_p1_p3_p5_r5_ndcg5
from src.evaluation.rural_stress_eval import evaluate_stress_suite
from src.matching.hybrid_matcher import (
    HybridJobMatcher,
    _candidate_semantic_document,
    _job_semantic_document,
)
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import (
    SEMANTIC_MODEL_CARD,
    SemanticSimilarityEncoder,
    clear_semantic_caches,
    get_default_local_model_dir,
    get_semantic_cache_stats,
)
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import normalize_skills_list
from src.training.features import (
    PAIR_FEATURE_NAMES,
    build_feature_matrix_for_pairs,
    role_radar_dicts_to_schemas,
)
from src.training.train_ranker import _load_pair_objects, _mae, _pearson_r


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _tune_gbr_on_validation(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    val_df: pd.DataFrame,
) -> tuple[GradientBoostingRegressor, dict[str, Any]]:
    """Select best GradientBoostingRegressor hyperparameters using validation split only."""
    configs = [
        {"n_estimators": 180, "learning_rate": 0.05, "max_depth": 3, "min_samples_leaf": 10},
        {"n_estimators": 220, "learning_rate": 0.05, "max_depth": 4, "min_samples_leaf": 12},
        {"n_estimators": 250, "learning_rate": 0.04, "max_depth": 3, "min_samples_leaf": 8, "subsample": 0.85},
    ]
    best_model: GradientBoostingRegressor | None = None
    best_info: dict[str, Any] = {}
    best_key = (-1.0, -999.0)

    for cfg in configs:
        est = GradientBoostingRegressor(random_state=42, **cfg)
        est.fit(X_train, y_train)
        preds = np.clip(est.predict(X_val), 0.0, 100.0)
        r_val = _pearson_r(y_val, preds)
        mae_val = _mae(y_val, preds)
        rank_val = _grouped_p1_p3_p5_r5_ndcg5(val_df, preds)
        key = (rank_val["ndcg_at_5"], r_val - mae_val / 100.0)
        if key > best_key:
            best_key = key
            best_model = est
            best_info = {"params": cfg, "val_pearson_r": r_val, "val_mae": mae_val, **rank_val}

    assert best_model is not None
    return best_model, best_info


def _collect_stress_fp_fn_examples(
    matcher: Any,
    suite_path: Path,
) -> dict[str, Any]:
    """Identify false positives (unrelated jobs > threshold) and false negatives (missed expected jobs)."""
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    jobs = [JobVacancy(**j) for j in suite["jobs"]]
    cands = {c["candidate_id"]: CandidateProfile(**c) for c in suite["candidates"]}
    expected = {k: set(v) for k, v in suite["expected_relevant"].items()}

    false_positives: list[dict[str, Any]] = []
    false_negatives: list[dict[str, Any]] = []
    for cid, rel_ids in expected.items():
        cand = cands[cid]
        recs = matcher.recommend_jobs_for_candidate(cand, jobs, top_k=5, reference_date=date(2026, 12, 25))
        rec_ids = [r.job_id for r in recs]
        for r in recs:
            if r.job_id not in rel_ids:
                false_positives.append({
                    "candidate_id": cid,
                    "predicted_job_id": r.job_id,
                    "score": r.matching_score,
                    "reason": r.explanation,
                })
        for missed in sorted(rel_ids - set(rec_ids)):
            false_negatives.append({
                "candidate_id": cid,
                "missed_job_id": missed,
                "returned_top_jobs": rec_ids,
            })

    return {
        "false_positive_count": len(false_positives),
        "false_negative_count": len(false_negatives),
        "false_positives": false_positives[:5],
        "false_negatives": false_negatives[:5],
    }


def run_minilm_calibration_and_comparison() -> dict[str, Any]:
    root = get_project_root()
    rr_dir = root / "data" / "processed" / "role_radar"
    models_dir = root / "models"

    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    job_map, prof_map = role_radar_dicts_to_schemas(jobs_raw, profiles_raw)

    train_df, train_pairs = _load_pair_objects(pd.read_csv(rr_dir / "pairs_train.csv"), prof_map, job_map)
    val_df, val_pairs = _load_pair_objects(pd.read_csv(rr_dir / "pairs_val.csv"), prof_map, job_map)
    test_df, test_pairs = _load_pair_objects(pd.read_csv(rr_dir / "pairs_test.csv"), prof_map, job_map)

    gold_raw = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))
    gold_raw["profile_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[0])
    gold_raw["job_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[1])
    gold_df, gold_pairs = _load_pair_objects(gold_raw, prof_map, job_map)

    tf_enc = SemanticSimilarityEncoder(backend="tfidf")
    st_enc = SemanticSimilarityEncoder(
        backend="sentence_transformer",
        model_path_or_name=get_default_local_model_dir(),
        allow_fallback_to_tfidf=False,
    )

    # 1. Build feature matrices for TF-IDF-only vs MiniLM+TF-IDF
    t0 = time.perf_counter()
    X_train_tf = build_feature_matrix_for_pairs(train_pairs, tf_enc, None)
    X_val_tf = build_feature_matrix_for_pairs(val_pairs, tf_enc, None)
    X_test_tf = build_feature_matrix_for_pairs(test_pairs, tf_enc, None)
    X_gold_tf = build_feature_matrix_for_pairs(gold_pairs, tf_enc, None)
    tf_feat_time_s = round(time.perf_counter() - t0, 2)

    t1 = time.perf_counter()
    X_train_st = build_feature_matrix_for_pairs(train_pairs, tf_enc, st_enc)
    X_val_st = build_feature_matrix_for_pairs(val_pairs, tf_enc, st_enc)
    X_test_st = build_feature_matrix_for_pairs(test_pairs, tf_enc, st_enc)
    X_gold_st = build_feature_matrix_for_pairs(gold_pairs, tf_enc, st_enc)
    st_feat_time_s = round(time.perf_counter() - t1, 2)

    y_train = train_df["composite"].to_numpy(dtype=np.float64)
    y_val = val_df["composite"].to_numpy(dtype=np.float64)
    y_test = test_df["composite"].to_numpy(dtype=np.float64)
    y_gold = gold_df["composite"].to_numpy(dtype=np.float64)

    # 2. Train new TF-IDF-v2 model and new MiniLM+TF-IDF model (preserving existing gramjob_ml_ranker.joblib)
    model_tf_new, val_info_tf = _tune_gbr_on_validation(X_train_tf, y_train, X_val_tf, y_val, val_df)
    model_st_new, val_info_st = _tune_gbr_on_validation(X_train_st, y_train, X_val_st, y_val, val_df)

    new_tf_path = models_dir / "gramjob_ml_ranker_tfidf_v2.joblib"
    new_st_path = models_dir / "gramjob_ml_ranker_minilm.joblib"

    ranker_tf_new = MLJobRanker(
        model=model_tf_new,
        feature_names=PAIR_FEATURE_NAMES,
        metadata={
            "model_variant": "ml_ranker_new_tfidf",
            "tuning_val": val_info_tf,
            "training_pairs": len(train_df),
            "label_provenance": "Role Radar pairs_train (gemini-2.5-flash-lite+static); gold excluded.",
        },
        use_sentence_transformer=False,
    )
    ranker_tf_new.save(new_tf_path)

    ranker_st_new = MLJobRanker(
        model=model_st_new,
        feature_names=PAIR_FEATURE_NAMES,
        metadata={
            "model_variant": "ml_ranker_new_minilm",
            "tuning_val": val_info_st,
            "training_pairs": len(train_df),
            "semantic_model": SEMANTIC_MODEL_CARD,
            "label_provenance": "Role Radar pairs_train (gemini-2.5-flash-lite+static); gold excluded.",
        },
        use_sentence_transformer=True,
    )
    ranker_st_new.save(new_st_path)

    # Load existing Phase 4 model under both TF-IDF and MiniLM backends
    existing_path = get_default_ranker_path()
    ranker_old_tf = MLJobRanker.load(existing_path, use_sentence_transformer=False)
    ranker_old_st = MLJobRanker.load(existing_path, use_sentence_transformer=True)
    hybrid_st = HybridJobMatcher(min_score_threshold=45.0, use_sentence_transformer=True)

    # 3. Compute Role Radar Validation / Test / Gold metrics for all 5 configurations
    def _hybrid_preds(pairs: list[tuple[CandidateProfile, JobVacancy]], X_st: np.ndarray) -> np.ndarray:
        tf_idx = PAIR_FEATURE_NAMES.index("tfidf_similarity")
        dn_idx = PAIR_FEATURE_NAMES.index("dense_semantic_similarity")
        scores = []
        for idx, (cand, job) in enumerate(pairs):
            sem = float(max(X_st[idx, tf_idx], X_st[idx, dn_idx]))
            scores.append(hybrid_st.score_pair_with_semantic(cand, job, sem)[0].matching_score)
        return np.asarray(scores, dtype=np.float64)

    def _pack(df_split: pd.DataFrame, y_true: np.ndarray, preds: np.ndarray) -> dict[str, Any]:
        return {
            "pearson_r": _pearson_r(y_true, preds),
            "mae": _mae(y_true, preds),
            **_grouped_p1_p3_p5_r5_ndcg5(df_split, preds),
        }

    eval_splits = {}
    for split_name, df_s, y_s, pairs_s, X_tf_s, X_st_s in [
        ("validation_llm_labels", val_df, y_val, val_pairs, X_val_tf, X_val_st),
        ("test_llm_labels", test_df, y_test, test_pairs, X_test_tf, X_test_st),
        ("gold_eval_human_reviewed", gold_df, y_gold, gold_pairs, X_gold_tf, X_gold_st),
    ]:
        eval_splits[split_name] = {
            "1_existing_ml_tfidf": _pack(df_s, y_s, ranker_old_tf.predict_feature_matrix(X_tf_s)),
            "2_existing_ml_minilm": _pack(df_s, y_s, ranker_old_st.predict_feature_matrix(X_st_s)),
            "3_new_ml_tfidf": _pack(df_s, y_s, ranker_tf_new.predict_feature_matrix(X_tf_s)),
            "4_new_ml_minilm": _pack(df_s, y_s, ranker_st_new.predict_feature_matrix(X_st_s)),
            "5_hybrid_minilm": _pack(df_s, y_s, _hybrid_preds(pairs_s, X_st_s)),
        }

    # 4. Evaluate all 5 configurations on the Synthetic Rural Stress Suite (is_synthetic=True)
    stress_5way = evaluate_stress_suite([
        ("1_existing_ml_tfidf", ranker_old_tf),
        ("2_existing_ml_minilm", ranker_old_st),
        ("3_new_ml_tfidf", ranker_tf_new),
        ("4_new_ml_minilm", ranker_st_new),
        ("5_hybrid_minilm", hybrid_st),
    ])

    suite_path = root / "data" / "synthetic" / "synthetic_stress_suite.json"
    fp_fn_by_config = {
        "1_existing_ml_tfidf": _collect_stress_fp_fn_examples(ranker_old_tf, suite_path),
        "2_existing_ml_minilm": _collect_stress_fp_fn_examples(ranker_old_st, suite_path),
        "4_new_ml_minilm": _collect_stress_fp_fn_examples(ranker_st_new, suite_path),
        "5_hybrid_minilm": _collect_stress_fp_fn_examples(hybrid_st, suite_path),
    }

    # 5. Cold vs cached latency measurement for singleton + embedding cache
    suite_json = json.loads(suite_path.read_text(encoding="utf-8"))
    s_cand = CandidateProfile(**suite_json["candidates"][0])
    s_jobs = [JobVacancy(**j) for j in suite_json["jobs"]]

    clear_semantic_caches()
    t_cold = time.perf_counter()
    _ = ranker_st_new.recommend_jobs_for_candidate(s_cand, s_jobs, top_k=5, reference_date=date(2026, 12, 25))
    cold_18_jobs_ms = round((time.perf_counter() - t_cold) * 1000.0, 2)

    t_warm = time.perf_counter()
    _ = ranker_st_new.recommend_jobs_for_candidate(s_cand, s_jobs, top_k=5, reference_date=date(2026, 12, 25))
    warm_18_jobs_ms = round((time.perf_counter() - t_warm) * 1000.0, 2)

    new_st_importances = {
        name: round(float(imp), 4)
        for name, imp in sorted(
            zip(PAIR_FEATURE_NAMES, model_st_new.feature_importances_),
            key=lambda pair: pair[1],
            reverse=True,
        )
    }

    report = {
        "artifacts": {
            "existing_model_preserved": str(existing_path),
            "existing_size_kb": round(existing_path.stat().st_size / 1024.0, 2),
            "new_tfidf_model": str(new_tf_path),
            "new_tfidf_size_kb": round(new_tf_path.stat().st_size / 1024.0, 2),
            "new_minilm_model": str(new_st_path),
            "new_minilm_size_kb": round(new_st_path.stat().st_size / 1024.0, 2),
        },
        "training_details": {
            "train_pairs": len(train_df),
            "val_pairs": len(val_df),
            "test_pairs": len(test_df),
            "gold_pairs_isolated": len(gold_df),
            "tfidf_feature_extraction_s": tf_feat_time_s,
            "minilm_feature_extraction_s": st_feat_time_s,
            "new_tfidf_val_tuning": val_info_tf,
            "new_minilm_val_tuning": val_info_st,
            "new_minilm_feature_importances": new_st_importances,
        },
        "real_and_gold_5way_comparison": eval_splits,
        "synthetic_rural_stress_5way_comparison": stress_5way,
        "synthetic_fp_fn_examples": fp_fn_by_config,
        "optimization_and_latency": {
            "cache_stats": get_semantic_cache_stats(),
            "new_minilm_cold_1_cand_18_jobs_ms": cold_18_jobs_ms,
            "new_minilm_warm_cached_1_cand_18_jobs_ms": warm_18_jobs_ms,
        },
    }

    out_path = root / "data" / "processed" / "minilm_retraining_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = run_minilm_calibration_and_comparison()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
