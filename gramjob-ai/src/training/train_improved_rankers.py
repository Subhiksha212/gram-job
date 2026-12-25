"""Train improved ML rankers separately and run the 4-way evaluation comparison.

Preserves all existing models (`gramjob_ml_ranker.joblib`, `gramjob_ml_ranker_minilm.joblib`,
`gramjob_ml_ranker_tfidf_v2.joblib`) and writes the improved 15-feature models separately:
- `models/gramjob_ml_ranker_improved_tfidf.joblib`
- `models/gramjob_ml_ranker_improved_minilm.joblib`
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

from src.evaluation.negative_matching_eval import evaluate_negative_and_nomatch_suite
from src.evaluation.phase5_audit import _grouped_p1_p3_p5_r5_ndcg5
from src.evaluation.rural_stress_eval import evaluate_stress_suite
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import SEMANTIC_MODEL_CARD, SemanticSimilarityEncoder, get_default_local_model_dir
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.training.features import (
    IMPROVED_PAIR_FEATURE_NAMES,
    PAIR_FEATURE_NAMES,
    build_feature_matrix_for_pairs,
    role_radar_dicts_to_schemas,
)
from src.training.retrain_minilm import _collect_stress_fp_fn_examples, _tune_gbr_on_validation
from src.training.train_ranker import _load_pair_objects, _mae, _pearson_r


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def run_improved_training_and_evaluation() -> dict[str, Any]:
    root = get_project_root()
    rr_dir = root / "data" / "processed" / "role_radar"
    models_dir = root / "models"

    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    job_map, prof_map = role_radar_dicts_to_schemas(jobs_raw, profiles_raw)

    # Verify software engineer at manufacturing company fix in cleaned jobs
    j43 = job_map.get("linkedin_4238704831")
    j43_cat = j43.category if j43 else None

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

    # Extract 15-feature matrices (first 12 columns match PAIR_FEATURE_NAMES for existing models!)
    X_train_tf15 = build_feature_matrix_for_pairs(train_pairs, tf_enc, None, IMPROVED_PAIR_FEATURE_NAMES)
    X_val_tf15 = build_feature_matrix_for_pairs(val_pairs, tf_enc, None, IMPROVED_PAIR_FEATURE_NAMES)
    X_test_tf15 = build_feature_matrix_for_pairs(test_pairs, tf_enc, None, IMPROVED_PAIR_FEATURE_NAMES)
    X_gold_tf15 = build_feature_matrix_for_pairs(gold_pairs, tf_enc, None, IMPROVED_PAIR_FEATURE_NAMES)

    X_train_st15 = build_feature_matrix_for_pairs(train_pairs, tf_enc, st_enc, IMPROVED_PAIR_FEATURE_NAMES)
    X_val_st15 = build_feature_matrix_for_pairs(val_pairs, tf_enc, st_enc, IMPROVED_PAIR_FEATURE_NAMES)
    X_test_st15 = build_feature_matrix_for_pairs(test_pairs, tf_enc, st_enc, IMPROVED_PAIR_FEATURE_NAMES)
    X_gold_st15 = build_feature_matrix_for_pairs(gold_pairs, tf_enc, st_enc, IMPROVED_PAIR_FEATURE_NAMES)

    y_train = train_df["composite"].to_numpy(dtype=np.float64)
    y_val = val_df["composite"].to_numpy(dtype=np.float64)
    y_test = test_df["composite"].to_numpy(dtype=np.float64)
    y_gold = gold_df["composite"].to_numpy(dtype=np.float64)

    # Train improved 15-feature models on Role Radar training split + validation tuning
    imp_tf_model, imp_tf_val = _tune_gbr_on_validation(X_train_tf15, y_train, X_val_tf15, y_val, val_df)
    imp_st_model, imp_st_val = _tune_gbr_on_validation(X_train_st15, y_train, X_val_st15, y_val, val_df)

    imp_tf_path = models_dir / "gramjob_ml_ranker_improved_tfidf.joblib"
    imp_st_path = models_dir / "gramjob_ml_ranker_improved_minilm.joblib"

    ranker_imp_tf = MLJobRanker(
        model=imp_tf_model,
        feature_names=IMPROVED_PAIR_FEATURE_NAMES,
        metadata={
            "model_variant": "improved_ml_tfidf",
            "tuning_val": imp_tf_val,
            "training_pairs": len(train_df),
            "label_provenance": "Role Radar pairs_train (gemini-2.5-flash-lite+static); gold excluded.",
        },
        use_sentence_transformer=False,
    )
    ranker_imp_tf.save(imp_tf_path)

    ranker_imp_st = MLJobRanker(
        model=imp_st_model,
        feature_names=IMPROVED_PAIR_FEATURE_NAMES,
        metadata={
            "model_variant": "improved_ml_minilm",
            "tuning_val": imp_st_val,
            "training_pairs": len(train_df),
            "semantic_model": SEMANTIC_MODEL_CARD,
            "label_provenance": "Role Radar pairs_train (gemini-2.5-flash-lite+static); gold excluded.",
        },
        use_sentence_transformer=True,
    )
    ranker_imp_st.save(imp_st_path)

    # Load existing models (preserved untouched)
    ranker_old_tf = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=False)
    ranker_old_st = MLJobRanker.load(models_dir / "gramjob_ml_ranker_minilm.joblib", use_sentence_transformer=True)

    def _pack(df_split: pd.DataFrame, y_true: np.ndarray, preds: np.ndarray) -> dict[str, Any]:
        return {
            "pearson_r": _pearson_r(y_true, preds),
            "mae": _mae(y_true, preds),
            **_grouped_p1_p3_p5_r5_ndcg5(df_split, preds),
        }

    n12 = len(PAIR_FEATURE_NAMES)
    real_4way: dict[str, Any] = {}
    for split_name, df_s, y_s, X_tf15, X_st15 in [
        ("validation_llm_labels", val_df, y_val, X_val_tf15, X_val_st15),
        ("test_llm_labels", test_df, y_test, X_test_tf15, X_test_st15),
        ("gold_eval_human_reviewed", gold_df, y_gold, X_gold_tf15, X_gold_st15),
    ]:
        real_4way[split_name] = {
            "1_existing_ml_tfidf": _pack(df_s, y_s, ranker_old_tf.predict_feature_matrix(X_tf15[:, :n12])),
            "2_existing_ml_minilm": _pack(df_s, y_s, ranker_old_st.predict_feature_matrix(X_st15[:, :n12])),
            "3_improved_ml_tfidf": _pack(df_s, y_s, ranker_imp_tf.predict_feature_matrix(X_tf15)),
            "4_improved_ml_minilm": _pack(df_s, y_s, ranker_imp_st.predict_feature_matrix(X_st15)),
        }

    matchers_4 = [
        ("1_existing_ml_tfidf", ranker_old_tf),
        ("2_existing_ml_minilm", ranker_old_st),
        ("3_improved_ml_tfidf", ranker_imp_tf),
        ("4_improved_ml_minilm", ranker_imp_st),
    ]
    stress_4way = evaluate_stress_suite(matchers_4)
    negative_4way = evaluate_negative_and_nomatch_suite(matchers_4)

    suite_path = root / "data" / "synthetic" / "synthetic_stress_suite.json"
    fp_fn_4way = {
        name: _collect_stress_fp_fn_examples(matcher, suite_path)
        for name, matcher in matchers_4
    }

    report = {
        "role_classification_check": {
            "linkedin_4238704831_title": j43.title if j43 else None,
            "linkedin_4238704831_category_after_fix": j43_cat,
        },
        "artifacts": {
            "existing_ml_tfidf": str(get_default_ranker_path()),
            "existing_ml_minilm": str(models_dir / "gramjob_ml_ranker_minilm.joblib"),
            "improved_ml_tfidf": str(imp_tf_path),
            "improved_ml_tfidf_size_kb": round(imp_tf_path.stat().st_size / 1024.0, 2),
            "improved_ml_minilm": str(imp_st_path),
            "improved_ml_minilm_size_kb": round(imp_st_path.stat().st_size / 1024.0, 2),
        },
        "real_and_gold_4way_comparison": real_4way,
        "synthetic_rural_stress_4way": stress_4way,
        "synthetic_fp_fn_4way": fp_fn_4way,
        "controlled_negative_and_nomatch_4way": negative_4way,
    }

    out_path = root / "data" / "processed" / "improved_matching_eval_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_improved_training_and_evaluation()
    print(json.dumps(res, indent=2, ensure_ascii=False))
