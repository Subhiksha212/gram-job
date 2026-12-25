"""Simple keyword-overlap baseline matcher for benchmarking against the hybrid engine."""

from __future__ import annotations

from datetime import date

from src.matching.vacancy_filter import filter_eligible_vacancies
from src.preprocessing.schemas import CandidateProfile, JobVacancy, MatchRecommendation


class SimpleKeywordBaselineMatcher:
    """Naive raw-keyword overlap matcher without multilingual aliases, TF-IDF, or fairness rules."""

    def score_pair(self, candidate: CandidateProfile, job: JobVacancy) -> MatchRecommendation:
        cand_tokens = {
            tok.strip().lower()
            for tok in [*candidate.practical_skills, *candidate.professional_skills]
            if tok and tok.strip()
        }
        job_text = f"{job.title} {job.description} {' '.join(job.required_skills)}".lower()

        req_skills = [s for s in job.required_skills if s and s.strip()]
        if req_skills:
            matched = [s for s in req_skills if any(tok in s.lower() or s.lower() in tok for tok in cand_tokens)]
            missing = [s for s in req_skills if s not in matched]
            skill_score = 100.0 * len(matched) / len(req_skills)
        else:
            matched = [tok for tok in cand_tokens if tok in job_text]
            missing = []
            skill_score = min(100.0, 40.0 * len(matched)) if cand_tokens else 0.0

        score = round(max(0.0, min(100.0, skill_score)), 2)
        return MatchRecommendation(
            candidate_id=candidate.candidate_id,
            job_id=job.job_id,
            matching_score=score,
            matching_skills=matched,
            missing_required_skills=missing,
            location_compatibility="not_evaluated_in_baseline",
            employment_type_compatibility="not_evaluated_in_baseline",
            explanation=f"Baseline raw keyword overlap: {len(matched)} matched skill(s).",
            read_aloud_summary=f"{job.title}. Baseline score {int(round(score))} out of 100.",
        )

    def recommend_jobs_for_candidate(
        self,
        candidate: CandidateProfile,
        jobs: list[JobVacancy],
        *,
        top_k: int = 5,
        require_verified: bool = True,
        exclude_expired: bool = True,
        reference_date: date | None = None,
    ) -> list[MatchRecommendation]:
        eligible_jobs = filter_eligible_vacancies(
            jobs,
            require_verified=require_verified,
            exclude_expired=exclude_expired,
            reference_date=reference_date,
        )
        scored = [self.score_pair(candidate, job) for job in eligible_jobs]
        scored.sort(key=lambda r: r.matching_score, reverse=True)
        return scored[:top_k]
