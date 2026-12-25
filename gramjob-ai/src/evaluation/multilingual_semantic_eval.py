"""Multilingual semantic matching evaluation: TF-IDF vs `paraphrase-multilingual-MiniLM-L12-v2`.

Measures:
1. Model disk footprint, license verification, CPU load time, and process RAM delta.
2. Raw cross-lingual semantic matching across 9 languages (Tamil, Hindi, Telugu, Kannada,
   Malayalam, Bengali, Marathi, Gujarati, English) WITHOUT canonical alias expansion.
3. End-to-end comparison on:
   - Synthetic Rural Stress Suite (14 profiles, 8 regional languages, clearly labelled `is_synthetic=True`)
   - Role Radar Gold Eval (89 India human-reviewed English pairs)
4. Inference latency comparison (`tfidf` vs `sentence_transformer`).
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import time
from typing import Any

import numpy as np
import pandas as pd

from src.evaluation.phase5_audit import _grouped_p1_p3_p5_r5_ndcg5
from src.evaluation.rural_stress_eval import evaluate_stress_suite
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker, get_default_ranker_path
from src.matching.semantic_encoder import (
    SEMANTIC_MODEL_CARD,
    SemanticSimilarityEncoder,
    get_default_local_model_dir,
)
from src.training.features import (
    build_feature_matrix_for_pairs,
    role_radar_dicts_to_schemas,
)
from src.training.train_ranker import _load_pair_objects, _mae, _pearson_r

RAW_CROSS_LINGUAL_BENCHMARK: list[dict[str, str]] = [
    {
        "language": "Tamil",
        "candidate_text": "தையல் மற்றும் துணி தைக்கும் இயந்திர வேலை",
        "positive_job": "Garment tailor and sewing machine operator for cotton clothes",
        "negative_job": "Junior Python FastAPI SQL backend software developer",
    },
    {
        "language": "Hindi",
        "candidate_text": "खाना बनाना और होटल रसोइया काम",
        "positive_job": "Hotel cook and kitchen catering meal preparation",
        "negative_job": "Garment tailor and handloom weaving operator",
    },
    {
        "language": "Telugu",
        "candidate_text": "రోగుల సంరక్షణ మరియు ఆసుపత్రి వార్డు సహాయకుడు",
        "positive_job": "Hospital ward assistant and patient care helper",
        "negative_job": "Seasonal paddy harvesting and tractor operator",
    },
    {
        "language": "Kannada",
        "candidate_text": "ಕಾರ್ಖಾನೆ ಯಂತ್ರ ನಿರ್ವಾಹಕ ಮತ್ತು ವೆಲ್ಡಿಂಗ್ ಕೆಲಸ",
        "positive_job": "Industrial CNC machine operator and workshop welder",
        "negative_job": "Hotel cook and catering kitchen helper",
    },
    {
        "language": "Malayalam",
        "candidate_text": "പാചകവും കാറ്ററിംഗ് സഹായവും",
        "positive_job": "Catering kitchen helper and food server",
        "negative_job": "Python backend software engineer",
    },
    {
        "language": "Bengali",
        "candidate_text": "গার্মেন্টস কারখানায় প্যাকেজিং ও মান যাচাই কাজ",
        "positive_job": "Garment factory packaging and quality check helper",
        "negative_job": "Building mason and brickwork construction helper",
    },
    {
        "language": "Marathi",
        "candidate_text": "घरगुती वीज वायरिंग आणि प्लंबिंग दुरुस्ती काम",
        "positive_job": "Residential electrical wiring and plumbing technician",
        "negative_job": "Handloom weaving and embroidery artisan",
    },
    {
        "language": "Gujarati",
        "candidate_text": "ઘરકામ અને વડીલોની સંભાળ રાખવાનું કામ",
        "positive_job": "Home care and domestic housekeeping assistant",
        "negative_job": "CNC metal cutting machine operator",
    },
    {
        "language": "English",
        "candidate_text": "Paddy harvesting, irrigation, and tractor driving",
        "positive_job": "Seasonal farm harvesting and tractor operator",
        "negative_job": "Backend Python software developer",
    },
]


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _get_process_rss_mb() -> float | None:
    """Measure current process Working Set (RAM) in MB on Windows via K32GetProcessMemoryInfo."""
    try:
        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetCurrentProcess()
        fn = getattr(kernel32, "K32GetProcessMemoryInfo", None) or ctypes.windll.psapi.GetProcessMemoryInfo
        if fn(handle, ctypes.byref(pmc), pmc.cb):
            return round(pmc.WorkingSetSize / (1024 * 1024), 2)
    except Exception:
        return None
    return None


def inspect_downloaded_model_dir(model_dir: Path) -> dict[str, Any]:
    """Verify downloaded model files, total disk size, and README license."""
    if not model_dir.exists():
        return {"exists": False, "path": str(model_dir)}

    files = [p for p in model_dir.rglob("*") if p.is_file() and ".cache" not in p.parts]
    total_bytes = sum(p.stat().st_size for p in files)
    readme_path = model_dir / "README.md"
    license_found = "unknown"
    if readme_path.exists():
        for line in readme_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.strip().lower().startswith("license:"):
                license_found = line.split(":", 1)[1].strip()
                break

    return {
        "exists": True,
        "path": str(model_dir),
        "file_count": len(files),
        "total_size_mb": round(total_bytes / (1024 * 1024), 2),
        "safetensors_present": (model_dir / "model.safetensors").exists(),
        "safetensors_size_mb": round((model_dir / "model.safetensors").stat().st_size / (1024 * 1024), 2)
        if (model_dir / "model.safetensors").exists()
        else 0.0,
        "readme_license": license_found,
    }


def evaluate_raw_cross_lingual_pairs(
    tf_enc: SemanticSimilarityEncoder,
    st_enc: SemanticSimilarityEncoder,
) -> dict[str, Any]:
    """Compare raw TF-IDF vs MiniLM on 9-language skill-to-English job pairs (no taxonomy aliases)."""
    rows: list[dict[str, Any]] = []
    tf_correct = 0
    st_correct = 0

    for item in RAW_CROSS_LINGUAL_BENCHMARK:
        q = item["candidate_text"]
        pos = item["positive_job"]
        neg = item["negative_job"]

        tf_pos, tf_neg = tf_enc.similarity_one_to_many(q, [pos, neg])
        st_pos, st_neg = st_enc.similarity_one_to_many(q, [pos, neg])

        tf_ok = tf_pos > tf_neg
        st_ok = st_pos > st_neg
        tf_correct += int(tf_ok)
        st_correct += int(st_ok)

        rows.append({
            "language": item["language"],
            "tfidf_pos": round(tf_pos, 4),
            "tfidf_neg": round(tf_neg, 4),
            "tfidf_correct": tf_ok,
            "minilm_pos": round(st_pos, 4),
            "minilm_neg": round(st_neg, 4),
            "minilm_margin": round(st_pos - st_neg, 4),
            "minilm_correct": st_ok,
        })

    return {
        "total_languages": len(rows),
        "tfidf_accuracy": round(tf_correct / len(rows), 4),
        "minilm_accuracy": round(st_correct / len(rows), 4),
        "per_language": rows,
    }


def run_multilingual_semantic_evaluation() -> dict[str, Any]:
    root = get_project_root()
    model_dir = get_default_local_model_dir()
    disk_info = inspect_downloaded_model_dir(model_dir)

    tf_enc = SemanticSimilarityEncoder(backend="tfidf")
    rss_before = _get_process_rss_mb()
    t_load = time.perf_counter()
    st_enc = SemanticSimilarityEncoder(
        backend="sentence_transformer",
        model_path_or_name=model_dir,
        allow_fallback_to_tfidf=False,
    )
    load_time_s = round(time.perf_counter() - t_load, 2)
    rss_after = _get_process_rss_mb()
    ram_delta_mb = round(rss_after - rss_before, 2) if (rss_before is not None and rss_after is not None) else None

    # 1. Raw 9-language cross-lingual comparison (no taxonomy aliases)
    raw_cross_lingual = evaluate_raw_cross_lingual_pairs(tf_enc, st_enc)

    # 2. Encoding latency benchmark (single text & batch of 20 job descriptions)
    sample_texts = [item["positive_job"] for item in RAW_CROSS_LINGUAL_BENCHMARK] * 2 + ["Construction mason", "Farm worker"]
    t_tf = time.perf_counter()
    _ = tf_enc.similarity_one_to_many(RAW_CROSS_LINGUAL_BENCHMARK[0]["candidate_text"], sample_texts)
    tf_20_ms = round((time.perf_counter() - t_tf) * 1000.0, 2)

    t_st = time.perf_counter()
    _ = st_enc.similarity_one_to_many(RAW_CROSS_LINGUAL_BENCHMARK[0]["candidate_text"], sample_texts)
    st_20_ms = round((time.perf_counter() - t_st) * 1000.0, 2)

    # 3. Synthetic Rural Stress Suite comparison (Hybrid & ML Ranker: TF-IDF vs MiniLM)
    hyb_tf = HybridJobMatcher(min_score_threshold=45.0, use_sentence_transformer=False)
    hyb_st = HybridJobMatcher(min_score_threshold=45.0, use_sentence_transformer=True)
    ml_tf = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=False)
    ml_st = MLJobRanker.load(get_default_ranker_path(), use_sentence_transformer=True)

    stress_results = evaluate_stress_suite([
        ("hybrid_tfidf", hyb_tf),
        ("hybrid_minilm", hyb_st),
        ("ml_ranker_tfidf", ml_tf),
        ("ml_ranker_minilm", ml_st),
    ])

    # 4. Role Radar Isolated Gold Eval comparison (89 India human-reviewed English pairs)
    rr_dir = root / "data" / "processed" / "role_radar"
    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    job_map, prof_map = role_radar_dicts_to_schemas(jobs_raw, profiles_raw)

    gold_raw = pd.DataFrame(json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8")))
    gold_raw["profile_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[0])
    gold_raw["job_id"] = gold_raw["pair_id"].astype(str).apply(lambda s: s.split("_", 1)[1])
    gold_df, gold_pairs = _load_pair_objects(gold_raw, prof_map, job_map)
    y_gold = gold_df["composite"].to_numpy(dtype=np.float64)

    X_gold_tf = build_feature_matrix_for_pairs(gold_pairs, tf_enc, None)
    X_gold_st = build_feature_matrix_for_pairs(gold_pairs, tf_enc, st_enc)

    # Hybrid scores on gold
    from src.matching.hybrid_matcher import _candidate_semantic_document, _job_semantic_document
    from src.skills.normalizer import normalize_skills_list

    cand_docs = [
        _candidate_semantic_document(c, normalize_skills_list([*c.canonical_skills, *c.practical_skills, *c.professional_skills, c.previous_occupation or ""]))
        for c, _ in gold_pairs
    ]
    job_docs = [
        _job_semantic_document(j, list(dict.fromkeys([*j.canonical_required_skills, *normalize_skills_list([j.title, j.description, *j.required_skills])])))
        for _, j in gold_pairs
    ]
    tf_gold_sims = tf_enc.similarity_pairs_batch(cand_docs, job_docs)
    st_gold_sims = st_enc.similarity_pairs_batch(cand_docs, job_docs)

    hyb_tf_scores = np.array([hyb_tf.score_pair_with_semantic(c, j, s)[0].matching_score for (c, j), s in zip(gold_pairs, tf_gold_sims)])
    hyb_st_scores = np.array([hyb_st.score_pair_with_semantic(c, j, s)[0].matching_score for (c, j), s in zip(gold_pairs, st_gold_sims)])
    ml_tf_scores = ml_tf.predict_feature_matrix(X_gold_tf)
    ml_st_scores = ml_st.predict_feature_matrix(X_gold_st)

    def _pack(preds: np.ndarray) -> dict[str, Any]:
        return {
            "pearson_r": _pearson_r(y_gold, preds),
            "mae": _mae(y_gold, preds),
            **_grouped_p1_p3_p5_r5_ndcg5(gold_df, preds),
        }

    gold_comparison = {
        "evaluated_gold_pairs": len(gold_df),
        "hybrid_tfidf": _pack(hyb_tf_scores),
        "hybrid_minilm": _pack(hyb_st_scores),
        "ml_ranker_tfidf": _pack(ml_tf_scores),
        "ml_ranker_minilm": _pack(ml_st_scores),
    }

    report = {
        "model_verification": {
            "model_card": SEMANTIC_MODEL_CARD,
            "disk_info": disk_info,
            "cpu_load_time_seconds": load_time_s,
            "process_rss_before_mb": rss_before,
            "process_rss_after_mb": rss_after,
            "estimated_model_ram_delta_mb": ram_delta_mb,
        },
        "latency_1_query_vs_20_jobs_ms": {
            "tfidf_ms": tf_20_ms,
            "minilm_cpu_ms": st_20_ms,
        },
        "raw_cross_lingual_9_languages": raw_cross_lingual,
        "synthetic_rural_stress_tfidf_vs_minilm": stress_results,
        "role_radar_gold_tfidf_vs_minilm": gold_comparison,
    }

    out_path = root / "data" / "processed" / "multilingual_semantic_eval_report.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    res = run_multilingual_semantic_evaluation()
    print(json.dumps(res, indent=2, ensure_ascii=False))
