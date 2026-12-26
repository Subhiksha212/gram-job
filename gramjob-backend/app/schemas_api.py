"""Pydantic request/response models for the GramJob FastAPI service."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

from app.config import ensure_ai_on_path

ensure_ai_on_path()

from src.preprocessing.schemas import EducationLevel, MobilityMode


class LoginRequest(BaseModel):
    role: Literal["jobseeker", "employer", "admin"] | None = None
    mobile: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=1, max_length=128)


class OtpSendRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=15)
    role: Literal["jobseeker", "employer", "admin"] = "jobseeker"


class OtpVerifyRequest(BaseModel):
    mobile: str = Field(min_length=10, max_length=15)
    otp: str = Field(min_length=4, max_length=8)
    role: Literal["jobseeker", "employer", "admin"] = "jobseeker"


class JobSeekerRegisterRequest(BaseModel):
    fullName: str = Field(min_length=1, max_length=200)
    age: int = Field(ge=14, le=100)
    dateOfBirth: str = Field(default="", max_length=32)
    gender: str = Field(default="", max_length=32)  # Optional; NEVER used in AI ranking
    village: str = Field(default="", max_length=150)
    stateId: str = Field(default="TN", max_length=20)
    districtId: str = Field(default="", max_length=40)
    pincode: str = Field(default="", max_length=10)
    travelDistance: str = Field(default="within_25_km", max_length=50)
    mobile: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=4, max_length=128)
    picturePin: str | None = Field(default=None, max_length=32)
    education: str = Field(default="none")
    skills: list[str] = Field(default_factory=list)
    otherSkill: str = Field(default="")
    hasExperience: bool = False
    previousWork: str = Field(default="", max_length=200)
    experience: str = Field(default="fresher")
    certificates: str = Field(default="", max_length=300)
    preferredCategories: list[str] = Field(default_factory=list)
    expectedSalary: float | None = Field(default=None, ge=0)
    payBasis: str = Field(default="monthly", max_length=20)  # daily | monthly
    jobPreferences: list[str] = Field(default_factory=list)
    otherPreference: str = Field(default="")
    startWhen: str = Field(default="immediately", max_length=40)
    relocate: str = Field(default="no", max_length=30)
    crossDistrictOrState: str = Field(default="no", max_length=30)
    preferredLanguage: str = Field(default="en")
    jobInfoLanguage: str = Field(default="")
    prefersVoice: bool = False
    wantsReadAloud: bool = False
    notificationChannels: list[str] = Field(default_factory=list)
    notificationConsent: bool = False
    notificationConsentAt: str = Field(default="", max_length=64)
    byOperator: bool = False
    operatorId: str = Field(default="")


class EmployerRegisterRequest(BaseModel):
    companyName: str = Field(min_length=1, max_length=200)
    contactPerson: str = Field(min_length=1, max_length=200)
    mobile: str = Field(min_length=6, max_length=20)
    password: str = Field(min_length=4, max_length=128)
    picturePin: str | None = Field(default=None, max_length=32)
    businessCategory: str = Field(default="", max_length=120)
    village: str = Field(default="", max_length=150)
    stateId: str = Field(default="TN", max_length=20)
    districtId: str = Field(default="", max_length=40)
    pincode: str = Field(default="", max_length=10)
    workerTypes: str = Field(default="", max_length=300)
    requiredSkills: list[str] = Field(default_factory=list)
    workerCount: int | None = Field(default=None, ge=1)
    offeredWage: str = Field(default="", max_length=100)
    employmentTypes: list[str] = Field(default_factory=list)
    workingHours: str = Field(default="", max_length=120)
    hiringTimeline: str = Field(default="", max_length=80)
    requiredLanguages: list[str] = Field(default_factory=list)
    prefersVoicePosting: bool = False
    autoRecommendCandidates: bool = True
    verificationNote: str = Field(default="", max_length=300)


class JobCreateRequest(BaseModel):
    job_id: str | None = None
    title: str = Field(min_length=2, max_length=250)
    description: str = Field(default="")
    responsibilities: str = Field(default="")
    category: str = Field(default="Agriculture and farming")
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_education: EducationLevel = "none"
    requires_formal_education: bool = False
    required_experience_years: float = Field(default=0.0, ge=0.0)
    employer_name: str = Field(default="Local Employer")
    employer_verified: bool = True
    village_or_city: str | None = None
    district: str | None = None
    state: str | None = None
    pin_code: str | None = None
    remote_allowed: bool = False
    salary_monthly_inr: float | None = Field(default=None, ge=0.0)
    daily_wage_inr: float | None = Field(default=None, ge=0.0)
    employment_type: str = Field(default="full_time")
    working_hours: str | None = None
    num_vacancies: int = Field(default=1, ge=1)
    preferred_languages: list[str] = Field(default_factory=lambda: ["Tamil", "English"])
    application_deadline: str | None = None
    posted_via_voice: bool = False
    lat: float | None = None
    lng: float | None = None
    localized: dict[str, Any] | None = None


class JobApplyRequest(BaseModel):
    candidate_id: str | None = None


class VoiceExtractRequest(BaseModel):
    transcript: str = Field(min_length=1)
    language: str = Field(default="en")


class VoiceTTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1500)
    language: str = Field(default="en")
    speaking_speed: float = Field(default=0.95, ge=0.5, le=2.0)


class CandidateMatchResponse(BaseModel):
    candidate_id: str
    status: str
    message: str
    total_eligible_vacancies: int
    recommendations: list[dict[str, Any]]
