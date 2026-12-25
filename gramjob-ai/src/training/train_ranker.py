"""Phase 4: Train, tune, evaluate, and persist the Scikit-learn ML ranking model.

Strict dataset governance:
- Trains ONLY on `pairs_train.csv` (LLM+static labels, gold profiles excluded).
- Tunes and selects best Scikit-learn model on `pairs_val.csv`.
- Evaluates held-out generalization on `pairs_test.csv` (overall + category-wise).
- Evaluates isolated benchmark on `gold_eval_isolated.json` (documented human-reviewed pairs).
- Evaluates rural/multilingual/no-formal-edu fairness separately on `data/synthetic/`
  without mixing synthetic records into training or real-world metrics.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.evaluation.ranking_metrics import ndcg_at_k, precision_at_k, recall_at_k
from src.matching.baseline import SimpleKeywordBaselineMatcher
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import SEMANTIC_MODEL_CARD, SemanticSimilarityEncoder
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.training.features import (
    PAIR_FEATURE_NAMES,
    build_feature_matrix_for_pairs,
    role_radar_dicts_to_schemas,
)


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _pearson_r(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(y_true) < 2 or np.std(y_true) == 0 or np.std(y_pred) == 0:
        return 0.0
    return round(float(np.corrcoef(y_true, y_pred)[0, 1]), 4)


def _mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    if len(y_true) == 0:
        return 0.0
    return round(float(np.mean(np.abs(y_true - y_pred))), 2)


def _ranking_metrics_grouped(
    df: pd.DataFrame,
    scores: np.ndarray,
    group_col: str = "profile_id",
    positive_threshold: float = 75.0,
) -> dict[str, float]:
    """Compute Precision@5, Recall@5, and NDCG@5 grouped by candidate profile."""
    work = df.copy()
    work["pred_score"] = scores

    p5_list, r5_list, ndcg5_list = [], [], []
    for _, grp in work.groupby(group_col):
        if "pair_type" in grp.columns:
            relevances_all = (grp["pair_type"] == "positive").astype(float).tolist()
        else:
            relevances_all = (grp["composite"] >= positive_threshold).astype(float).tolist()

        total_rel = int(sum(relevances_all))
        if total_rel == 0:
            continue

        ranked = grp.sort_values("pred_score", ascending=False)
        if "pair_type" in ranked.columns:
            ranked_rel = (ranked["pair_type"] == "positive").astype(float).tolist()
        else:
            ranked_rel = (ranked["composite"] >= positive_threshold).astype(float).tolist()

        p5_list.append(precision_at_k(ranked_rel, k=5))
        r5_list.append(recall_at_k(ranked_rel, total_rel, k=5))
        ndcg5_list.append(ndcg_at_k(ranked_rel, k=5))

    return {
        "num_eval_groups": len(p5_list),
        "precision_at_5": round(float(np.mean(p5_list)) if p5_list else 0.0, 4),
        "recall_at_5": round(float(np.mean(r5_list)) if r5_list else 0.0, 4),
        "ndcg_at_5": round(float(np.mean(ndcg5_list)) if ndcg5_list else 0.0, 4),
    }


def _load_pair_objects(
    df: pd.DataFrame,
    prof_map: dict[str, CandidateProfile],
    job_map: dict[str, JobVacancy],
) -> tuple[pd.DataFrame, list[tuple[CandidateProfile, JobVacancy]]]:
    valid_rows = []
    pairs: list[tuple[CandidateProfile, JobVacancy]] = []
    for idx, row in df.iterrows():
        pid = str(row["profile_id"])
        jid = str(row["job_id"])
        if pid in prof_map and jid in job_map:
            valid_rows.append(idx)
            pairs.append((prof_map[pid], job_map[jid]))
    return df.loc[valid_rows].reset_index(drop=True), pairs


def _score_baseline_and_hybrid_on_pairs(
    pairs: list[tuple[CandidateProfile, JobVacancy]],
    dense_encoder: SemanticSimilarityEncoder | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    baseline = SimpleKeywordBaselineMatcher()
    hybrid = HybridJobMatcher(min_score_threshold=0.0)
    tf_encoder = SemanticSimilarityEncoder(backend="tfidf")

    from src.matching.hybrid_matcher import _candidate_semantic_document, _job_semantic_document
    from src.skills.normalizer import normalize_skills_list

    cand_docs = [
        _candidate_semantic_document(c, normalize_skills_list([*c.canonical_skills, *c.practical_skills, *c.professional_skills, c.previous_occupation or ""]))
        for c, _ in pairs
    ]
    job_docs = [
        _job_semantic_document(j, list(dict.fromkeys([*j.canonical_required_skills, *normalize_skills_list([j.title, j.description, *j.required_skills])])))
        for _, j in pairs
    ]
    tf_sims = tf_encoder.similarity_pairs_batch(cand_docs, job_docs)
    if dense_encoder is not None and dense_encoder.active_backend == "sentence_transformer":
        dn_sims = dense_encoder.similarity_pairs_batch(cand_docs, job_docs)
        sems = [max(t, d) for t, d in zip(tf_sims, dn_sims)]
    else:
        sems = tf_sims

    base_scores = np.array([baseline.score_pair(c, j).matching_score for c, j in pairs], dtype=np.float64)
    hyb_scores = np.array(
        [hybrid.score_pair_with_semantic(c, j, sem)[0].matching_score for (c, j), sem in zip(pairs, sems)],
        dtype=np.float64,
    )
    return base_scores, hyb_scores


def _evaluate_synthetic_subgroups(
    root: Path,
    matchers: list[tuple[str, Any]],
) -> dict[str, Any]:
    """Evaluate all matchers on clearly labelled synthetic rural/multilingual/no-formal-edu scenarios."""
    synth_dir = root / "data" / "synthetic"
    candidates = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]
    scenarios = json.loads((synth_dir / "synthetic_eval_scenarios.json").read_text(encoding="utf-8"))

    cand_map = {c.candidate_id: c for c in candidates}
    rel_by_cand: dict[str, set[str]] = {}
    for row in scenarios:
        if row["expected_relevant"] == 1:
            rel_by_cand.setdefault(row["candidate_id"], set()).add(row["job_id"])

    no_edu_cids = {cid for cid in rel_by_cand if cand_map[cid].education_level == "none"}
    multilingual_cids = {
        cid for cid in rel_by_cand
        if any(lang != "English" for lang in cand_map[cid].preferred_languages)
        and any(not s.isascii() for s in cand_map[cid].practical_skills)
    }

    def _run_subset(matcher: Any, subset_cids: set[str]) -> dict[str, float]:
        p5s, r5s, ndcg5s = [], [], []
        for cid in sorted(subset_cids):
            rel_ids = rel_by_cand[cid]
            recs = matcher.recommend_jobs_for_candidate(
                cand_map[cid], jobs, top_k=5, reference_date=date(2026, 12, 25)
            )
            rels = [1.0 if r.job_id in rel_ids else 0.0 for r in recs]
            full_rels = rels + [0.0] * max(0, len(rel_ids) - sum(int(x) for x in rels))
            p5s.append(precision_at_k(rels, k=5))
            r5s.append(recall_at_k(rels, len(rel_ids), k=5))
            ndcg5s.append(ndcg_at_k(full_rels, k=5))
        return {
            "num_candidates": len(subset_cids),
            "precision_at_5": round(float(np.mean(p5s)) if p5s else 0.0, 4),
            "recall_at_5": round(float(np.mean(r5s)) if r5s else 0.0, 4),
            "ndcg_at_5": round(float(np.mean(ndcg5s)) if ndcg5s else 0.0, 4),
        }

    out: dict[str, Any] = {}
    for name, matcher in matchers:
        out[name] = {
            "all_synthetic_scenarios": _run_subset(matcher, set(rel_by_cand.keys())),
            "no_formal_education_subset": _run_subset(matcher, no_edu_cids),
            "non_english_multilingual_subset": _run_subset(matcher, multilingual_cids),
        }
    return out


def run_phase4_training(use_sentence_transformer: bool = True) -> dict[str, Any]:
    """Train candidate Scikit-learn rankers, select best on validation set, save joblib, and evaluate."""
    root = get_project_root()
    rr_dir = root / "data" / "processed" / "role_radar"

    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    job_map, prof_map = role_radar_dicts_to_schemas(jobs_raw, profiles_raw)

    train_raw = pd.read_csv(rr_dir / "pairs_train.csv")
    val_raw = pd.read_csv(rr_dir / "pairs_val.csv")
    test_raw = pd.read_csv(rr_dir / "pairs_test.csv")
    gold_raw = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))
    gold_raw["profile_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[0])
    gold_raw["job_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[1])

    train_df, train_pairs = _load_pair_objects(train_raw, prof_map, job_map)
    val_df, val_pairs = _load_pair_objects(val_raw, prof_map, job_map)
    test_df, test_pairs = _load_pair_objects(test_raw, prof_map, job_map)
    gold_df, gold_pairs = _load_pair_objects(gold_raw, prof_map, job_map)

    tf_encoder = SemanticSimilarityEncoder(backend="tfidf")
    dense_encoder = (
        SemanticSimilarityEncoder(backend="sentence_transformer", allow_fallback_to_tfidf=True)
        if use_sentence_transformer
        else None
    )
    st_active = bool(dense_encoder is not None and dense_encoder.active_backend == "sentence_transformer")

    t_feat_start = time.perf_counter()
    X_train = build_feature_matrix_for_pairs(train_pairs, tf_encoder, dense_encoder)
    X_val = build_feature_matrix_for_pairs(val_pairs, tf_encoder, dense_encoder)
    X_test = build_feature_matrix_for_pairs(test_pairs, tf_encoder, dense_encoder)
    X_gold = build_feature_matrix_for_pairs(gold_pairs, tf_encoder, dense_encoder)
    feature_time_s = round(time.perf_counter() - t_feat_start, 2)

    y_train = train_df["composite"].to_numpy(dtype=np.float64)
    y_val = val_df["composite"].to_numpy(dtype=np.float64)
    y_test = test_df["composite"].to_numpy(dtype=np.float64)
    y_gold = gold_df["composite"].to_numpy(dtype=np.float64)

    # Compare Scikit-learn candidate models on validation split
    candidates_models = {
        "ridge_l2": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
        "random_forest": RandomForestRegressor(
            n_estimators=200, max_depth=8, min_samples_leaf=8, random_state=42, n_jobs=-1
        ),
        "gradient_boosting": GradientBoostingRegressor(
            n_estimators=180, learning_rate=0.05, max_depth=3, min_samples_leaf=10, random_state=42
        ),
        "hist_gradient_boosting": HistGradientBoostingRegressor(
            max_iter=180, learning_rate=0.05, max_depth=4, min_samples_leaf=15, random_state=42
        ),
    }

    val_selection_results: dict[str, Any] = {}
    best_name = ""
    best_model = None
    best_score_key = (-1.0, -999.0)

    for model_name, estimator in candidates_models.items():
        estimator.fit(X_train, y_train)
        val_preds = np.clip(estimator.predict(X_val), 0.0, 100.0)
        r_val = _pearson_r(y_val, val_preds)
        mae_val = _mae(y_val, val_preds)
        rank_val = _ranking_metrics_grouped(val_df, val_preds)
        val_selection_results[model_name] = {
            "pearson_r": r_val,
            "mae": mae_val,
            **rank_val,
        }
        # Select by (NDCG@5, Pearson r - MAE/100)
        sel_key = (rank_val["ndcg_at_5"], r_val - mae_val / 100.0)
        if sel_key > best_score_key:
            best_score_key = sel_key
            best_name = model_name
            best_model = estimator

    assert best_model is not None

    # Also test TF-IDF-only vs TF-IDF + SentenceTransformer ablation for the winning architecture
    ablation_tfidf_only: dict[str, Any] | None = None
    if st_active:
        st_idx = PAIR_FEATURE_NAMES.index("dense_semantic_similarity")
        X_train_tf = X_train.copy()
        X_val_tf = X_val.copy()
        tf_idx = PAIR_FEATURE_NAMES.index("tfidf_similarity")
        X_train_tf[:, st_idx] = X_train_tf[:, tf_idx]
        X_val_tf[:, st_idx] = X_val_tf[:, tf_idx]
        from sklearn.base import clone

        tf_model = clone(candidates_models[best_name])
        tf_model.fit(X_train_tf, y_train)
        tf_val_preds = np.clip(tf_model.predict(X_val_tf), 0.0, 100.0)
        ablation_tfidf_only = {
            "pearson_r": _pearson_r(y_val, tf_val_preds),
            "mae": _mae(y_val, tf_val_preds),
            **_ranking_metrics_grouped(val_df, tf_val_preds),
        }

    metadata = {
        "winning_model_name": best_name,
        "training_pairs": int(len(train_df)),
        "validation_pairs": int(len(val_df)),
        "test_pairs": int(len(test_df)),
        "gold_eval_pairs": int(len(gold_df)),
        "label_provenance": "Role Radar pairs_train/val/test use gemini-2.5-flash-lite+static (LLM+static); gold_eval_isolated is human-reviewed benchmark.",
        "semantic_model": SEMANTIC_MODEL_CARD if st_active else {"backend": "tfidf"},
        "feature_names": list(PAIR_FEATURE_NAMES),
    }

    ml_ranker = MLJobRanker(
        model=best_model,
        feature_names=PAIR_FEATURE_NAMES,
        metadata=metadata,
        use_sentence_transformer=st_active,
        min_score_threshold=45.0,
        fairness_blend_alpha=0.70,
    )
    saved_path = ml_ranker.save(get_default_ranker_path())
    model_size_kb = round(saved_path.stat().st_size / 1024.0, 2)

    # Reload via joblib to confirm round-trip persistence & measure inference latency
    loaded_ranker = MLJobRanker.load(saved_path, use_sentence_transformer=st_active)
    t_inf = time.perf_counter()
    test_ml_preds = loaded_ranker.predict_feature_matrix(X_test)
    inf_ms_test = round((time.perf_counter() - t_inf) * 1000.0, 3)

    gold_ml_preds = loaded_ranker.predict_feature_matrix(X_gold)
    val_ml_preds = loaded_ranker.predict_feature_matrix(X_val)

    # Baseline & Phase 3 Hybrid predictions on Val, Test, and Gold
    val_base, val_hyb = _score_baseline_and_hybrid_on_pairs(val_pairs, dense_encoder)
    test_base, test_hyb = _score_baseline_and_hybrid_on_pairs(test_pairs, dense_encoder)
    gold_base, gold_hyb = _score_baseline_and_hybrid_on_pairs(gold_pairs, dense_encoder)

    def _pack_metrics(df_split: pd.DataFrame, y_true: np.ndarray, preds: np.ndarray) -> dict[str, Any]:
        return {
            "pearson_r": _pearson_r(y_true, preds),
            "mae": _mae(y_true, preds),
            **_ranking_metrics_grouped(df_split, preds),
        }

    # Category-wise performance on test split
    test_df_cat = test_df.copy()
    test_df_cat["category"] = [job_map[str(jid)].category for jid in test_df_cat["job_id"]]
    test_df_cat["ml_pred"] = test_ml_preds
    test_df_cat["hyb_pred"] = test_hyb
    test_df_cat["base_pred"] = test_base
    category_metrics: dict[str, Any] = {}
    for cat, grp in test_df_cat.groupby("category"):
        y_c = grp["composite"].to_numpy(dtype=np.float64)
        category_metrics[str(cat)] = {
            "pairs": int(len(grp)),
            "baseline_mae": _mae(y_c, grp["base_pred"].to_numpy()),
            "hybrid_mae": _mae(y_c, grp["hyb_pred"].to_numpy()),
            "ml_mae": _mae(y_c, grp["ml_pred"].to_numpy()),
            "ml_pearson_r": _pearson_r(y_c, grp["ml_pred"].to_numpy()),
        }

    # End-to-end single-candidate inference latency (12 vacancies)
    synth_dir = root / "data" / "synthetic"
    synth_cands = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    synth_jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]
    t_e2e = time.perf_counter()
    _ = loaded_ranker.recommend_jobs_for_candidate(synth_cands[0], synth_jobs, top_k=5, reference_date=date(2026, 12, 25))
    e2e_ms = round((time.perf_counter() - t_e2e) * 1000.0, 2)

    synthetic_comparison = _evaluate_synthetic_subgroups(
        root,
        [
            ("baseline_keyword", SimpleKeywordBaselineMatcher()),
            ("hybrid_phase3", HybridJobMatcher(min_score_threshold=45.0)),
            ("ml_ranker_phase4", loaded_ranker),
        ],
    )

    report = {
        "dataset_provenance": {
            "train_pairs": int(len(train_df)),
            "val_pairs": int(len(val_df)),
            "test_pairs": int(len(test_df)),
            "gold_eval_isolated_pairs": int(len(gold_df)),
            "train_val_test_label_source": "gemini-2.5-flash-lite+static (LLM + deterministic rules)",
            "gold_label_source": "Role Radar gold_labels.json (documented human-reviewed evaluation set; zero profile/pair overlap with train/val/test)",
            "synthetic_data_separation": "Kept strictly separate in data/synthetic/; never mixed into training or real-world metrics.",
        },
        "semantic_encoder": {
            "requested_sentence_transformer": use_sentence_transformer,
            "active_backend": loaded_ranker.active_semantic_backend,
            "model_card": SEMANTIC_MODEL_CARD,
            "ablation_val_tfidf_only": ablation_tfidf_only,
            "ablation_val_with_sentence_transformer": val_selection_results[best_name] if st_active else None,
        },
        "validation_model_selection": val_selection_results,
        "winning_model": {
            "name": best_name,
            "artifact_path": str(saved_path),
            "joblib_size_kb": model_size_kb,
            "feature_extraction_time_s": feature_time_s,
            "batch_predict_ms_test_535": inf_ms_test,
            "e2e_candidate_12_jobs_ms": e2e_ms,
        },
        "split_comparisons": {
            "validation_llm_labels": {
                "baseline_keyword": _pack_metrics(val_df, y_val, val_base),
                "hybrid_phase3": _pack_metrics(val_df, y_val, val_hyb),
                "ml_ranker_phase4": _pack_metrics(val_df, y_val, val_ml_preds),
            },
            "test_llm_labels": {
                "baseline_keyword": _pack_metrics(test_df, y_test, test_base),
                "hybrid_phase3": _pack_metrics(test_df, y_test, test_hyb),
                "ml_ranker_phase4": _pack_metrics(test_df, y_test, test_ml_preds),
            },
            "gold_eval_human_reviewed": {
                "baseline_keyword": _pack_metrics(gold_df, y_gold, gold_base),
                "hybrid_phase3": _pack_metrics(gold_df, y_gold, gold_hyb),
                "ml_ranker_phase4": _pack_metrics(gold_df, y_gold, gold_ml_preds),
            },
        },
        "test_category_wise_performance": category_metrics,
        "synthetic_fairness_and_multilingual_eval": synthetic_comparison,
    }

    report_path = root / "data" / "processed" / "phase4_evaluation_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = run_phase4_training(use_sentence_transformer=True)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
