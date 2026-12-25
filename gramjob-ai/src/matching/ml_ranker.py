"""Phase 4: Modular Scikit-learn ML ranking matcher with joblib persistence.

Combines learned feature weights trained on Role Radar splits with GramJob's
fairness guards (no penalty for missing formal education when not required; no
protected attributes; relevance threshold + verified/active vacancy filtering).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from src.matching.hybrid_matcher import (
    HybridJobMatcher,
    _candidate_semantic_document,
    _job_semantic_document,
)
from src.matching.semantic_encoder import SemanticSimilarityEncoder
from src.matching.vacancy_filter import filter_eligible_vacancies, validate_vacancy
from src.preprocessing.schemas import (
    CandidateProfile,
    JobVacancy,
    MatchRecommendation,
    RecommendationResponse,
)
from src.skills.normalizer import normalize_skills_list
from src.training.features import PAIR_FEATURE_NAMES, extract_pair_features


def get_default_ranker_path() -> Path:
    return Path(__file__).resolve().parents[2] / "models" / "gramjob_ml_ranker.joblib"


class MLJobRanker:
    """Job-matching ranker backed by a saved Scikit-learn model and modular semantic encoder."""

    def __init__(
        self,
        model: Any,
        feature_names: tuple[str, ...] = PAIR_FEATURE_NAMES,
        metadata: dict[str, Any] | None = None,
        use_sentence_transformer: bool = False,
        min_score_threshold: float = 45.0,
        fairness_blend_alpha: float = 0.70,
    ) -> None:
        self.model = model
        self.feature_names = tuple(feature_names)
        self.metadata = metadata or {}
        self.min_score_threshold = float(min_score_threshold)
        self.fairness_blend_alpha = float(fairness_blend_alpha)

        self.helper_matcher = HybridJobMatcher(
            min_score_threshold=min_score_threshold,
            use_sentence_transformer=use_sentence_transformer,
        )
        self.tfidf_encoder = SemanticSimilarityEncoder(backend="tfidf")
        self.dense_encoder: SemanticSimilarityEncoder | None = (
            self.helper_matcher.semantic_encoder if use_sentence_transformer else None
        )

    @property
    def active_semantic_backend(self) -> str:
        if self.dense_encoder is not None and self.dense_encoder.active_backend == "sentence_transformer":
            return "tfidf+sentence_transformer"
        return "tfidf"

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path else get_default_ranker_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        bundle = {
            "model": self.model,
            "feature_names": self.feature_names,
            "metadata": self.metadata,
            "min_score_threshold": self.min_score_threshold,
            "fairness_blend_alpha": self.fairness_blend_alpha,
        }
        joblib.dump(bundle, target, compress=3)
        return target

    @classmethod
    def load(
        cls,
        path: str | Path | None = None,
        *,
        use_sentence_transformer: bool = False,
        min_score_threshold: float | None = None,
    ) -> "MLJobRanker":
        source = Path(path) if path else get_default_ranker_path()
        bundle = joblib.load(source)
        threshold = (
            float(min_score_threshold)
            if min_score_threshold is not None
            else float(bundle.get("min_score_threshold", 45.0))
        )
        return cls(
            model=bundle["model"],
            feature_names=tuple(bundle["feature_names"]),
            metadata=bundle.get("metadata", {}),
            use_sentence_transformer=use_sentence_transformer,
            min_score_threshold=threshold,
            fairness_blend_alpha=float(bundle.get("fairness_blend_alpha", 0.70)),
        )

    def predict_feature_matrix(self, X: np.ndarray) -> np.ndarray:
        """Predict raw 0-100 suitability scores from feature matrix `X`."""
        preds = np.asarray(self.model.predict(X), dtype=np.float64)
        return np.clip(preds, 0.0, 100.0)

    def _compute_similarities_for_list(
        self,
        query_doc: str,
        target_docs: list[str],
    ) -> tuple[list[float], list[float | None]]:
        tf_sims = self.tfidf_encoder.similarity_one_to_many(query_doc, target_docs)
        if self.dense_encoder is not None and self.dense_encoder.active_backend == "sentence_transformer":
            dn_sims: list[float | None] = list(self.dense_encoder.similarity_one_to_many(query_doc, target_docs))
        else:
            dn_sims = [None for _ in target_docs]
        return tf_sims, dn_sims

    def _score_batch(
        self,
        candidates: list[CandidateProfile],
        jobs: list[JobVacancy],
        tf_sims: list[float],
        dn_sims: list[float | None],
    ) -> list[tuple[MatchRecommendation, bool]]:
        """Score aligned candidate-job pairs using vectorized ML batch prediction."""
        if not candidates:
            return []

        feats_list = []
        meta_list = []
        hyb_recs = []
        for cand, job, tf_sim, dn_sim in zip(candidates, jobs, tf_sims, dn_sims):
            feats, matching_skills, missing_skills, loc_label, emp_label = extract_pair_features(
                cand, job, tf_sim, dn_sim, helper_matcher=self.helper_matcher
            )
            best_sem = max(tf_sim, dn_sim if dn_sim is not None else tf_sim)
            hybrid_rec, _ = self.helper_matcher.score_pair_with_semantic(cand, job, best_sem)
            feats_list.append([feats[name] for name in self.feature_names])
            meta_list.append((cand, job, feats, best_sem, dn_sim is not None, matching_skills, missing_skills, loc_label, emp_label))
            hyb_recs.append(hybrid_rec)

        X_batch = np.asarray(feats_list, dtype=np.float32)
        ml_raws = self.predict_feature_matrix(X_batch)

        out: list[tuple[MatchRecommendation, bool]] = []
        for (cand, job, feats, best_sem, has_dense, matching_skills, missing_skills, loc_label, emp_label), ml_raw_val, hybrid_rec in zip(
            meta_list, ml_raws, hyb_recs
        ):
            ml_raw = float(ml_raw_val)
            # MiniLM dense embeddings have a higher non-match baseline (~0.20-0.45) than sparse TF-IDF (~0.00-0.10)
            sem_gate = 0.56 if has_dense else 0.18
            cand_has_skills = bool(
                cand.practical_skills or cand.professional_skills or cand.transferable_skills or cand.canonical_skills
            )
            missing_essential_skills = bool(
                cand_has_skills and job.required_skills and feats["required_skill_coverage"] < 0.25 and feats["effective_skill_score"] < 0.25
            )
            non_relocator_mismatch = bool(
                not cand.willing_to_relocate
                and cand.mobility_mode != "willing_to_relocate"
                and feats["location_compatibility"] <= 0.20
            )
            unrelated_skills = cand_has_skills and feats["effective_skill_score"] < 0.25 and best_sem < sem_gate

            blended = self.fairness_blend_alpha * ml_raw + (1.0 - self.fairness_blend_alpha) * hybrid_rec.matching_score
            if missing_essential_skills or unrelated_skills or non_relocator_mismatch:
                blended = min(blended, hybrid_rec.matching_score)
            final_score = round(max(0.0, min(100.0, blended)), 2)

            is_relevant = (
                final_score >= self.min_score_threshold
                and not missing_essential_skills
                and (
                    (feats["effective_skill_score"] >= 0.25 or best_sem >= sem_gate)
                    if cand_has_skills
                    else (feats["category_match"] >= 0.50 or best_sem >= (0.45 if has_dense else 0.15))
                )
            )

            edu_note = (
                "no formal degree required (practical skills valued)"
                if (not job.requires_formal_education or job.minimum_education == "none")
                else ("meets education requirement" if feats["education_compatibility"] >= 0.99 else f"requires {job.minimum_education} education")
            )
            skill_note = f"matched skills ({', '.join(matching_skills[:3])})" if matching_skills else f"semantic/category fit with {job.category}"
            missing_note = f"; missing skills: {', '.join(missing_skills[:3])}" if missing_skills else ""
            explanation = (
                f"ML Ranker Score {final_score}/100 (ML={round(ml_raw, 1)}, Hybrid={hybrid_rec.matching_score}): "
                f"{skill_note}; location: {loc_label.replace('_', ' ')}; "
                f"employment type: {emp_label.replace('_', ' ')}; {edu_note}{missing_note}."
            )

            place = job.village_or_city or job.district or job.state or "your region"
            wage_phrase = ""
            if job.daily_wage_inr:
                wage_phrase = f" Pay is {int(job.daily_wage_inr)} rupees per day."
            elif job.salary_monthly_inr:
                wage_phrase = f" Pay is {int(job.salary_monthly_inr)} rupees per month."
            skill_phrase = f"Matches your {matching_skills[0]} skill." if matching_skills else f"Fits {job.category} work."
            read_aloud = (
                f"{job.title} at {job.employer_name} in {place}. "
                f"Match score {int(round(final_score))} out of 100. {skill_phrase}{wage_phrase}"
            )

            rec = MatchRecommendation(
                candidate_id=cand.candidate_id,
                job_id=job.job_id,
                matching_score=final_score,
                matching_skills=matching_skills,
                missing_required_skills=missing_skills,
                location_compatibility=loc_label,
                employment_type_compatibility=emp_label,
                explanation=explanation,
                read_aloud_summary=read_aloud,
            )
            out.append((rec, is_relevant))
        return out

    def _build_recommendation(
        self,
        candidate: CandidateProfile,
        job: JobVacancy,
        tf_sim: float,
        dn_sim: float | None,
    ) -> tuple[MatchRecommendation, bool]:
        return self._score_batch([candidate], [job], [tf_sim], [dn_sim])[0]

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
        tf_sims, dn_sims = self._compute_similarities_for_list(cand_doc, job_docs)

        scored_batch = self._score_batch(
            [candidate] * len(eligible_jobs),
            eligible_jobs,
            tf_sims,
            dn_sims,
        )
        suitable: list[MatchRecommendation] = [
            rec for rec, is_rel in scored_batch if is_rel and rec.matching_score >= threshold
        ]

        suitable.sort(key=lambda r: r.matching_score, reverse=True)
        top_recs = suitable[:top_k]
        filtered_out = len(eligible_jobs) - len(suitable)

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
        cand_docs = [
            _candidate_semantic_document(
                c,
                normalize_skills_list([*c.canonical_skills, *c.practical_skills, *c.professional_skills, c.previous_occupation or ""]),
            )
            for c in candidates
        ]
        tf_sims, dn_sims = self._compute_similarities_for_list(job_doc, cand_docs)

        scored_batch = self._score_batch(
            candidates,
            [job] * len(candidates),
            tf_sims,
            dn_sims,
        )
        suitable: list[MatchRecommendation] = [
            rec for rec, is_rel in scored_batch if is_rel and rec.matching_score >= threshold
        ]

        suitable.sort(key=lambda r: r.matching_score, reverse=True)
        return suitable[:top_k]
