"""Phase 3: Hybrid explainable AI job-matching engine for GramJob.

Combines:
1. Multilingual canonical skill matching (`SKILL_*`) + granular token overlap
2. Scikit-learn TF-IDF cosine similarity over skill-enriched descriptions
3. Category alignment (with automatic skill-based fallback when preferences are missing)
4. Location, PIN-prefix, travel distance, and relocation compatibility
5. Fair education handling (only penalizes when a vacancy genuinely requires formal education)
6. Experience, salary/daily-wage normalization, and employment-type compatibility
7. Eligibility filtering (excludes expired, unverified, and incomplete vacancies)
8. Protected-attribute exclusion (never uses gender, caste, religion, or age)
9. Transparent 0-100 scoring, missing-skill reporting, and read-aloud-ready explanations
"""

from __future__ import annotations

from google.protobuf.any_pb2 import Any
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
import re
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.matching.semantic_encoder import SemanticSimilarityEncoder
from src.matching.vacancy_filter import filter_eligible_vacancies, validate_vacancy
from src.preprocessing.schemas import (
    CandidateProfile,
    JobVacancy,
    MatchRecommendation,
    RecommendationResponse,
)
from src.skills.normalizer import (
    get_skill_display_names,
    infer_categories_from_skills,
    normalize_skills_list,
)

EDUCATION_ORDER: dict[str, int] = {
    "none": 0,
    "primary": 1,
    "middle_or_high_school": 2,
    "higher_secondary": 3,
    "iti_diploma": 4,
    "graduate": 5,
    "postgraduate": 6,
}

DEFAULT_WEIGHTS: dict[str, float] = {
    "skills": 0.38,
    "semantic": 0.18,
    "category": 0.12,
    "location": 0.12,
    "experience": 0.08,
    "education": 0.05,
    "salary": 0.04,
    "employment_type": 0.03,
}

COMPATIBLE_EMPLOYMENT_TYPES: dict[str, set[str]] = {
    "full_time": {"permanent", "contract"},
    "permanent": {"full_time"},
    "contract": {"full_time", "temporary"},
    "temporary": {"daily_wage", "contract", "part_time"},
    "daily_wage": {"temporary", "part_time"},
    "part_time": {"temporary", "daily_wage"},
}


@dataclass
class MatchBreakdown:
    """Detailed sub-scores (0-1 each) for transparent explainability."""

    skills: float
    semantic: float
    category: float
    location: float
    experience: float
    education: float
    salary: float
    employment_type: float


_GENERIC_ROLE_TOKENS = frozenset(
    {
        "helper",
        "worker",
        "assistant",
        "operator",
        "staff",
        "work",
        "works",
        "service",
        "services",
        "cleaning",
        "general",
        "local",
        "daily",
        "wage",
        "job",
        "jobs",
        "care",
        "support",
        "associate",
        "trainee",
        "intern",
        "junior",
        "senior",
        "lead",
        "manager",
        "executive",
    }
)


@lru_cache(maxsize=8192)
def _tokenize_tuple_cached(items: tuple[str, ...]) -> frozenset[str]:
    tokens: set[str] = set()
    for item in items:
        if not item:
            continue
        cleaned = re.sub(r"[/,;()]+", " ", str(item).lower()).strip()
        if cleaned:
            tokens.add(cleaned)
            for part in cleaned.split():
                if len(part) >= 2 and part not in _GENERIC_ROLE_TOKENS:
                    tokens.add(part)
    return frozenset(tokens)


def _tokenize_ascii_and_unicode(items: Iterable[str]) -> set[str]:
    return set(_tokenize_tuple_cached(tuple(str(x) for x in items if x)))


def _candidate_semantic_document(candidate: CandidateProfile, cand_canonical: list[str]) -> str:
    canonical_names = get_skill_display_names(cand_canonical)
    inferred_cats = infer_categories_from_skills(cand_canonical)
    parts = [
        *candidate.practical_skills,
        *candidate.professional_skills,
        *candidate.transferable_skills,
        candidate.previous_occupation or "",
        *candidate.preferred_job_categories,
        *inferred_cats,
        *canonical_names,
        *cand_canonical,
    ]
    return " ".join(str(p).strip() for p in parts if p and str(p).strip())


