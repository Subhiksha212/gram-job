"""Vacancy eligibility validation: exclude expired, unverified, incomplete, or duplicate listings."""

from __future__ import annotations

from datetime import date
from src.preprocessing.schemas import JobVacancy


def validate_vacancy(
    job: JobVacancy,
    *,
    require_verified: bool = True,
    exclude_expired: bool = True,
    reference_date: date | None = None,
) -> tuple[bool, str]:
    """Check whether a vacancy is complete, unexpired, and verified for recommendation."""
    if not job.job_id.strip() or not job.title.strip():
        return False, "incomplete_missing_id_or_title"

    has_skill_or_desc = bool(
        job.description.strip() or job.required_skills or job.canonical_required_skills
    )
    if not has_skill_or_desc:
        return False, "incomplete_missing_description_and_skills"

    has_location = bool(
        job.remote_allowed
        or (job.village_or_city and job.village_or_city.strip())
        or (job.district and job.district.strip())
        or (job.state and job.state.strip())
        or (job.pin_code and job.pin_code.strip())
    )
    if not has_location:
        return False, "incomplete_missing_location"

    if exclude_expired and job.application_deadline:
        try:
            deadline = date.fromisoformat(job.application_deadline.strip()[:10])
            today = reference_date or date.today()
            if deadline < today:
                return False, f"expired_deadline_{deadline.isoformat()}"
        except ValueError:
            return False, "incomplete_invalid_deadline"

    if require_verified and not job.employer_verified:
        return False, "unverified_employer"

    return True, "eligible"


def filter_eligible_vacancies(
    jobs: list[JobVacancy],
    *,
    require_verified: bool = True,
    exclude_expired: bool = True,
    reference_date: date | None = None,
    deduplicate: bool = True,
) -> list[JobVacancy]:
    """Return eligible vacancies, removing duplicates by `job_id` or identical posting signature."""
    eligible: list[JobVacancy] = []
    seen_ids: set[str] = set()
    seen_signatures: set[tuple[str, str, str, str, float | None, float | None]] = set()

    for job in jobs:
        ok, _ = validate_vacancy(
            job,
            require_verified=require_verified,
            exclude_expired=exclude_expired,
            reference_date=reference_date,
        )
        if not ok:
            continue
        if deduplicate:
            jid = job.job_id.strip()
            sig = (
                job.title.strip().lower(),
                job.employer_name.strip().lower(),
                (job.village_or_city or job.district or job.state or "").strip().lower(),
                job.employment_type.strip().lower(),
                job.daily_wage_inr,
                job.salary_monthly_inr,
            )
            if jid in seen_ids or sig in seen_signatures:
                continue
            seen_ids.add(jid)
            seen_signatures.add(sig)
        eligible.append(job)
    return eligible
