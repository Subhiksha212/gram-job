"""Reproducible feature engineering for Phase 4 ML ranking model.

All features are strictly fairness-compliant (no gender, caste, religion, or age)
and preserve practical-skill and non-formal-education inclusivity.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from src.matching.hybrid_matcher import (
    HybridJobMatcher,
    _candidate_semantic_document,
    _job_semantic_document,
)
from src.matching.semantic_encoder import SemanticSimilarityEncoder
from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import normalize_skills_list

PAIR_FEATURE_NAMES: tuple[str, ...] = (
    "canonical_skill_recall",
    "granular_token_overlap",
    "effective_skill_score",
    "tfidf_similarity",
    "dense_semantic_similarity",
    "category_match",
    "location_compatibility",
    "experience_match",
    "education_compatibility",
    "salary_compatibility",
    "employment_type_compatibility",
    "skill_x_semantic",
)

IMPROVED_PAIR_FEATURE_NAMES: tuple[str, ...] = (
    *PAIR_FEATURE_NAMES,
    "required_skill_coverage",
    "preferred_skill_match",
    "responsibility_alignment",
)


def extract_pair_features(
    candidate: CandidateProfile,
    job: JobVacancy,
    tfidf_sim: float,
    dense_sim: float | None = None,
    helper_matcher: HybridJobMatcher | None = None,
) -> tuple[dict[str, float], list[str], list[str], str, str]:
    """Extract normalized [0, 1] features + explainability metadata for one candidate-job pair."""
    matcher = helper_matcher or HybridJobMatcher()
    effective_dense = float(tfidf_sim if dense_sim is None else dense_sim)

    cand_canon = list(
        dict.fromkeys([
            *candidate.canonical_skills,
            *normalize_skills_list([
                *candidate.practical_skills,
                *candidate.professional_skills,
                *candidate.transferable_skills,
                candidate.previous_occupation or "",
            ]),
        ])
    )

    skill_details = matcher._score_skills_detailed(candidate, job)
    category_score = matcher._score_category(candidate, job, cand_canon)
    location_score, location_label = matcher._score_location(candidate, job)
    exp_score = matcher._score_experience(candidate, job)
    edu_score, _ = matcher._score_education(candidate, job)
    salary_score = matcher._score_salary(candidate, job)
    emp_score, emp_label = matcher._score_employment_type(candidate, job)

    skill_score = float(skill_details["skill_score"])
    feature_dict = {
        "canonical_skill_recall": float(skill_details["canon_recall"]),
        "granular_token_overlap": float(skill_details["token_overlap"]),
        "effective_skill_score": skill_score,
        "tfidf_similarity": float(tfidf_sim),
        "dense_semantic_similarity": float(effective_dense),
        "category_match": float(category_score),
        "location_compatibility": float(location_score),
        "experience_match": float(exp_score),
        "education_compatibility": float(edu_score),
        "salary_compatibility": float(salary_score),
        "employment_type_compatibility": float(emp_score),
        "skill_x_semantic": float(skill_score * max(tfidf_sim, effective_dense)),
        "required_skill_coverage": float(skill_details["required_skill_coverage"]),
        "preferred_skill_match": float(skill_details["preferred_skill_match"]),
        "responsibility_alignment": float(skill_details["responsibility_alignment"]),
    }
    return (
        feature_dict,
        skill_details["matching_skills"],
        skill_details["missing_skills"],
        location_label,
        emp_label,
    )


def build_feature_matrix_for_pairs(
    pairs: list[tuple[CandidateProfile, JobVacancy]],
    tfidf_encoder: SemanticSimilarityEncoder | None = None,
    dense_encoder: SemanticSimilarityEncoder | None = None,
    feature_names: tuple[str, ...] = PAIR_FEATURE_NAMES,
) -> np.ndarray:
    """Compute `(N, len(feature_names))` feature matrix reproducibly for a list of pairs."""
    if not pairs:
        return np.zeros((0, len(feature_names)), dtype=np.float32)

    tf_enc = tfidf_encoder or SemanticSimilarityEncoder(backend="tfidf")
    matcher = HybridJobMatcher()

    cand_docs: list[str] = []
    job_docs: list[str] = []
    for cand, job in pairs:
        c_canon = list(
            dict.fromkeys([
                *cand.canonical_skills,
                *normalize_skills_list([
                    *cand.practical_skills,
                    *cand.professional_skills,
                    *cand.transferable_skills,
                    cand.previous_occupation or "",
                ]),
            ])
        )
        j_canon = list(
            dict.fromkeys([
                *job.canonical_required_skills,
                *normalize_skills_list([job.title, job.description, job.responsibilities, *job.required_skills]),
            ])
        )
        cand_docs.append(_candidate_semantic_document(cand, c_canon))
        job_docs.append(_job_semantic_document(job, j_canon))

    tfidf_sims = tf_enc.similarity_pairs_batch(cand_docs, job_docs)
    if dense_encoder is not None and dense_encoder.active_backend == "sentence_transformer":
        dense_sims: list[float | None] = list(dense_encoder.similarity_pairs_batch(cand_docs, job_docs))
    else:
        dense_sims = [None for _ in pairs]

    rows: list[list[float]] = []
    for (cand, job), tf_sim, dn_sim in zip(pairs, tfidf_sims, dense_sims):
        feats, _, _, _, _ = extract_pair_features(cand, job, tf_sim, dn_sim, helper_matcher=matcher)
        rows.append([feats[name] for name in feature_names])

    return np.asarray(rows, dtype=np.float32)


def role_radar_dicts_to_schemas(
    jobs_raw: list[dict[str, Any]],
    profiles_raw: list[dict[str, Any]],
) -> tuple[dict[str, JobVacancy], dict[str, CandidateProfile]]:
    """Convert cleaned Role Radar JSON dictionaries into GramJob schemas for training/eval."""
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
    return job_map, prof_map
