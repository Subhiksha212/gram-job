"""Phase 5: Independent model evaluation, leakage/parity audit, error analysis, and latency benchmarks."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd

from src.evaluation.ranking_metrics import ndcg_at_k, precision_at_k, recall_at_k
from src.evaluation.rural_stress_eval import evaluate_stress_suite
from src.matching.baseline import SimpleKeywordBaselineMatcher
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import SemanticSimilarityEncoder
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.training.features import (
    PAIR_FEATURE_NAMES,
    build_feature_matrix_for_pairs,
    role_radar_dicts_to_schemas,
)
from src.training.train_ranker import _load_pair_objects, _mae, _pearson_r, _score_baseline_and_hybrid_on_pairs


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _grouped_p1_p3_p5_r5_ndcg5(df: pd.DataFrame, scores: np.ndarray, pos_threshold: float = 75.0) -> dict[str, float]:
    work = df.copy()
    work["pred_score"] = scores
    p1s, p3s, p5s, r5s, ndcg5s = [], [], [], [], []

    for _, grp in work.groupby("profile_id"):
        if "pair_type" in grp.columns:
            rel_all = (grp["pair_type"] == "positive").astype(float).tolist()
        else:
            rel_all = (grp["composite"] >= pos_threshold).astype(float).tolist()

        total_rel = int(sum(rel_all))
        if total_rel == 0:
            continue

        ranked = grp.sort_values("pred_score", ascending=False)
        if "pair_type" in ranked.columns:
            ranked_rel = (ranked["pair_type"] == "positive").astype(float).tolist()
        else:
            ranked_rel = (ranked["composite"] >= pos_threshold).astype(float).tolist()

        p1s.append(precision_at_k(ranked_rel, k=1))
        p3s.append(precision_at_k(ranked_rel, k=3))
        p5s.append(precision_at_k(ranked_rel, k=5))
        r5s.append(recall_at_k(ranked_rel, total_rel, k=5))
        ndcg5s.append(ndcg_at_k(ranked_rel, k=5))

    return {
        "num_eval_groups": len(p5s),
        "precision_at_1": round(float(np.mean(p1s)) if p1s else 0.0, 4),
        "precision_at_3": round(float(np.mean(p3s)) if p3s else 0.0, 4),
        "precision_at_5": round(float(np.mean(p5s)) if p5s else 0.0, 4),
        "recall_at_5": round(float(np.mean(r5s)) if r5s else 0.0, 4),
        "ndcg_at_5": round(float(np.mean(ndcg5s)) if ndcg5s else 0.0, 4),
    }


def run_leakage_and_parity_audit(
    ranker: MLJobRanker,
    test_pairs: list[tuple[CandidateProfile, JobVacancy]],
    X_test: np.ndarray,
    rr_dir: Path,
) -> dict[str, Any]:
    """Verify split isolation, absence of target/protected leakage, reproducibility, and train/inference parity."""
    train_df = pd.read_csv(rr_dir / "pairs_train.csv")
    val_df = pd.read_csv(rr_dir / "pairs_val.csv")
    test_df = pd.read_csv(rr_dir / "pairs_test.csv")
    gold_df = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))
    gold_pids = {str(pid).split("_", 1)[0] for pid in gold_df["pair_id"]}

    tr_p = set(train_df["profile_id"].astype(str))
    va_p = set(val_df["profile_id"].astype(str))
    te_p = set(test_df["profile_id"].astype(str))

    forbidden_targets = {"composite", "skills", "seniority", "domain", "location", "overqualified", "pair_type"}
    forbidden_protected = {"gender", "caste", "religion", "age", "age_group"}
    feature_set = set(ranker.feature_names)

    # Reproducibility check
    p1 = ranker.predict_feature_matrix(X_test)
    reloaded = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=False)
    p2 = reloaded.predict_feature_matrix(X_test)
    max_repro_diff = float(np.max(np.abs(p1 - p2)))

    # Inference vs training feature parity on 10 sample pairs
    sample_pairs = test_pairs[:10]
    tf_enc = SemanticSimilarityEncoder(backend="tfidf")
    X_batch = build_feature_matrix_for_pairs(sample_pairs, tf_enc, None)
    max_parity_diff = 0.0
    for idx, (cand, job) in enumerate(sample_pairs):
        from src.matching.hybrid_matcher import _candidate_semantic_document, _job_semantic_document
        from src.skills.normalizer import normalize_skills_list
        from src.training.features import extract_pair_features

        # Note: TF-IDF IDF depends on corpus; pass same precomputed tfidf_sim to check deterministic feature parity
        tf_idx = PAIR_FEATURE_NAMES.index("tfidf_similarity")
        feats, _, _, _, _ = extract_pair_features(cand, job, float(X_batch[idx, tf_idx]), None, helper_matcher=ranker.helper_matcher)
        vec = np.asarray([feats[name] for name in PAIR_FEATURE_NAMES], dtype=np.float32)
        max_parity_diff = max(max_parity_diff, float(np.max(np.abs(vec - X_batch[idx]))))

    importances = {}
    if hasattr(ranker.model, "feature_importances_"):
        importances = {
            name: round(float(imp), 4)
            for name, imp in sorted(
                zip(ranker.feature_names, ranker.model.feature_importances_),
                key=lambda pair: pair[1],
                reverse=True,
            )
        }

    return {
        "zero_train_val_profile_overlap": tr_p.isdisjoint(va_p),
        "zero_train_test_profile_overlap": tr_p.isdisjoint(te_p),
        "zero_val_test_profile_overlap": va_p.isdisjoint(te_p),
        "zero_gold_profile_overlap_with_splits": tr_p.isdisjoint(gold_pids) and va_p.isdisjoint(gold_pids) and te_p.isdisjoint(gold_pids),
        "zero_target_leakage_in_features": feature_set.isdisjoint(forbidden_targets),
        "zero_protected_attributes_in_features": feature_set.isdisjoint(forbidden_protected),
        "reproducibility_max_abs_diff": max_repro_diff,
        "train_inference_feature_parity_max_diff": round(max_parity_diff, 8),
        "feature_importances": importances,
    }


def extract_error_examples(
    df: pd.DataFrame,
    pairs: list[tuple[CandidateProfile, JobVacancy]],
    ml_preds: np.ndarray,
    hyb_preds: np.ndarray,
    top_n: int = 5,
) -> list[dict[str, Any]]:
    """Return worst absolute prediction errors with candidate/job context for diagnostic analysis."""
    errors = np.abs(df["composite"].to_numpy(dtype=float) - ml_preds)
    worst_idx = np.argsort(errors)[::-1][:top_n]
    examples: list[dict[str, Any]] = []
    for idx in worst_idx:
        row = df.iloc[int(idx)]
        cand, job = pairs[int(idx)]
        examples.append({
            "pair_id": str(row["pair_id"]),
            "category": job.category,
            "actual_composite": float(row["composite"]),
            "ml_pred": round(float(ml_preds[int(idx)]), 2),
            "hybrid_pred": round(float(hyb_preds[int(idx)]), 2),
            "abs_error_ml": round(float(errors[int(idx)]), 2),
            "cand_skills": [*cand.professional_skills[:3], *cand.practical_skills[:2]],
            "job_title": job.title,
            "cand_city": cand.village,
            "job_city": job.village_or_city,
        })
    return examples


def run_latency_and_scale_benchmarks(
    ranker: MLJobRanker,
    india_jobs: list[JobVacancy],
    sample_candidates: list[CandidateProfile],
) -> dict[str, Any]:
    """Measure single-candidate latency across 12/100/1000/2233 jobs and batch throughput."""
    # Ensure benchmark jobs have valid deadline & verified flag for pure latency measurement
    bench_jobs = [
        j.model_copy(update={"employer_verified": True, "application_deadline": "2027-12-31"})
        for j in india_jobs
    ]
    cand = sample_candidates[0]

    single_latencies_ms: dict[str, float] = {}
    for size in (12, 100, 1000, len(bench_jobs)):
        subset = bench_jobs[:size]
        t0 = time.perf_counter()
        _ = ranker.recommend_jobs_for_candidate(cand, subset, top_k=5, reference_date=date(2026, 12, 25))
        single_latencies_ms[f"jobs_{size}"] = round((time.perf_counter() - t0) * 1000.0, 2)

    # Batch benchmark: 50 candidates across 500 vacancies
    batch_cands = [sample_candidates[i % len(sample_candidates)] for i in range(50)]
    batch_jobs = bench_jobs[:500]
    t_b0 = time.perf_counter()
    for c in batch_cands:
        _ = ranker.recommend_jobs_for_candidate(c, batch_jobs, top_k=5, reference_date=date(2026, 12, 25))
    batch_total_s = round(time.perf_counter() - t_b0, 3)

    return {
        "single_candidate_latency_ms": single_latencies_ms,
        "batch_50_cands_x_500_jobs_seconds": batch_total_s,
        "avg_ms_per_candidate_in_500_job_batch": round(batch_total_s * 1000.0 / 50.0, 2),
        "scaling_estimate_note": (
            "Measured locally on CPU only. Scaling to 100,000 registered users requires "
            "district/category pre-filtering in SQL/Oracle before scoring, cached canonical skill indexes, "
            "and async job-alert queues so each vacancy only scores nearby/matching-category candidates."
        ),
    }


def run_phase5_audit() -> dict[str, Any]:
    root = get_project_root()
    rr_dir = root / "data" / "processed" / "role_radar"
    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    job_map, prof_map = role_radar_dicts_to_schemas(jobs_raw, profiles_raw)

    test_df, test_pairs = _load_pair_objects(pd.read_csv(rr_dir / "pairs_test.csv"), prof_map, job_map)
    gold_raw = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))
    gold_raw["profile_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[0])
    gold_raw["job_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[1])
    gold_df, gold_pairs = _load_pair_objects(gold_raw, prof_map, job_map)

    ranker = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=False)
    tf_enc = SemanticSimilarityEncoder(backend="tfidf")
    X_test = build_feature_matrix_for_pairs(test_pairs, tf_enc, None)
    X_gold = build_feature_matrix_for_pairs(gold_pairs, tf_enc, None)

    ml_test = ranker.predict_feature_matrix(X_test)
    ml_gold = ranker.predict_feature_matrix(X_gold)
    base_test, hyb_test = _score_baseline_and_hybrid_on_pairs(test_pairs, None)
    base_gold, hyb_gold = _score_baseline_and_hybrid_on_pairs(gold_pairs, None)

    y_test = test_df["composite"].to_numpy(dtype=np.float64)
    y_gold = gold_df["composite"].to_numpy(dtype=np.float64)

    audit_checks = run_leakage_and_parity_audit(ranker, test_pairs, X_test, rr_dir)

    test_summary = {
        "baseline_keyword": {"pearson_r": _pearson_r(y_test, base_test), "mae": _mae(y_test, base_test), **_grouped_p1_p3_p5_r5_ndcg5(test_df, base_test)},
        "hybrid_phase3": {"pearson_r": _pearson_r(y_test, hyb_test), "mae": _mae(y_test, hyb_test), **_grouped_p1_p3_p5_r5_ndcg5(test_df, hyb_test)},
        "ml_ranker_phase4": {"pearson_r": _pearson_r(y_test, ml_test), "mae": _mae(y_test, ml_test), **_grouped_p1_p3_p5_r5_ndcg5(test_df, ml_test)},
    }
    gold_summary = {
        "baseline_keyword": {"pearson_r": _pearson_r(y_gold, base_gold), "mae": _mae(y_gold, base_gold), **_grouped_p1_p3_p5_r5_ndcg5(gold_df, base_gold)},
        "hybrid_phase3": {"pearson_r": _pearson_r(y_gold, hyb_gold), "mae": _mae(y_gold, hyb_gold), **_grouped_p1_p3_p5_r5_ndcg5(gold_df, hyb_gold)},
        "ml_ranker_phase4": {"pearson_r": _pearson_r(y_gold, ml_gold), "mae": _mae(y_gold, ml_gold), **_grouped_p1_p3_p5_r5_ndcg5(gold_df, ml_gold)},
    }

    synthetic_stress = evaluate_stress_suite([
        ("baseline_keyword", SimpleKeywordBaselineMatcher()),
        ("hybrid_phase3", HybridJobMatcher(min_score_threshold=45.0)),
        ("ml_ranker_phase4", ranker),
    ])

    error_analysis = {
        "worst_test_errors": extract_error_examples(test_df, test_pairs, ml_test, hyb_test, top_n=5),
        "worst_gold_errors": extract_error_examples(gold_df, gold_pairs, ml_gold, hyb_gold, top_n=5),
    }

    synth_cands = [CandidateProfile(**c) for c in json.loads((root / "data" / "synthetic" / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    benchmarks = run_latency_and_scale_benchmarks(ranker, list(job_map.values()), synth_cands)

    report = {
        "leakage_and_parity_audit": audit_checks,
        "role_radar_test_llm_labels": test_summary,
        "role_radar_gold_human_reviewed": gold_summary,
        "synthetic_rural_stress_eval": synthetic_stress,
        "error_analysis": error_analysis,
        "performance_and_scaling": benchmarks,
    }
    out_path = root / "data" / "processed" / "phase5_evaluation_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    summary = run_phase5_audit()
    print(json.dumps(summary, indent=2, ensure_ascii=False))
