"""Phase 2: Clean, normalize, and split the Role Radar dataset (`oksomu/role-radar-dataset`).

Key operations:
1. Filter out non-Indian postings (e.g., `Cincinnati, OH`, `Detroit, USA`) while keeping Indian
   cities and remote-in-India listings.
2. Map Role Radar fields into GramJob's standardized schema and 12 employment categories.
3. Normalize candidate and job skills to canonical IDs (`SKILL_*`).
4. Preserve explicit provenance (`is_synthetic`, `data_origin`) — separating the 202 resume-extracted
   profiles from the 438 synthetic profiles, and isolating `gold_labels.json` from training splits.
5. Create candidate-grouped train / validation / test splits (no candidate leakage across splits).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from src.skills.normalizer import (
    infer_categories_from_skills,
    map_role_radar_to_category,
    normalize_skills_list,
)

INDIA_CITY_STATE_MAP: dict[str, tuple[str, str]] = {
    "bengaluru": ("Bengaluru", "Karnataka"),
    "bangalore": ("Bengaluru", "Karnataka"),
    "hyderabad": ("Hyderabad", "Telangana"),
    "mumbai": ("Mumbai", "Maharashtra"),
    "navi mumbai": ("Navi Mumbai", "Maharashtra"),
    "thane": ("Thane", "Maharashtra"),
    "pune": ("Pune", "Maharashtra"),
    "chennai": ("Chennai", "Tamil Nadu"),
    "ahmedabad": ("Ahmedabad", "Gujarat"),
    "jaipur": ("Jaipur", "Rajasthan"),
    "kolkata": ("Kolkata", "West Bengal"),
    "delhi": ("Delhi", "Delhi"),
    "new delhi": ("New Delhi", "Delhi"),
    "gurgaon": ("Gurugram", "Haryana"),
    "gurugram": ("Gurugram", "Haryana"),
    "noida": ("Noida", "Uttar Pradesh"),
    "kochi": ("Kochi", "Kerala"),
    "coimbatore": ("Coimbatore", "Tamil Nadu"),
    "chandigarh": ("Chandigarh", "Chandigarh"),
    "indore": ("Indore", "Madhya Pradesh"),
    "surat": ("Surat", "Gujarat"),
    "nagpur": ("Nagpur", "Maharashtra"),
}

EMPLOYMENT_TYPE_MAP: dict[str, str] = {
    "full-time": "full_time",
    "part-time": "part_time",
    "contract": "contract",
    "temporary": "temporary",
    "internship": "temporary",
    "volunteer": "part_time",
    "other": "full_time",
}


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def parse_indian_location(raw_location: Any, remote_hint: Any = None) -> tuple[bool, str | None, str | None, bool]:
    """Return `(is_india_relevant, city, state, is_remote)` for a Role Radar location string."""
    is_remote = bool(remote_hint) if pd.notna(remote_hint) else False
    if raw_location is None or pd.isna(raw_location):
        return (is_remote, "Remote" if is_remote else None, None, is_remote)

    text = str(raw_location).strip()
    lower = text.lower()
    if "remote" in lower:
        is_remote = True

    for key, (city, state) in INDIA_CITY_STATE_MAP.items():
        if key in lower:
            return (True, city, state, is_remote)

    if "india" in lower:
        city_part = text.split(",")[0].strip()
        return (True, city_part or None, None, is_remote)

    if lower == "remote":
        return (True, "Remote", None, True)

    return (False, None, None, is_remote)


def clean_role_radar_jobs(raw_jobs: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean and normalize scraped Role Radar job postings, removing non-Indian rows."""
    cleaned_rows: list[dict[str, Any]] = []
    dropped_non_india = 0

    for item in raw_jobs:
        is_india, city, state, is_remote = parse_indian_location(item.get("location"), item.get("remote_hint"))
        if not is_india:
            dropped_non_india += 1
            continue

        title = str(item.get("title") or "").strip()
        desc = str(item.get("description") or "").strip()
        category = map_role_radar_to_category(item.get("role_family_hint"), item.get("industry"), title)
        canonical_skills = normalize_skills_list([title, desc[:1200]])

        raw_emp_type = str(item.get("employment_type") or "Full-time").strip().lower()
        emp_type = EMPLOYMENT_TYPE_MAP.get(raw_emp_type, "full_time")

        seniority = str(item.get("seniority_level") or "").lower()
        requires_formal = category in {"IT and software", "Office and administration"} or "director" in seniority

        cleaned_rows.append(
            {
                "job_id": str(item["id"]),
                "title": title,
                "description": desc,
                "category": category,
                "role_family_hint": item.get("role_family_hint"),
                "industry": item.get("industry"),
                "canonical_required_skills": canonical_skills,
                "employment_type": emp_type,
                "seniority_level": item.get("seniority_level"),
                "requires_formal_education": requires_formal,
                "minimum_education": "graduate" if category == "IT and software" else "higher_secondary",
                "employer_name": str(item.get("company") or "Employer"),
                "village_or_city": city,
                "state": state,
                "remote_allowed": is_remote,
                "preferred_languages": ["English"],
                "data_origin": "role_radar_scraped_real",
                "is_synthetic": False,
            }
        )

    df = pd.DataFrame(cleaned_rows)
    stats = {
        "raw_jobs": len(raw_jobs),
        "kept_india_jobs": len(df),
        "dropped_non_india_jobs": dropped_non_india,
    }
    return df, stats