def _job_semantic_document(job: JobVacancy, job_canonical: list[str]) -> str:
    canonical_names = get_skill_display_names(job_canonical)
    parts = [
        job.title,
        job.description,
        job.responsibilities,
        job.category,
        *job.required_skills,
        *job.preferred_skills,
        *canonical_names,
        *job_canonical,
    ]
    return " ".join(str(p).strip() for p in parts if p and str(p).strip())


class HybridJobMatcher:
    """Explainable weighted hybrid job matcher built with Python and Scikit-learn."""

    def __init__(
        self,
        weights: dict[str, float] | None = None,
        min_score_threshold: float = 45.0,
        use_sentence_transformer: bool = False,
    ) -> None:
        self.weights = weights or dict(DEFAULT_WEIGHTS)
        self.min_score_threshold = float(min_score_threshold)
        self.use_sentence_transformer = use_sentence_transformer
        self.semantic_encoder = SemanticSimilarityEncoder(
            backend="sentence_transformer" if use_sentence_transformer else "tfidf",
            allow_fallback_to_tfidf=True,
        )
        total = sum(self.weights.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Matching weights must sum to 1.0, got {total:.4f}")

    @property
    def active_semantic_backend(self) -> str:
        return self.semantic_encoder.active_backend

    def _compute_semantic_similarities(
        self,
        candidate_doc: str,
        job_docs: list[str],
    ) -> list[float]:
        return self.semantic_encoder.similarity_one_to_many(candidate_doc, job_docs)

    def _score_skills_detailed(
        self,
        candidate: CandidateProfile,
        job: JobVacancy,
    ) -> dict[str, Any]:
        """Distinguish required skills, preferred skills, transferable skills, and job responsibilities."""
        cand_core_canon = list(
            dict.fromkeys(
                [
                    *candidate.canonical_skills,
                    *normalize_skills_list([
                        *candidate.practical_skills,
                        *candidate.professional_skills,
                        candidate.previous_occupation or "",
                    ]),
                ]
            )
        )
        cand_trans_canon = normalize_skills_list(candidate.transferable_skills)
        cand_core_set = set(cand_core_canon)
        cand_trans_set = set(cand_trans_canon) - cand_core_set
        cand_all_canon_set = cand_core_set | cand_trans_set

        cand_core_tokens = _tokenize_ascii_and_unicode(
            [*candidate.practical_skills, *candidate.professional_skills, candidate.previous_occupation or ""]
        )
        cand_trans_tokens = _tokenize_ascii_and_unicode(candidate.transferable_skills) - cand_core_tokens
        cand_all_tokens = cand_core_tokens | cand_trans_tokens

        resp_text = " ".join(x for x in [job.title, job.description, job.responsibilities] if x)
        job_resp_canon = list(dict.fromkeys([*job.canonical_required_skills, *normalize_skills_list([resp_text])]))

        # When required_skills are explicitly given, evaluate them strictly as mandatory requirements
        if job.required_skills:
            req_canon = normalize_skills_list(job.required_skills)
            job_req_canon = req_canon if req_canon else job_resp_canon
        else:
            job_req_canon = job_resp_canon

        job_req_set = set(job_req_canon)
        matched_core_canon = [sid for sid in job_req_canon if sid in cand_core_set]
        matched_trans_canon = [sid for sid in job_req_canon if sid in cand_trans_set]
        missing_canon = [sid for sid in job_req_canon if sid not in cand_all_canon_set]

        if job_req_set:
            canon_recall = (len(matched_core_canon) + 0.65 * len(matched_trans_canon)) / len(job_req_set)
        elif not cand_all_canon_set:
            canon_recall = 0.45
        else:
            canon_recall = 0.30

        # Granular token overlap on required skills or job responsibilities
        if job.required_skills:
            job_req_tokens = _tokenize_ascii_and_unicode(job.required_skills)
            core_hits = len(cand_core_tokens & job_req_tokens)
            trans_hits = len(cand_trans_tokens & job_req_tokens)
            token_overlap = ((core_hits + 0.65 * trans_hits) / len(job_req_tokens)) if job_req_tokens else 0.0

            # Per-required-skill coverage (handles Tamil/Hindi/regional aliases vs English tokens)
            req_item_hits = 0.0
            for req in job.required_skills:
                req_c = set(normalize_skills_list([req]))
                req_t = _tokenize_ascii_and_unicode([req])
                if (req_c & cand_core_set) or (req_t & cand_core_tokens):
                    req_item_hits += 1.0
                elif (req_c & cand_trans_set) or (req_t & cand_trans_tokens):
                    req_item_hits += 0.65
            required_skill_coverage = req_item_hits / len(job.required_skills)
        else:
            job_desc_tokens = _tokenize_ascii_and_unicode([job.title, job.description[:1500], job.responsibilities[:500]])
            core_hits = len(cand_core_tokens & job_desc_tokens)
            trans_hits = len(cand_trans_tokens & job_desc_tokens)
            token_overlap = ((core_hits + 0.65 * trans_hits) / len(cand_all_tokens)) if cand_all_tokens else 0.0
            required_skill_coverage = canon_recall

        # Responsibility alignment (title + description + responsibilities)
        if job_resp_canon and cand_all_canon_set:
            resp_canon_sim = len(set(job_resp_canon) & cand_all_canon_set) / len(set(job_resp_canon))
        else:
            resp_canon_sim = 0.0
        resp_tokens = _tokenize_ascii_and_unicode([resp_text[:1500]])
        resp_tok_sim = (len(cand_all_tokens & resp_tokens) / len(cand_all_tokens)) if (cand_all_tokens and resp_tokens) else 0.0
        responsibility_alignment = max(resp_canon_sim, 0.5 * resp_canon_sim + 0.5 * resp_tok_sim)

        # Preferred skills bonus (does not penalize if omitted)
        if job.preferred_skills:
            pref_c = set(normalize_skills_list(job.preferred_skills))
            pref_t = _tokenize_ascii_and_unicode(job.preferred_skills)
            pref_canon_hit = (len(pref_c & cand_all_canon_set) / len(pref_c)) if pref_c else 0.0
            pref_tok_hit = (len(pref_t & cand_all_tokens) / len(pref_t)) if pref_t else 0.0
            preferred_skill_match = max(pref_canon_hit, pref_tok_hit)
        else:
            preferred_skill_match = 0.0

        broad_tech_only = bool(matched_core_canon or matched_trans_canon) and set(matched_core_canon + matched_trans_canon).issubset(
            {"SKILL_IT_SOFTWARE", "SKILL_OFFICE_ADMIN"}
        )
        cand_has_ascii_tokens = any(t.isascii() for t in cand_all_tokens)

        if not cand_all_canon_set and not cand_all_tokens:
            combined_skill_score = 0.35
            required_skill_coverage = 0.35
        elif broad_tech_only and cand_has_ascii_tokens:
            combined_skill_score = 0.45 * canon_recall + 0.55 * token_overlap
        elif job.required_skills:
            if required_skill_coverage == 0.0:
                # Candidate satisfies zero explicitly required skills -> cap strongly to prevent FP inflation
                combined_skill_score = min(0.15, 0.3 * responsibility_alignment)
            else:
                combined_skill_score = min(
                    1.0,
                    max(required_skill_coverage * 0.90, 0.55 * required_skill_coverage + 0.30 * token_overlap + 0.15 * responsibility_alignment)
                    + 0.08 * preferred_skill_match,
                )
        else:
            combined_skill_score = min(1.0, max(canon_recall * 0.85, 0.60 * canon_recall + 0.40 * token_overlap) + 0.05 * preferred_skill_match)

        matching_display = get_skill_display_names([*matched_core_canon, *matched_trans_canon])
        missing_display: list[str] = []
        for req in job.required_skills:
            req_canon = set(normalize_skills_list([req]))
            req_tokens = _tokenize_ascii_and_unicode([req])
            if not (req_canon & cand_all_canon_set) and not (req_tokens & cand_all_tokens):
                missing_display.append(req)
        if not missing_display and missing_canon:
            missing_display = get_skill_display_names(missing_canon)

        return {
            "skill_score": float(min(1.0, combined_skill_score)),
            "canon_recall": float(min(1.0, canon_recall)),
            "token_overlap": float(min(1.0, token_overlap)),
            "required_skill_coverage": float(min(1.0, required_skill_coverage)),
            "preferred_skill_match": float(min(1.0, preferred_skill_match)),
            "responsibility_alignment": float(min(1.0, responsibility_alignment)),
            "matching_skills": matching_display,
            "missing_skills": missing_display,
        }

    def _score_skills(
        self,
        candidate: CandidateProfile,
        job: JobVacancy,
    ) -> tuple[float, list[str], list[str]]:
        details = self._score_skills_detailed(candidate, job)
        return details["skill_score"], details["matching_skills"], details["missing_skills"]

    def _score_category(self, candidate: CandidateProfile, job: JobVacancy, cand_canonical: list[str]) -> float:
        preferred = {c.strip().lower() for c in candidate.preferred_job_categories if c and c.strip()}
        if not preferred:
            inferred = {c.lower() for c in infer_categories_from_skills(cand_canonical)}
            if not inferred:
                return 0.55  # Missing preference handled gracefully
            return 1.0 if job.category.strip().lower() in inferred else 0.30

        if "any available local job" in preferred:
            return 0.85
        return 1.0 if job.category.strip().lower() in preferred else 0.20

    def _score_location(self, candidate: CandidateProfile, job: JobVacancy) -> tuple[float, str]:
        if job.remote_allowed:
            return 1.0, "remote_compatible"

        cand_pin = (candidate.pin_code or "").strip()
        job_pin = (job.pin_code or "").strip()
        cand_city = (candidate.village or "").strip().lower()
        job_city = (job.village_or_city or "").strip().lower()
        cand_dist = (candidate.district or "").strip().lower()
        job_dist = (job.district or "").strip().lower()
        cand_state = (candidate.state or "").strip().lower()
        job_state = (job.state or "").strip().lower()

        if not any([cand_pin, cand_city, cand_dist, cand_state]) or not any([job_pin, job_city, job_dist, job_state]):
            return 0.55, "location_partial_info"

        if cand_pin and job_pin and cand_pin == job_pin:
            return 1.0, f"same_pin_{job_pin}"
        if cand_city and job_city and (cand_city in job_city or job_city in cand_city):
            return 1.0, f"same_location_{job.village_or_city}"
        if cand_pin and job_pin and len(cand_pin) >= 3 and cand_pin[:3] == job_pin[:3]:
            return 0.90, f"nearby_pin_region_{job.district or job.village_or_city}"
        if cand_dist and job_dist and cand_dist == job_dist:
            return 0.88, f"same_district_{job.district}"

        relocate_ok = candidate.willing_to_relocate or candidate.mobility_mode == "willing_to_relocate"
        dist_km = candidate.preferred_working_distance_km or 15.0

        if cand_state and job_state and cand_state == job_state:
            if candidate.mobility_mode == "strictly_local" and dist_km <= 15:
                return 0.40, f"same_state_outside_strict_village_{job.district or job.village_or_city}"
            if relocate_ok or dist_km >= 50:
                return 0.82, f"same_state_accessible_{job.state}"
            return 0.68, f"same_state_nearby_town_{job.district or job.village_or_city}"

        # Different state
        if relocate_ok:
            return 0.78, f"relocation_compatible_{job.state or job.village_or_city}"
        return 0.15, f"outside_preferred_distance_{job.state or job.village_or_city}"

    def _score_experience(self, candidate: CandidateProfile, job: JobVacancy) -> float:
        req = job.required_experience_years
        if req <= 0:
            return 1.0
        exp = candidate.experience_years
        if exp >= req:
            return 1.0
        if exp <= 0:
            return 0.25
        return max(0.25, exp / req)

    def _score_education(self, candidate: CandidateProfile, job: JobVacancy) -> tuple[float, bool]:
        if not job.requires_formal_education or job.minimum_education == "none":
            return 1.0, False
        cand_rank = EDUCATION_ORDER.get(candidate.education_level, 0)
        req_rank = EDUCATION_ORDER.get(job.minimum_education, 0)
        if cand_rank >= req_rank:
            return 1.0, True
        if cand_rank == req_rank - 1:
            return 0.55, True
        return 0.15, True

    def _score_salary(self, candidate: CandidateProfile, job: JobVacancy) -> float:
        offered = job.salary_monthly_inr
        if offered is None and job.daily_wage_inr is not None:
            offered = job.daily_wage_inr * 26.0
        expected = candidate.expected_salary_monthly_inr
        if offered is None or expected is None or expected <= 0:
            return 0.70  # Neutral when salary is unspecified
        if offered >= expected:
            return 1.0
        return max(0.15, offered / expected)

    def _score_employment_type(self, candidate: CandidateProfile, job: JobVacancy) -> tuple[float, str]:
        prefs = {p.strip().lower() for p in candidate.preferred_employment_types if p and p.strip()}
        job_type = job.employment_type.strip().lower()
        if not prefs:
            return 0.75, f"open_to_{job_type}"
        if job_type in prefs:
            return 1.0, f"exact_{job_type}"
        for p in prefs:
            if job_type in COMPATIBLE_EMPLOYMENT_TYPES.get(p, set()):
                return 0.70, f"compatible_{job_type}"
        return 0.20, f"mismatch_wants_{'/'.join(sorted(prefs))}_job_is_{job_type}"

    def score_pair_with_semantic(
        self,
        candidate: CandidateProfile,
        job: JobVacancy,
        semantic_score: float,
    ) -> tuple[MatchRecommendation, MatchBreakdown]:
        """Compute full explainable recommendation and breakdown for one candidate-job pair."""
        cand_canonical = list(
            dict.fromkeys(
                [
                    *candidate.canonical_skills,
                    *normalize_skills_list([
                        *candidate.practical_skills,
                        *candidate.professional_skills,
                        candidate.previous_occupation or "",
                    ]),
                ]
            )
        )
        skill_score, matching_skills, missing_skills = self._score_skills(candidate, job)
        category_score = self._score_category(candidate, job, cand_canonical)
        location_score, location_label = self._score_location(candidate, job)
        experience_score = self._score_experience(candidate, job)
        education_score, edu_required = self._score_education(candidate, job)
        salary_score = self._score_salary(candidate, job)
        emp_score, emp_label = self._score_employment_type(candidate, job)

        breakdown = MatchBreakdown(
            skills=skill_score,
            semantic=semantic_score,
            category=category_score,
            location=location_score,
            experience=experience_score,
            education=education_score,
            salary=salary_score,
            employment_type=emp_score,
        )

        weighted = (
            self.weights["skills"] * breakdown.skills
            + self.weights["semantic"] * breakdown.semantic
            + self.weights["category"] * breakdown.category
            + self.weights["location"] * breakdown.location
            + self.weights["experience"] * breakdown.experience
            + self.weights["education"] * breakdown.education
            + self.weights["salary"] * breakdown.salary
            + self.weights["employment_type"] * breakdown.employment_type
        )
        final_score = round(max(0.0, min(100.0, weighted * 100.0)), 2)

        reasons: list[str] = []
        if matching_skills:
            reasons.append(f"matched skills ({', '.join(matching_skills[:3])})")
        else:
            reasons.append(f"category/semantic alignment with {job.category}")
        reasons.append(f"location: {location_label.replace('_', ' ')}")
        reasons.append(f"employment type: {emp_label.replace('_', ' ')}")
        if not edu_required:
            reasons.append("no formal degree required (practical skills valued)")
        elif education_score >= 0.99:
            reasons.append("meets education requirement")
        else:
            reasons.append(f"requires {job.minimum_education} education")
        if missing_skills:
            reasons.append(f"missing skills: {', '.join(missing_skills[:3])}")

        place = job.village_or_city or job.district or job.state or "your region"
        wage_phrase = ""
        if job.daily_wage_inr:
            wage_phrase = f" Pay is {int(job.daily_wage_inr)} rupees per day."
        elif job.salary_monthly_inr:
            wage_phrase = f" Pay is {int(job.salary_monthly_inr)} rupees per month."

        skill_phrase = (
            f"Matches your {matching_skills[0]} skill."
            if matching_skills
            else f"Fits {job.category} work."
        )
        read_aloud = (
            f"{job.title} at {job.employer_name} in {place}. "
            f"Match score {int(round(final_score))} out of 100. "
            f"{skill_phrase}{wage_phrase}"
        )

        rec = MatchRecommendation(
            candidate_id=candidate.candidate_id,
            job_id=job.job_id,
            matching_score=final_score,
            matching_skills=matching_skills,
            missing_required_skills=missing_skills,
            location_compatibility=location_label,
            employment_type_compatibility=emp_label,
            explanation=f"Score {final_score}/100: " + "; ".join(reasons) + ".",
            read_aloud_summary=read_aloud,
        )
        return rec, breakdown

    def _is_relevant_match(
        self,
        candidate: CandidateProfile,
        rec: MatchRecommendation,
        breakdown: MatchBreakdown,
        threshold: float,
        job: JobVacancy | None = None,
    ) -> bool:
        """Verify score meets threshold and essential practical/semantic skills align."""
        if rec.matching_score < threshold:
            return False

        cand_has_skills = bool(
            candidate.practical_skills
            or candidate.professional_skills
            or candidate.transferable_skills
            or candidate.canonical_skills
        )
        sem_gate = 0.56 if self.active_semantic_backend == "sentence_transformer" else 0.18
        if cand_has_skills:
            if job is not None and job.required_skills and breakdown.skills < 0.25:
                return False
            return breakdown.skills >= 0.25 or breakdown.semantic >= sem_gate
        return breakdown.category >= 0.50 or breakdown.semantic >= (0.45 if self.active_semantic_backend == "sentence_transformer" else 0.15)

    def recommend_with_status(
        self,
        candidate: CandidateProfile,
        jobs: list[JobVacancy],
        *,
        top_k: int = 5,
        min_score_threshold: float | None = None,
        require_verified: bool = True,
        exclude_expired: bool = True,
        reference_date: date | None = None,
    ) -> RecommendationResponse:
        """Return structured top-K recommendations or an explicit 'no_suitable_jobs_found' status."""
        threshold = self.min_score_threshold if min_score_threshold is None else float(min_score_threshold)
        eligible_jobs = filter_eligible_vacancies(
            jobs,
            require_verified=require_verified,
            exclude_expired=exclude_expired,
            reference_date=reference_date,
        )
        if not eligible_jobs:
            return RecommendationResponse(
                status="no_suitable_jobs_found",
                message="No suitable jobs found: no verified, active vacancies are currently available.",
                min_score_threshold=threshold,
                total_eligible_vacancies=0,
                filtered_below_threshold=0,
                recommendations=[],
            )

        cand_canon = normalize_skills_list([
            *candidate.canonical_skills,
            *candidate.practical_skills,
            *candidate.professional_skills,
            *candidate.transferable_skills,
            candidate.previous_occupation or "",
        ])
        cand_doc = _candidate_semantic_document(candidate, cand_canon)
        job_docs = [
            _job_semantic_document(
                j,
                list(dict.fromkeys([*j.canonical_required_skills, *normalize_skills_list([j.title, j.description, j.responsibilities, *j.required_skills])])),
            )
            for j in eligible_jobs
        ]
        sem_scores = self._compute_semantic_similarities(cand_doc, job_docs)

        scored_pairs = [
            (job, *self.score_pair_with_semantic(candidate, job, sem))
            for job, sem in zip(eligible_jobs, sem_scores)
        ]
        suitable = [
            rec for job, rec, brk in scored_pairs
            if self._is_relevant_match(candidate, rec, brk, threshold, job=job)
        ]
        suitable.sort(key=lambda r: r.matching_score, reverse=True)
        top_recs = suitable[:top_k]
        filtered_out = len(scored_pairs) - len(suitable)

        if not top_recs:
            return RecommendationResponse(
                status="no_suitable_jobs_found",
                message="No suitable jobs found matching your skills, location, and preferences right now.",
                min_score_threshold=threshold,
                total_eligible_vacancies=len(eligible_jobs),
                filtered_below_threshold=filtered_out,
                recommendations=[],
            )

        return RecommendationResponse(
            status="ok",
            message=f"Found {len(top_recs)} suitable job recommendation(s).",
            min_score_threshold=threshold,
            total_eligible_vacancies=len(eligible_jobs),
            filtered_below_threshold=filtered_out,
            recommendations=top_recs,
        )

    def recommend_jobs_for_candidate(
        self,
        candidate: CandidateProfile,
        jobs: list[JobVacancy],
        *,
        top_k: int = 5,
        min_score_threshold: float | None = None,
        require_verified: bool = True,
        exclude_expired: bool = True,
        reference_date: date | None = None,
    ) -> list[MatchRecommendation]:
        """Filter eligible vacancies and return up to top-K suitable recommendations."""
        return self.recommend_with_status(
            candidate,
            jobs,
            top_k=top_k,
            min_score_threshold=min_score_threshold,
            require_verified=require_verified,
            exclude_expired=exclude_expired,
            reference_date=reference_date,
        ).recommendations

    def recommend_candidates_for_job(
        self,
        job: JobVacancy,
        candidates: list[CandidateProfile],
        *,
        top_k: int = 5,
        min_score_threshold: float | None = None,
        require_verified: bool = True,
        exclude_expired: bool = True,
        reference_date: date | None = None,
    ) -> list[MatchRecommendation]:
        """Rank top-K suitable candidates for a given eligible vacancy."""
        threshold = self.min_score_threshold if min_score_threshold is None else float(min_score_threshold)
        ok, _ = validate_vacancy(
            job,
            require_verified=require_verified,
            exclude_expired=exclude_expired,
            reference_date=reference_date,
        )
        if not ok or not candidates:
            return []

        job_canon = list(
            dict.fromkeys([*job.canonical_required_skills, *normalize_skills_list([job.title, job.description, *job.required_skills])])
        )
        job_doc = _job_semantic_document(job, job_canon)

        results: list[MatchRecommendation] = []
        cand_docs = [
            _candidate_semantic_document(
                c,
                normalize_skills_list([*c.canonical_skills, *c.practical_skills, *c.professional_skills, c.previous_occupation or ""]),
            )
            for c in candidates
        ]
        if job_doc.strip() and any(d.strip() for d in cand_docs):
            sem_scores = self.semantic_encoder.similarity_one_to_many(job_doc, cand_docs)
        else:
            sem_scores = [0.0 for _ in candidates]

        for cand, sem in zip(candidates, sem_scores):
            rec, brk = self.score_pair_with_semantic(cand, job, sem)
            if self._is_relevant_match(cand, rec, brk, threshold, job=job):
                results.append(rec)

        results.sort(key=lambda r: r.matching_score, reverse=True)
        return results[:top_k]
