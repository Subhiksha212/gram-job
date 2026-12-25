"""Structured Pydantic schemas for GramJob candidates, vacancies, and match results.

Schema fields incorporate all project requirements (Sections 3, 4, 10) plus accessibility
and trust signals identified in the GramJob field survey (voice preference, read-aloud,
e-Sevai assisted registration, verified employer flags).
"""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

EducationLevel = Literal[
    "none",
    "primary",
    "middle_or_high_school",
    "higher_secondary",
    "iti_diploma",
    "graduate",
    "postgraduate",
]

MobilityMode = Literal["strictly_local", "nearby_towns", "willing_to_relocate"]
AlertChannel = Literal["whatsapp", "sms", "phone_call", "e_sevai", "app"]


class CandidateProfile(BaseModel):
    candidate_id: str
    education_level: EducationLevel = "none"
    practical_skills: list[str] = Field(default_factory=list)
    professional_skills: list[str] = Field(default_factory=list)
    transferable_skills: list[str] = Field(default_factory=list)
    canonical_skills: list[str] = Field(default_factory=list)
    experience_years: float = Field(default=0.0, ge=0.0)
    previous_occupation: str | None = None
    preferred_job_categories: list[str] = Field(default_factory=list)
    preferred_employment_types: list[str] = Field(default_factory=list)
    expected_salary_monthly_inr: float | None = Field(default=None, ge=0.0)
    village: str | None = None
    district: str | None = None
    state: str | None = None
    pin_code: str | None = None
    preferred_working_distance_km: float | None = Field(default=15.0, ge=0.0)
    mobility_mode: MobilityMode = "nearby_towns"
    preferred_languages: list[str] = Field(default_factory=lambda: ["Tamil"])
    availability: str = "immediate"
    willing_to_relocate: bool = False
    # Survey-informed accessibility & registration metadata
    needs_e_sevai_assistance: bool = False
    prefers_voice: bool = False
    needs_read_aloud: bool = False
    preferred_alert_channel: AlertChannel = "whatsapp"
    data_origin: str = "application_user"
    is_synthetic: bool = False


class JobVacancy(BaseModel):
    job_id: str
    title: str
    description: str = ""
    responsibilities: str = ""
    category: str = "Office and administration"
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    canonical_required_skills: list[str] = Field(default_factory=list)
    minimum_education: EducationLevel = "none"
    requires_formal_education: bool = False
    required_experience_years: float = Field(default=0.0, ge=0.0)
    employer_name: str = "Local Employer"
    employer_verified: bool = False
    village_or_city: str | None = None
    district: str | None = None
    state: str | None = None
    pin_code: str | None = None
    remote_allowed: bool = False
    salary_monthly_inr: float | None = Field(default=None, ge=0.0)
    daily_wage_inr: float | None = Field(default=None, ge=0.0)
    employment_type: str = "full_time"
    working_hours: str | None = None
    num_vacancies: int = Field(default=1, ge=1)
    preferred_languages: list[str] = Field(default_factory=lambda: ["Tamil", "English"])
    application_deadline: str | None = None
    posted_via_voice: bool = False
    data_origin: str = "application_employer"
    is_synthetic: bool = False


class MatchRecommendation(BaseModel):
    candidate_id: str
    job_id: str
    matching_score: float = Field(ge=0.0, le=100.0)
    matching_skills: list[str] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)
    location_compatibility: str
    employment_type_compatibility: str
    explanation: str
    read_aloud_summary: str


class RecommendationResponse(BaseModel):
    status: Literal["ok", "no_suitable_jobs_found"]
    message: str
    min_score_threshold: float
    total_eligible_vacancies: int
    filtered_below_threshold: int
    recommendations: list[MatchRecommendation] = Field(default_factory=list)
