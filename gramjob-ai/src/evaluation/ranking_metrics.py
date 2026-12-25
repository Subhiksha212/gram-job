"""Phase 3: Ranking evaluation metrics and baseline comparison utilities.

Computes Precision@K, Recall@K, and NDCG@K on:
1. Clearly labelled synthetic multi-sector scenario benchmark (`synthetic_eval_scenarios.json`)
2. Role Radar human-reviewed `gold_eval_isolated.json` (urban English benchmark, evaluated
   transparently with historical `require_verified=False` because scraped LinkedIn jobs
   lack employer-verification fields).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.matching.baseline import SimpleKeywordBaselineMatcher
from src.matching.hybrid_matcher import HybridJobMatcher
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def precision_at_k(relevances: list[float], k: int = 5) -> float:
    top = relevances[:k]
    if not top:
        return 0.0
    binary = [1.0 if r > 0 else 0.0 for r in top]
    return float(sum(binary) / len(top))


def recall_at_k(relevances: list[float], total_relevant: int, k: int = 5) -> float:
    if total_relevant <= 0:
        return 0.0
    hits = sum(1 for r in relevances[:k] if r > 0)
    return float(hits / total_relevant)


def ndcg_at_k(relevances: list[float], k: int = 5) -> float:
    top = relevances[:k]
    if not top:
        return 0.0
    dcg = sum((2.0**rel - 1.0) / math.log2(idx + 2) for idx, rel in enumerate(top))
    ideal = sorted(relevances, reverse=True)[:k]
    idcg = sum((2.0**rel - 1.0) / math.log2(idx + 2) for idx, rel in enumerate(ideal))
    if idcg == 0.0:
        return 0.0
    return float(dcg / idcg)


def evaluate_on_synthetic_scenarios(root: Path) -> dict[str, Any]:
    """Compare HybridJobMatcher vs SimpleKeywordBaselineMatcher across synthetic rural/urban scenarios."""
    synth_dir = root / "data" / "synthetic"
    candidates = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]
    scenarios = json.loads((synth_dir / "synthetic_eval_scenarios.json").read_text(encoding="utf-8"))

    cand_map = {c.candidate_id: c for c in candidates}
    relevant_by_cand: dict[str, set[str]] = {}
    for row in scenarios:
        if row["expected_relevant"] == 1:
            relevant_by_cand.setdefault(row["candidate_id"], set()).add(row["job_id"])

    baseline = SimpleKeywordBaselineMatcher()
    hybrid = HybridJobMatcher()

    results: dict[str, Any] = {}
    for name, matcher in [("baseline_keyword", baseline), ("hybrid_phase3", hybrid)]:
        p5_list, r5_list, ndcg5_list = [], [], []
        top1_hits = 0
        for cid, rel_job_ids in relevant_by_cand.items():
            recs = matcher.recommend_jobs_for_candidate(cand_map[cid], jobs, top_k=5)
            rels = [1.0 if r.job_id in rel_job_ids else 0.0 for r in recs]
            # Pad with non-relevant 0s up to all jobs if needed for ideal DCG
            full_rels = rels + [0.0] * max(0, len(rel_job_ids) - sum(int(x) for x in rels))
            p5_list.append(precision_at_k(rels, k=5))
            r5_list.append(recall_at_k(rels, len(rel_job_ids), k=5))
            ndcg5_list.append(ndcg_at_k(full_rels, k=5))
            if rels and rels[0] == 1.0:
                top1_hits += 1

        results[name] = {
            "num_candidates": len(relevant_by_cand),
            "precision_at_5": round(float(np.mean(p5_list)), 4),
            "recall_at_5": round(float(np.mean(r5_list)), 4),
            "ndcg_at_5": round(float(np.mean(ndcg5_list)), 4),
            "top1_hit_rate": round(top1_hits / len(relevant_by_cand), 4),
        }

    return results


def evaluate_on_role_radar_gold(root: Path) -> dict[str, Any]:
    """Benchmark correlation & ranking quality on Role Radar's 108 human-reviewed pairs."""
    rr_dir = root / "data" / "processed" / "role_radar"
    jobs_raw = json.loads((rr_dir / "jobs_cleaned.json").read_text(encoding="utf-8"))
    profiles_raw = json.loads((rr_dir / "profiles_cleaned.json").read_text(encoding="utf-8"))
    gold_raw = json.loads((rr_dir / "gold_eval_isolated.json").read_text(encoding="utf-8"))

    # Adapt cleaned Role Radar dicts into schemas (mark historical scraped postings verified for offline benchmark only)
    job_map: dict[str, JobVacancy] = {}
    for j in jobs_raw:
        job_map[str(j["job_id"])] = JobVacancy(
            job_id=str(j["job_id"]),
            title=j["title"],
            description=j.get("description") or "",
            category=j.get("category") or "IT and software",
            required_skills=[],
            canonical_required_skills=j.get("canonical_required_skills") or [],
            minimum_education=j.get("minimum_education") or "graduate",
            requires_formal_education=bool(j.get("requires_formal_education", True)),
            employer_name=j.get("employer_name") or "Employer",
            employer_verified=True,
            village_or_city=j.get("village_or_city"),
            state=j.get("state"),
            remote_allowed=bool(j.get("remote_allowed", False)),
            employment_type=j.get("employment_type") or "full_time",
            data_origin=j.get("data_origin") or "role_radar_scraped_real",
            is_synthetic=False,
        )

    prof_map: dict[str, CandidateProfile] = {}
    for p in profiles_raw:
        prof_map[str(p["candidate_id"])] = CandidateProfile(
            candidate_id=str(p["candidate_id"]),
            education_level="graduate",
            practical_skills=p.get("practical_skills") or [],
            professional_skills=p.get("professional_skills") or [],
            canonical_skills=p.get("canonical_skills") or [],
            experience_years=float(p.get("experience_years") or 0.0),
            previous_occupation=(p.get("roles") or [None])[0],
            preferred_job_categories=p.get("preferred_job_categories") or [],
            village=p.get("village_or_city"),
            willing_to_relocate=bool(p.get("willing_to_relocate", False)),
            data_origin=p.get("data_origin") or "role_radar",
            is_synthetic=bool(p.get("is_synthetic", True)),
        )

    baseline = SimpleKeywordBaselineMatcher()
    hybrid = HybridJobMatcher()

    eval_rows = []
    for g in gold_raw:
        pid, jid = str(g["pair_id"]).split("_", 1)
        if pid in prof_map and jid in job_map:
            eval_rows.append((prof_map[pid], job_map[jid], float(g["composite"])))

    base_preds, hyb_preds, gold_scores = [], [], []
    # Fit TF-IDF once across all unique gold jobs + candidates instead of refitting 89x89 times
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from src.matching.hybrid_matcher import _candidate_semantic_document, _job_semantic_document

    unique_jobs = {job.job_id: job for _, job, _ in eval_rows}
    unique_cands = {cand.candidate_id: cand for cand, _, _ in eval_rows}
    job_docs_map = {
        jid: _job_semantic_document(j, j.canonical_required_skills)
        for jid, j in unique_jobs.items()
    }
    cand_docs_map = {
        cid: _candidate_semantic_document(c, c.canonical_skills)
        for cid, c in unique_cands.items()
    }

    vectorizer = TfidfVectorizer(lowercase=True, ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w+\b")
    all_docs = [*job_docs_map.values(), *cand_docs_map.values()]
    matrix = vectorizer.fit_transform(all_docs)
    job_idx_map = {jid: i for i, jid in enumerate(job_docs_map.keys())}
    offset = len(job_docs_map)
    cand_idx_map = {cid: offset + i for i, cid in enumerate(cand_docs_map.keys())}

    for cand, job, gold_score in eval_rows:
        base_preds.append(baseline.score_pair(cand, job).matching_score)
        c_vec = matrix[cand_idx_map[cand.candidate_id]]
        j_vec = matrix[job_idx_map[job.job_id]]
        sem = float(max(0.0, min(1.0, cosine_similarity(c_vec, j_vec)[0, 0])))
        hyb_rec, _ = hybrid.score_pair_with_semantic(cand, job, sem)
        hyb_preds.append(hyb_rec.matching_score)
        gold_scores.append(gold_score)

    def _pearson(x: list[float], y: list[float]) -> float:
        if len(x) < 2 or np.std(x) == 0 or np.std(y) == 0:
            return 0.0
        return round(float(np.corrcoef(x, y)[0, 1]), 4)

    def _mae(x: list[float], y: list[float]) -> float:
        return round(float(np.mean(np.abs(np.array(x) - np.array(y)))), 2)

    return {
        "evaluated_gold_pairs": len(eval_rows),
        "baseline_keyword": {
            "pearson_r_vs_gold": _pearson(base_preds, gold_scores),
            "mae_vs_gold": _mae(base_preds, gold_scores),
        },
        "hybrid_phase3": {
            "pearson_r_vs_gold": _pearson(hyb_preds, gold_scores),
            "mae_vs_gold": _mae(hyb_preds, gold_scores),
        },
        "note": "Role Radar gold_eval covers urban white-collar/tech English pairs only; not representative of rural non-IT sectors.",
    }
