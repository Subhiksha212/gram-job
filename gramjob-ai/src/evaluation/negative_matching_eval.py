"""Controlled negative matching & no-match detection evaluation suite.

Explicitly labelled as synthetic (`is_synthetic=True`, `data_origin="synthetic_gramjob_negatives_v1"`).
Never mixed into real/public Role Radar metrics.

Tests four controlled false-positive risk categories + explicit no-match detection:
1. Same location, unrelated skills
2. Same employment type, unrelated skills
3. Same broad category, unrelated practical skills
4. Similar surface wording, different job responsibilities
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Any

from src.preprocessing.generate_synthetic_rural import _make_candidate, _make_job
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_controlled_negative_suite() -> dict[str, Any]:
    """Construct controlled negative candidate-job pairs and no-match test cases."""
    cases = [
        # 1. Same location, unrelated skills
        {
            "case_id": "NEG_LOC_01",
            "negative_type": "same_location_unrelated_skills",
            "candidate": _make_candidate("NC_LOC_1", "none", ["கொத்தனார்", "brickwork"], [], 5.0, "Mason", ["Construction and daily-wage work"], ["daily_wage"], 16000, "Kannalam", "Villupuram", "Tamil Nadu", "604204", 15, "strictly_local", ["Tamil"], False),
            "job": _make_job("NJ_LOC_1", "Village e-Sevai Data Entry Operator", "Computer typing and Excel citizen form entry.", "Office and administration", ["e-sevai", "data entry", "excel"], "higher_secondary", False, 0.0, "Kannalam CSC", "Kannalam", "Villupuram", "Tamil Nadu", "604204", 14000, None, "full_time", "9 AM - 5 PM", ["Tamil"]),
        },
        {
            "case_id": "NEG_LOC_02",
            "negative_type": "same_location_unrelated_skills",
            "candidate": _make_candidate("NC_LOC_2", "none", ["தையல்", "stitching"], [], 3.0, "Tailor", ["Tailoring and handicrafts"], ["full_time"], 14000, "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 20, "nearby_towns", ["Tamil"], False),
            "job": _make_job("NJ_LOC_2", "Light Commercial Van Driver", "Local shop transport and van delivery driving.", "Driving and delivery", ["van driver", "delivery"], "none", False, 1.0, "Tiruppur Logistics", "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 17000, None, "full_time", "8 AM - 6 PM", ["Tamil"]),
        },
        # 2. Same employment type, unrelated skills
        {
            "case_id": "NEG_EMP_01",
            "negative_type": "same_employment_type_unrelated_skills",
            "candidate": _make_candidate("NC_EMP_1", "none", ["கொத்தனார்", "brickwork"], [], 4.0, "Mason", ["Construction and daily-wage work"], ["daily_wage"], 16000, "Kannalam", "Villupuram", "Tamil Nadu", "604204", 15, "nearby_towns", ["Tamil"], False),
            "job": _make_job("NJ_EMP_1", "Paddy Harvesting & Irrigation Worker", "Daily wage farm worker for paddy harvesting and irrigation.", "Agriculture and farming", ["harvesting", "irrigation", "farming"], "none", False, 0.0, "Gingee Farms", "Gingee", "Villupuram", "Tamil Nadu", "604202", None, 650, "daily_wage", "6 AM - 2 PM", ["Tamil"]),
        },
        {
            "case_id": "NEG_EMP_02",
            "negative_type": "same_employment_type_unrelated_skills",
            "candidate": _make_candidate("NC_EMP_2", "higher_secondary", ["shop sales", "billing"], [], 1.0, "Cashier", ["Retail and sales"], ["part_time"], 10000, "Madurai", "Madurai", "Tamil Nadu", "625001", 15, "nearby_towns", ["Tamil"], False),
            "job": _make_job("NJ_EMP_2", "Two-Wheeler Parcel Delivery Rider", "Part-time parcel delivery riding in Madurai.", "Driving and delivery", ["delivery", "two wheeler", "driving"], "none", False, 0.0, "Madurai Express", "Madurai", "Madurai", "Tamil Nadu", "625001", 11000, None, "part_time", "5 PM - 9 PM", ["Tamil"]),
        },
        # 3. Same broad category, unrelated practical skills
        {
            "case_id": "NEG_CAT_01",
            "negative_type": "same_category_unrelated_practical_skills",
            "candidate": _make_candidate("NC_CAT_1", "primary", ["প্যাকেজিং", "কারখানার কাজ"], [], 1.5, "Factory packer", ["Factory and manufacturing"], ["full_time"], 13000, "Howrah", "Howrah", "West Bengal", "711101", 15, "nearby_towns", ["Bengali"], False),
            "job": _make_job("NJ_CAT_1", "CNC & Machine Operator", "Operate CNC lathe and metal welding workshop machine.", "Factory and manufacturing", ["machine operator", "cnc", "welder"], "iti_diploma", False, 2.0, "Howrah Engineering", "Howrah", "Howrah", "West Bengal", "711101", 22000, None, "full_time", "8 AM - 5 PM", ["Bengali"]),
        },
        {
            "case_id": "NEG_CAT_02",
            "negative_type": "same_category_unrelated_practical_skills",
            "candidate": _make_candidate("NC_CAT_2", "iti_diploma", ["ಯಂತ್ರ ನಿರ್ವಾಹಕ", "welder"], [], 3.0, "Machinist", ["Factory and manufacturing"], ["full_time"], 20000, "Bengaluru", "Bengaluru Urban", "Karnataka", "560058", 25, "nearby_towns", ["Kannada"], False),
            "job": _make_job("NJ_CAT_2", "Garment Factory Packaging & QC Helper", "Fold, inspect, and pack finished cotton shirts.", "Factory and manufacturing", ["packaging", "quality check"], "none", False, 0.0, "Peenya Garment Unit", "Bengaluru", "Bengaluru Urban", "Karnataka", "560058", 13500, None, "full_time", "9 AM - 6 PM", ["Kannada"]),
        },
        {
            "case_id": "NEG_CAT_03",
            "negative_type": "same_category_unrelated_practical_skills",
            "candidate": _make_candidate("NC_CAT_3", "middle_or_high_school", ["इलेक्ट्रिशियन", "प्लंबर"], [], 2.0, "Electrician", ["Construction and daily-wage work"], ["full_time"], 17000, "Nagpur", "Nagpur", "Maharashtra", "440001", 20, "nearby_towns", ["Marathi"], False),
            "job": _make_job("NJ_CAT_3", "Building Mason & Plastering Worker", "Brickwork, mortar mixing, and wall plastering.", "Construction and daily-wage work", ["mason", "brickwork", "plastering"], "none", False, 1.0, "Nagpur Civil Works", "Nagpur", "Nagpur", "Maharashtra", "440001", 18000, None, "full_time", "8 AM - 5 PM", ["Marathi"]),
        },
        # 4. Similar surface wording, different job responsibilities
        {
            "case_id": "NEG_WORD_01",
            "negative_type": "similar_wording_different_responsibilities",
            "candidate": _make_candidate("NC_WORD_1", "none", ["தையல்", "நெசவு"], [], 3.0, "தையல்காரர்", ["Tailoring and handicrafts"], ["full_time"], 14000, "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 25, "nearby_towns", ["Tamil"], False),
            "job": _make_job("NJ_WORD_1", "Garment Factory Packaging & Dispatch Helper", "Fold, tag, and pack garment cartons for dispatch.", "Factory and manufacturing", ["packaging", "quality check", "dispatch"], "none", False, 0.0, "Tiruppur Export Packing", "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 13000, None, "full_time", "9 AM - 6 PM", ["Tamil"]),
        },
        {
            "case_id": "NEG_WORD_02",
            "negative_type": "similar_wording_different_responsibilities",
            "candidate": _make_candidate("NC_WORD_2", "graduate", [], ["Python", "FastAPI", "SQL", "backend"], 2.0, "Software Engineer", ["IT and software"], ["full_time"], 40000, "Chennai", "Chennai", "Tamil Nadu", "600028", 25, "nearby_towns", ["English"], False),
            "job": _make_job("NJ_WORD_2", "Transport Logistics Delivery Van Driver", "Drive delivery van for logistics parcel transport.", "Driving and delivery", ["van driver", "delivery", "delivery logistics"], "none", False, 1.0, "Chennai Logistics", "Chennai", "Chennai", "Tamil Nadu", "600028", 18000, None, "full_time", "8 AM - 6 PM", ["Tamil"]),
        },
        {
            "case_id": "NEG_WORD_03",
            "negative_type": "similar_wording_different_responsibilities",
            "candidate": _make_candidate("NC_WORD_3", "higher_secondary", ["hospital", "patient care", "nursing"], [], 2.0, "Ward assistant", ["Healthcare and support services"], ["full_time"], 15000, "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 20, "nearby_towns", ["Telugu"], False),
            "job": _make_job("NJ_WORD_3", "Hospital Front Desk Billing & Excel Clerk", "Hospital counter billing, Excel reports, and computer data entry.", "Office and administration", ["billing", "excel", "data entry"], "higher_secondary", False, 1.0, "Nellore Multi-Care Hospital", "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 15000, None, "full_time", "9 AM - 5 PM", ["Telugu", "English"]),
        },
    ]

    # Explicit no-match candidates evaluated against full negative job pool
    no_match_candidates = [
        _make_candidate("NM_POTTERY", "none", ["pottery", "clay craft"], [], 5.0, "Potter", ["Tailoring and handicrafts"], ["full_time"], 12000, "Villupuram", "Villupuram", "Tamil Nadu", "605602", 20, "nearby_towns", ["Tamil"], False),
        _make_candidate("NM_FISHING", "none", ["deep sea fishing", "net mending"], [], 6.0, "Fisherman", ["Agriculture and farming"], ["daily_wage"], 15000, "Nagapattinam", "Nagapattinam", "Tamil Nadu", "611001", 15, "strictly_local", ["Tamil"], False),
    ]

    payload = {
        "is_synthetic": True,
        "data_origin": "synthetic_gramjob_negatives_v1",
        "negative_pairs": cases,
        "no_match_candidates": no_match_candidates,
    }
    out_path = get_project_root() / "data" / "synthetic" / "synthetic_negative_suite.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def evaluate_negative_and_nomatch_suite(matchers: list[tuple[str, Any]]) -> dict[str, Any]:
    """Evaluate negative pair rejection rate and no-match detection across models."""
    suite = build_controlled_negative_suite()
    neg_jobs = [JobVacancy(**c["job"]) for c in suite["negative_pairs"]]
    no_match_cands = [CandidateProfile(**c) for c in suite["no_match_candidates"]]

    results: dict[str, Any] = {}
    for name, matcher in matchers:
        rejected = 0
        leaked: list[dict[str, Any]] = []
        by_type: dict[str, dict[str, int]] = {}

        for case in suite["negative_pairs"]:
            ntype = case["negative_type"]
            by_type.setdefault(ntype, {"total": 0, "rejected": 0})
            by_type[ntype]["total"] += 1

            cand = CandidateProfile(**case["candidate"])
            job = JobVacancy(**case["job"])
            recs = matcher.recommend_jobs_for_candidate(cand, [job], top_k=5, reference_date=date(2026, 12, 25))
            if not recs:
                rejected += 1
                by_type[ntype]["rejected"] += 1
            else:
                leaked.append({
                    "case_id": case["case_id"],
                    "negative_type": ntype,
                    "score": recs[0].matching_score,
                    "explanation": recs[0].explanation,
                })

        no_match_ok = 0
        no_match_leaks: list[dict[str, Any]] = []
        for nm_cand in no_match_cands:
            resp = matcher.recommend_with_status(nm_cand, neg_jobs, top_k=5, reference_date=date(2026, 12, 25))
            if resp.status == "no_suitable_jobs_found" and len(resp.recommendations) == 0:
                no_match_ok += 1
            else:
                no_match_leaks.append({
                    "candidate_id": nm_cand.candidate_id,
                    "status": resp.status,
                    "returned": [(r.job_id, r.matching_score) for r in resp.recommendations],
                })

        total_neg = len(suite["negative_pairs"])
        results[name] = {
            "negative_rejection_rate": round(rejected / total_neg, 4),
            "rejected_count": rejected,
            "total_negative_pairs": total_neg,
            "leaked_false_positives": leaked,
            "by_negative_type": by_type,
            "no_match_detection_accuracy": round(no_match_ok / len(no_match_cands), 4),
            "no_match_passed": no_match_ok,
            "total_no_match_cases": len(no_match_cands),
            "no_match_leaks": no_match_leaks,
        }
    return results
