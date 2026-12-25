"""Government Employment Guidance module (strictly separate from private-sector matching).

Design rules:
1. Never invent or hallucinate government vacancies, deadlines, or eligibility criteria.
2. Only accept notifications flagged `verified_official=True` with an official government
   source domain (`.gov.in`, `.nic.in`, or explicitly allowlisted statutory body domains).
3. Exclude expired recruitment notifications automatically.
4. Provide simple, read-aloud-ready eligibility explanations (education & age criteria).
"""

from __future__ import annotations

from datetime import date
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from src.matching.hybrid_matcher import EDUCATION_ORDER
from src.preprocessing.schemas import CandidateProfile, EducationLevel

OFFICIAL_PORTAL_DIRECTORIES: tuple[dict[str, str], ...] = (
    {"name": "National Career Service (NCS)", "url": "https://www.ncs.gov.in/", "scope": "All India"},
    {"name": "Staff Selection Commission (SSC)", "url": "https://ssc.gov.in/", "scope": "Central Govt"},
    {"name": "Union Public Service Commission (UPSC)", "url": "https://upsc.gov.in/", "scope": "All India"},
    {"name": "India Post Gramin Dak Sevak (GDS)", "url": "https://indiapostgdsonline.gov.in/", "scope": "Rural & All India"},
    {"name": "Tamil Nadu Public Service Commission (TNPSC)", "url": "https://www.tnpsc.gov.in/", "scope": "Tamil Nadu"},
)

OFFICIAL_DOMAIN_SUFFIXES: tuple[str, ...] = (".gov.in", ".nic.in")


def is_official_government_url(url: str) -> bool:
    """Verify that an application link belongs to an official Indian government domain."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return False
    host = parsed.netloc.lower().split(":")[0]
    return any(host.endswith(suffix) or host == suffix.lstrip(".") for suffix in OFFICIAL_DOMAIN_SUFFIXES)


class VerifiedGovtNotification(BaseModel):
    """Structured record for a verified official government recruitment notice or scheme."""

    notification_id: str
    title: str
    issuing_authority: str
    state_or_scope: str = "All India"
    scheme_or_exam_type: str = "recruitment"
    min_education: EducationLevel = "higher_secondary"
    min_age: int = Field(default=18, ge=14)
    max_age: int = Field(default=35, le=65)
    official_source_url: str
    application_deadline: str
    exam_date: str | None = None
    verified_official: bool = False
    summary: str = ""


class GovtEligibilityResult(BaseModel):
    """Eligibility explanation for a candidate against a verified government notification."""

    notification_id: str
    title: str
    issuing_authority: str
    eligible: bool
    meets_education: bool
    meets_age: bool | None
    official_source_url: str
    application_deadline: str
    exam_date: str | None = None
    explanation: str
    read_aloud_summary: str


class GovtGuidanceResponse(BaseModel):
    """Response container guaranteeing clear messaging when no verified feed is loaded."""

    status: str
    message: str
    official_portals: list[dict[str, str]] = Field(default_factory=list)
    results: list[GovtEligibilityResult] = Field(default_factory=list)


class GovernmentGuidanceService:
    """Validates official government notifications and checks candidate education/age eligibility."""

    def filter_verified_notifications(
        self,
        notifications: list[VerifiedGovtNotification],
        *,
        reference_date: date | None = None,
    ) -> list[VerifiedGovtNotification]:
        today = reference_date or date.today()
        valid: list[VerifiedGovtNotification] = []
        for item in notifications:
            if not item.verified_official:
                continue
            if not is_official_government_url(item.official_source_url):
                continue
            try:
                deadline = date.fromisoformat(item.application_deadline.strip()[:10])
            except ValueError:
                continue
            if deadline < today:
                continue
            valid.append(item)
        return valid

    def check_eligibility(
        self,
        candidate: CandidateProfile,
        notifications: list[VerifiedGovtNotification],
        *,
        candidate_age: int | None = None,
        reference_date: date | None = None,
    ) -> GovtGuidanceResponse:
        verified = self.filter_verified_notifications(notifications, reference_date=reference_date)
        if not verified:
            return GovtGuidanceResponse(
                status="no_verified_notifications_loaded",
                message=(
                    "No verified live government notifications are loaded in this offline module. "
                    "Please check official government portals directly."
                ),
                official_portals=list(OFFICIAL_PORTAL_DIRECTORIES),
                results=[],
            )

        cand_edu_rank = EDUCATION_ORDER.get(candidate.education_level, 0)
        results: list[GovtEligibilityResult] = []
        for notice in verified:
            req_edu_rank = EDUCATION_ORDER.get(notice.min_education, 0)
            meets_edu = cand_edu_rank >= req_edu_rank

            if candidate_age is None:
                meets_age: bool | None = None
                age_note = f"age criteria {notice.min_age}-{notice.max_age} years (age not provided)"
            else:
                meets_age = notice.min_age <= candidate_age <= notice.max_age
                age_note = (
                    f"age {candidate_age} fits {notice.min_age}-{notice.max_age} limit"
                    if meets_age
                    else f"age {candidate_age} outside {notice.min_age}-{notice.max_age} limit"
                )

            eligible = meets_edu and (meets_age is not False)
            edu_note = (
                f"meets minimum education ({notice.min_education})"
                if meets_edu
                else f"requires at least {notice.min_education} education"
            )
            explanation = (
                f"{notice.title} ({notice.issuing_authority}): {edu_note}; {age_note}. "
                f"Deadline: {notice.application_deadline}. Apply only via {notice.official_source_url}"
            )
            read_aloud = (
                f"{notice.title} by {notice.issuing_authority}. "
                f"{'You appear eligible' if eligible else 'Check eligibility criteria'}. "
                f"Last date to apply is {notice.application_deadline}."
            )
            results.append(
                GovtEligibilityResult(
                    notification_id=notice.notification_id,
                    title=notice.title,
                    issuing_authority=notice.issuing_authority,
                    eligible=eligible,
                    meets_education=meets_edu,
                    meets_age=meets_age,
                    official_source_url=notice.official_source_url,
                    application_deadline=notice.application_deadline,
                    exam_date=notice.exam_date,
                    explanation=explanation,
                    read_aloud_summary=read_aloud,
                )
            )

        return GovtGuidanceResponse(
            status="ok",
            message=f"Evaluated {len(results)} verified official notification(s).",
            official_portals=list(OFFICIAL_PORTAL_DIRECTORIES),
            results=results,
        )