def clean_role_radar_profiles(raw_profiles: list[dict[str, Any]]) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean candidate profiles while preserving synthetic vs. public-resume provenance."""
    cleaned_rows: list[dict[str, Any]] = []
    synthetic_count = 0
    resume_count = 0

    for item in raw_profiles:
        origin_raw = item.get("data_origin")
        is_synth = origin_raw is None or "synthetic" in str(origin_raw).lower()
        if is_synth:
            synthetic_count += 1
            origin_label = "role_radar_synthetic"
        else:
            resume_count += 1
            origin_label = f"role_radar_{origin_raw}"

        primary = item.get("skills_primary") or []
        secondary = item.get("skills_secondary") or []
        roles = item.get("roles") or []
        canonical_skills = normalize_skills_list([*primary, *secondary, *roles])
        inferred_cats = infer_categories_from_skills(canonical_skills)

        prefs = item.get("preferences") or {}
        loc_pref = prefs.get("location") or prefs.get("city") or prefs.get("cities")
        city = None
        if isinstance(loc_pref, list) and loc_pref:
            city = str(loc_pref[0])
        elif isinstance(loc_pref, str) and loc_pref.strip():
            city = loc_pref.strip()

        cleaned_rows.append(
            {
                "candidate_id": str(item["profile_id"]),
                "roles": roles,
                "practical_skills": list(secondary),
                "professional_skills": list(primary),
                "canonical_skills": canonical_skills,
                "preferred_job_categories": inferred_cats or ["Office and administration"],
                "experience_years": float(item.get("experience_years") or 0.0),
                "seniority": item.get("seniority"),
                "domains": item.get("domains") or [],
                "village_or_city": city,
                "willing_to_relocate": bool(prefs.get("willing_to_relocate", prefs.get("remote", False))),
                "preferred_languages": ["English"],
                "data_origin": origin_label,
                "is_synthetic": is_synth,
            }
        )

    df = pd.DataFrame(cleaned_rows)
    stats = {
        "total_profiles": len(df),
        "synthetic_profiles": synthetic_count,
        "public_resume_profiles": resume_count,
    }
    return df, stats


def build_grouped_splits(
    pairs_df: pd.DataFrame,
    labels_df: pd.DataFrame,
    valid_job_ids: set[str],
    excluded_profile_ids: set[str] | None = None,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Join pairs with labels, exclude gold-eval profiles to prevent leakage, and split by `profile_id`."""
    merged = pairs_df.merge(labels_df, on="pair_id", how="inner")
    merged = merged[merged["job_id"].isin(valid_job_ids)].copy()
    if excluded_profile_ids:
        merged = merged[~merged["profile_id"].astype(str).isin(excluded_profile_ids)].copy()
    merged = merged.reset_index(drop=True)
    merged["data_origin"] = "role_radar_llm_plus_static"
    merged["is_synthetic"] = True

    gss_outer = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=random_state)
    train_idx, temp_idx = next(gss_outer.split(merged, groups=merged["profile_id"]))
    train_df = merged.iloc[train_idx].reset_index(drop=True)
    temp_df = merged.iloc[temp_idx].reset_index(drop=True)

    gss_inner = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=random_state)
    val_idx, test_idx = next(gss_inner.split(temp_df, groups=temp_df["profile_id"]))
    val_df = temp_df.iloc[val_idx].reset_index(drop=True)
    test_df = temp_df.iloc[test_idx].reset_index(drop=True)
    return train_df, val_df, test_df


