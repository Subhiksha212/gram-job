"""Phase 3 demo and evaluation runner: baseline comparison + 6 sample candidate recommendations."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

from src.evaluation.ranking_metrics import (
    evaluate_on_role_radar_gold,
    evaluate_on_synthetic_scenarios,
)
from src.matching.hybrid_matcher import HybridJobMatcher
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def run_phase3_demo() -> dict:
    root = get_project_root()
    synth_dir = root / "data" / "synthetic"
    candidates = [CandidateProfile(**c) for c in json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))]
    jobs = [JobVacancy(**j) for j in json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))]

    matcher = HybridJobMatcher()
    # Select 6 diverse profiles: no-edu mason, Tamil farmer, Hindi/Tamil cook, IT graduate, Tamil tailor, missing-info worker
    sample_ids = ["SYN_CAND_001", "SYN_CAND_002", "SYN_CAND_003", "SYN_CAND_005", "SYN_CAND_009", "SYN_CAND_010"]
    cand_map = {c.candidate_id: c for c in candidates}

    sample_outputs = []
    for cid in sample_ids:
        cand = cand_map[cid]
        resp = matcher.recommend_with_status(
            cand,
            jobs,
            top_k=5,
            reference_date=date(2026, 12, 25),
        )
        sample_outputs.append(
            {
                "candidate_id": cid,
                "education_level": cand.education_level,
                "skills": cand.practical_skills + cand.professional_skills,
                "languages": cand.preferred_languages,
                "location": f"{cand.village}, {cand.state}",
                "status": resp.status,
                "message": resp.message,
                "filtered_below_threshold": resp.filtered_below_threshold,
                "top_5_recommendations": [r.model_dump() for r in resp.recommendations],
            }
        )

    # Also test explicit "No suitable jobs found" behavior when no matching vacancies exist
    no_match_cand = CandidateProfile(
        candidate_id="DEMO_NO_MATCH",
        education_level="none",
        practical_skills=["pottery", "bamboo basket weaving"],
        preferred_job_categories=["Tailoring and handicrafts"],
        village="Gingee",
        state="Tamil Nadu",
    )
    it_only_jobs = [j for j in jobs if j.category == "IT and software"]
    no_match_resp = matcher.recommend_with_status(
        no_match_cand,
        it_only_jobs,
        top_k=5,
        reference_date=date(2026, 12, 25),
    )

    synth_eval = evaluate_on_synthetic_scenarios(root)
    gold_eval = evaluate_on_role_radar_gold(root)

    return {
        "synthetic_scenario_comparison": synth_eval,
        "role_radar_gold_comparison": gold_eval,
        "sample_recommendations": sample_outputs,
        "no_match_example": no_match_resp.model_dump(),
    }


if __name__ == "__main__":
    output = run_phase3_demo()
    print("=== Baseline vs Hybrid (Synthetic Multi-Sector Scenarios, Labelled) ===")
    print(json.dumps(output["synthetic_scenario_comparison"], indent=2))
    print("\n=== Baseline vs Hybrid (Role Radar Gold Eval, Urban English) ===")
    print(json.dumps(output["role_radar_gold_comparison"], indent=2))
    print("\n=== Sample Recommendations (With Relevance Threshold = 45.0) ===")
    for entry in output["sample_recommendations"]:
        print(f"\nCandidate {entry['candidate_id']} | Edu: {entry['education_level']} | Skills: {entry['skills']} | Lang: {entry['languages']} | Loc: {entry['location']}")
        print(f"  Status: {entry['status']} | {entry['message']} (Filtered out: {entry['filtered_below_threshold']})")
        for idx, rec in enumerate(entry["top_5_recommendations"], start=1):
            print(f"  #{idx} {rec['job_id']} | Score: {rec['matching_score']} | Matched: {rec['matching_skills']} | Missing: {rec['missing_required_skills']}")
            print(f"      Why: {rec['explanation']}")
    nm = output["no_match_example"]
    print(f"\n=== No-Match Example (DEMO_NO_MATCH vs IT-only jobs) ===\n  Status: {nm['status']} | Message: {nm['message']} | Count: {len(nm['recommendations'])}")