def run_role_radar_preprocessing() -> dict[str, Any]:
    """Clean Role Radar files and write processed datasets to `data/processed/role_radar/`."""
    root = get_project_root()
    raw_dir = root / "data" / "raw" / "role_radar"
    out_dir = root / "data" / "processed" / "role_radar"
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_jobs = json.loads((raw_dir / "scraped_jobs.json").read_text(encoding="utf-8"))
    raw_profiles = json.loads((raw_dir / "synthetic_profiles.json").read_text(encoding="utf-8"))
    pairs_df = pd.DataFrame(json.loads((raw_dir / "phase3_pairs.json").read_text(encoding="utf-8")))
    labels_df = pd.DataFrame(json.loads((raw_dir / "phase3_labels.json").read_text(encoding="utf-8")))
    gold_df = pd.DataFrame(json.loads((raw_dir / "gold_labels.json").read_text(encoding="utf-8")))

    jobs_df, job_stats = clean_role_radar_jobs(raw_jobs)
    profiles_df, profile_stats = clean_role_radar_profiles(raw_profiles)

    valid_job_ids = set(jobs_df["job_id"].astype(str))
    gold_profile_ids = {str(pid).split("_", 1)[0] for pid in gold_df["pair_id"]}
    train_df, val_df, test_df = build_grouped_splits(
        pairs_df, labels_df, valid_job_ids, excluded_profile_ids=gold_profile_ids
    )

    gold_df["data_origin"] = "role_radar_human_gold"
    gold_df["is_synthetic"] = False

    jobs_df.to_json(out_dir / "jobs_cleaned.json", orient="records", indent=2, force_ascii=False)
    profiles_df.to_json(out_dir / "profiles_cleaned.json", orient="records", indent=2, force_ascii=False)
    train_df.to_csv(out_dir / "pairs_train.csv", index=False)
    val_df.to_csv(out_dir / "pairs_val.csv", index=False)
    test_df.to_csv(out_dir / "pairs_test.csv", index=False)
    gold_df.to_json(out_dir / "gold_eval_isolated.json", orient="records", indent=2, force_ascii=False)

    summary = {
        "job_stats": job_stats,
        "profile_stats": profile_stats,
        "category_distribution_jobs": {str(k): int(v) for k, v in jobs_df["category"].value_counts().to_dict().items()},
        "split_sizes": {
            "train_pairs": int(len(train_df)),
            "val_pairs": int(len(val_df)),
            "test_pairs": int(len(test_df)),
            "gold_eval_isolated": int(len(gold_df)),
        },
        "provenance_policy": "Non-Indian jobs dropped; gold_eval kept strictly isolated; synthetic vs real resume origins preserved.",
    }
    (out_dir / "preprocessing_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    summary = run_role_radar_preprocessing()
    print(json.dumps(summary, indent=2))
