"""GramJob FastAPI Service — connects React frontend, Oracle/SQLite DB, AI Ranker, Gov Guidance & Voice AI.

Start locally (SQLite dev mode by default, zero setup):
    cd gramjob-backend
    uvicorn app.main:app --reload --port 8000

Switch to Oracle Database:
    $env:GRAMJOB_DB_BACKEND="oracle"
    $env:ORACLE_USER="gramjob_user"
    $env:ORACLE_PASSWORD="your_password"
    $env:ORACLE_DSN="localhost:1521/FREEPDB1"
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import base64
from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware

from app.auth_utils import create_access_token, verify_access_token
from app.config import ensure_ai_on_path, get_models_dir
from app.database import GramJobDatabase
from app.schemas_api import (
    EmployerRegisterRequest,
    JobApplyRequest,
    JobCreateRequest,
    JobSeekerRegisterRequest,
    LoginRequest,
    OtpSendRequest,
    OtpVerifyRequest,
    VoiceExtractRequest,
    VoiceTTSRequest,
)

ensure_ai_on_path()

from src.government.guidance import OFFICIAL_PORTAL_DIRECTORIES, GovernmentGuidanceService
from src.matching.hybrid_matcher import HybridJobMatcher
from src.matching.ml_ranker import MLJobRanker
from src.preprocessing.schemas import CandidateProfile
from src.skills.normalizer import normalize_skills_list
from src.voice.profile_extractor import (
    extract_candidate_from_transcript,
    extract_vacancy_from_transcript,
)


def _get_models_dir() -> Path:
    return get_models_dir()


def _load_matcher() -> tuple[Any, str]:
    """Load improved ML ranker (TF-IDF fast default; optional MiniLM via GRAMJOB_USE_MINILM=1)."""
    use_minilm = os.environ.get("GRAMJOB_USE_MINILM", "0").strip() == "1"
    models_dir = _get_models_dir()
    candidate_path = (
        models_dir / "gramjob_ml_ranker_improved_minilm.joblib"
        if use_minilm
        else models_dir / "gramjob_ml_ranker_improved_tfidf.joblib"
    )
    if candidate_path.exists():
        ranker = MLJobRanker.load(candidate_path, use_sentence_transformer=use_minilm)
        mode = f"{candidate_path.stem} ({'minilm' if use_minilm else 'tfidf'})"
        return ranker, mode
    return HybridJobMatcher(use_sentence_transformer=use_minilm), f"hybrid_matcher ({'minilm' if use_minilm else 'tfidf'})"


def _current_user_optional(authorization: str | None = Header(default=None)) -> dict[str, Any] | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    token = parts[1].strip() if len(parts) == 2 and parts[0].lower() == "bearer" else authorization.strip()
    return verify_access_token(token)


def create_app(db: GramJobDatabase | None = None) -> FastAPI:
    """App factory (also supports injecting an isolated test SQLite DB)."""
    database = db or GramJobDatabase()
    matcher, matcher_mode = _load_matcher()
    gov_service = GovernmentGuidanceService()

    # Lazy voice singletons (loaded only if voice endpoints are called)
    voice_state: dict[str, Any] = {"tts": None, "stt": None}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield

    app = FastAPI(
        title="GramJob AI Backend",
        version="1.0.0",
        description="Oracle-ready FastAPI backend connecting GramJob frontend, AI job matching, Government guidance, and Multilingual Voice AI.",
        lifespan=lifespan,
    )

    cors_env = os.environ.get(
        "GRAMJOB_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
    )
    origins = [o.strip() for o in cors_env.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.db = database
    app.state.matcher = matcher

    # ---------- Health ----------

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        stats = database.get_stats()
        return {
            "status": "ok",
            "db_backend": database.backend,
            "matcher_mode": matcher_mode,
            "counts": stats,
        }

    # ---------- Auth & Registration ----------

    @app.post("/api/auth/login")
    def login(payload: LoginRequest) -> dict[str, Any]:
        user = database.authenticate_user(payload.role, payload.mobile, payload.password)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid mobile number, password, or role.")
        token = create_access_token({"sub": user["id"], "role": user["role"], "mobile": user["mobile"]})
        return {"ok": True, "token": token, "user": user}

    @app.post("/api/auth/otp/send")
    def send_otp(payload: OtpSendRequest) -> dict[str, Any]:
        digits = "".join(ch for ch in payload.mobile if ch.isdigit())
        if len(digits) < 10:
            raise HTTPException(status_code=400, detail="Please enter a valid 10-digit mobile number.")
        otp_code, expires_in = database.create_otp_code(digits[-10:], role=payload.role)
        show_dev = os.environ.get("GRAMJOB_SHOW_DEV_OTP", "1").strip() == "1"
        resp: dict[str, Any] = {
            "ok": True,
            "mobile": digits[-10:],
            "role": payload.role,
            "expires_in_seconds": expires_in,
            "message": "OTP sent successfully." if not show_dev else "OTP generated (local dev mode).",
        }
        if show_dev:
            resp["dev_otp"] = otp_code
        return resp

    @app.post("/api/auth/otp/verify")
    def verify_otp(payload: OtpVerifyRequest) -> dict[str, Any]:
        ok, msg, user, is_new_user = database.verify_otp_and_login(
            payload.mobile,
            payload.otp,
            role=payload.role,
        )
        if not ok or not user:
            raise HTTPException(status_code=401, detail=msg)
        token = create_access_token({"sub": user["id"], "role": user["role"], "mobile": user["mobile"]})
        return {"ok": True, "token": token, "user": user, "is_new_user": is_new_user}

    @app.post("/api/auth/register/jobseeker")
    def register_jobseeker(payload: JobSeekerRegisterRequest) -> dict[str, Any]:
        user = database.register_jobseeker(payload.model_dump())
        token = create_access_token({"sub": user["id"], "role": user["role"], "mobile": user["mobile"]})
        return {"ok": True, "token": token, "user": user}

    @app.post("/api/auth/register/employer")
    def register_employer(payload: EmployerRegisterRequest) -> dict[str, Any]:
        user = database.register_employer(payload.model_dump())
        token = create_access_token({"sub": user["id"], "role": user["role"], "mobile": user["mobile"]})
        return {"ok": True, "token": token, "user": user}

    # ---------- Candidates ----------

    @app.post("/api/candidates")
    def create_or_update_candidate(profile: CandidateProfile) -> dict[str, Any]:
        saved = database.upsert_candidate(profile)
        return {"ok": True, "candidate": saved.model_dump()}

    @app.get("/api/candidates")
    def list_candidates() -> dict[str, Any]:
        cands = database.list_candidates()
        return {"candidates": [c.model_dump() for c in cands], "count": len(cands)}

    @app.get("/api/candidates/{candidate_id}")
    def get_candidate(candidate_id: str) -> dict[str, Any]:
        cand = database.get_candidate(candidate_id)
        if not cand:
            raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
        return cand.model_dump()

    # ---------- Jobs & Applications ----------

    @app.get("/api/jobs")
    def list_jobs(employer_id: str | None = Query(default=None)) -> dict[str, Any]:
        jobs = database.list_jobs_for_frontend()
        if employer_id:
            emp_key = str(employer_id).strip()
            jobs = [
                j for j in jobs
                if str(j.get("employer_id") or j.get("employerId") or j.get("created_by") or "") == emp_key
            ]
        return {"jobs": jobs, "count": len(jobs)}

    @app.post("/api/jobs")
    def create_job(
        payload: JobCreateRequest,
        user: dict[str, Any] | None = Depends(_current_user_optional),
    ) -> dict[str, Any]:
        employer_id = user["sub"] if (user and user.get("role") == "employer") else None
        job_dict = database.create_job(payload.model_dump(), employer_id=employer_id)
        return {"ok": True, "job": job_dict, "job_id": job_dict["id"]}

    @app.post("/api/jobs/{job_id}/apply")
    def apply_job(
        job_id: str,
        payload: JobApplyRequest | None = None,
        user: dict[str, Any] | None = Depends(_current_user_optional),
    ) -> dict[str, Any]:
        job = database.get_job_vacancy(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
        candidate_id = (payload.candidate_id if payload and payload.candidate_id else None) or (
            user["sub"] if user else None
        )
        if not candidate_id:
            raise HTTPException(status_code=401, detail="Sign in as a job seeker or provide candidate_id.")
        if not database.get_candidate(candidate_id):
            raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")
        return database.apply_to_job(job_id, candidate_id)

    @app.get("/api/applications/me")
    def my_applications(user: dict[str, Any] | None = Depends(_current_user_optional)) -> dict[str, Any]:
        if not user:
            raise HTTPException(status_code=401, detail="Authentication required.")
        apps = database.list_applications_for_candidate(user["sub"])
        return {"applications": apps, "count": len(apps)}

    # ---------- AI Matching ----------

    @app.get("/api/matches/candidate/{candidate_id}")
    def match_jobs_for_candidate(
        candidate_id: str,
        top_k: int = Query(default=5, ge=1, le=20),
        radius_km: float = Query(default=10, gt=0),
        lat: float | None = Query(default=None),
        lng: float | None = Query(default=None),
        district: str | None = Query(default=None),
        state: str | None = Query(default=None),
        village: str | None = Query(default=None),
    ) -> dict[str, Any]:
        import math

        def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
            r = 6371.0
            dlat = math.radians(lat2 - lat1)
            dlon = math.radians(lon2 - lon1)
            a = (
                math.sin(dlat / 2) ** 2
                + math.cos(math.radians(lat1))
                * math.cos(math.radians(lat2))
                * math.sin(dlon / 2) ** 2
            )
            return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        district_coords: dict[str, tuple[float, float]] = {
            "chennai": (13.0827, 80.2707),
            "madurai": (9.9252, 78.1198),
            "coimbatore": (11.0168, 76.9558),
            "villupuram": (11.9401, 79.4861),
            "kannalam": (11.9401, 79.4861),
            "tiruppur": (11.1085, 77.3411),
            "salem": (11.6643, 78.1460),
            "tiruchirappalli": (10.7905, 78.7047),
            "trichy": (10.7905, 78.7047),
            "tirunelveli": (8.7139, 77.7567),
            "erode": (11.3410, 77.7172),
            "vellore": (12.9165, 79.1325),
            "kancheepuram": (12.8342, 79.7036),
            "kanchipuram": (12.8342, 79.7036),
            "chengalpattu": (12.6939, 79.9757),
            "tiruvallur": (13.1439, 79.9089),
            "thanjavur": (10.7870, 79.1378),
            "dindigul": (10.3673, 77.9803),
            "cuddalore": (11.7480, 79.7714),
            "melur": (10.0320, 78.3390),
            "bengaluru": (12.9716, 77.5946),
            "bangalore": (12.9716, 77.5946),
            "hyderabad": (17.3850, 78.4867),
            "mumbai": (19.0760, 72.8777),
            "delhi": (28.6139, 77.2090),
            "kolkata": (22.5726, 88.3639),
            "kochi": (9.9312, 76.2673),
            "visakhapatnam": (17.6868, 83.2185),
            "vijayawada": (16.5062, 80.6480),
            "tirupati": (13.6288, 79.4192),
            "guntur": (16.3067, 80.4365),
        }

        candidate = database.get_candidate(candidate_id)
        if not candidate:
            raise HTTPException(status_code=404, detail=f"Candidate '{candidate_id}' not found.")

        jobs = database.list_job_vacancies()

        # Determine active coordinates/district for strict radius filtering (without mutating DB)
        active_district = (district or "").strip().lower()
        user_lat, user_lng = lat, lng
        if (user_lat is None or user_lng is None) and active_district:
            fallback = district_coords.get(active_district)
            if fallback:
                user_lat, user_lng = fallback

        if (user_lat is not None and user_lng is not None) or active_district:
            filtered_jobs = []
            for j in jobs:
                j_lat = getattr(j, "lat", None) or getattr(j, "latitude", None)
                j_lng = getattr(j, "lng", None) or getattr(j, "longitude", None)
                j_district = str(getattr(j, "district", "") or "").strip().lower()
                j_village = str(getattr(j, "village", "") or getattr(j, "location", "") or "").strip().lower()

                if j_lat is None or j_lng is None:
                    coords = district_coords.get(j_district) or district_coords.get(j_village)
                    if coords:
                        j_lat, j_lng = coords

                if user_lat is not None and user_lng is not None and j_lat is not None and j_lng is not None:
                    dist_km = _haversine_km(user_lat, user_lng, float(j_lat), float(j_lng))
                    if dist_km <= radius_km:
                        filtered_jobs.append(j)
                elif active_district:
                    if active_district in j_district or active_district in j_village:
                        filtered_jobs.append(j)
            jobs = filtered_jobs

        if not jobs:
            return {
                "candidate_id": candidate_id,
                "status": "no_matches",
                "message": f"No matching jobs within {radius_km:g} km.",
                "matcher_mode": matcher_mode,
                "total_eligible_vacancies": 0,
                "filtered_below_threshold": 0,
                "recommendations": [],
            }

        resp = matcher.recommend_with_status(
            candidate,
            jobs,
            top_k=top_k,
            require_verified=True,
            exclude_expired=True,
        )
        job_lookup = {j["id"]: j for j in database.list_jobs_for_frontend()}
        enriched = []
        for rec in resp.recommendations:
            d = rec.model_dump()
            d["job"] = job_lookup.get(rec.job_id)
            enriched.append(d)
        return {
            "candidate_id": candidate_id,
            "status": resp.status,
            "message": resp.message,
            "matcher_mode": matcher_mode,
            "total_eligible_vacancies": resp.total_eligible_vacancies,
            "filtered_below_threshold": resp.filtered_below_threshold,
            "recommendations": enriched,
        }

    @app.get("/api/matches/job/{job_id}")
    def match_candidates_for_job(
        job_id: str,
        top_k: int = Query(default=5, ge=1, le=20),
    ) -> dict[str, Any]:
        job = database.get_job_vacancy(job_id)
        if not job:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
        candidates = database.list_candidates()
        scored = []
        for cand in candidates:
            resp = matcher.recommend_with_status(
                cand,
                [job],
                top_k=1,
                require_verified=False,
                exclude_expired=False,
            )
            if resp.recommendations:
                rec = resp.recommendations[0]
                d = rec.model_dump()
                d["candidate"] = cand.model_dump()
                scored.append(d)
        scored.sort(key=lambda r: r["matching_score"], reverse=True)
        return {
            "job_id": job_id,
            "status": "ok" if scored else "no_suitable_candidates_found",
            "total_candidates_evaluated": len(candidates),
            "recommendations": scored[:top_k],
        }

    # ---------- Admin Stats ----------

    @app.get("/api/admin/stats")
    def admin_stats() -> dict[str, Any]:
        stats = database.get_stats()
        stats["matcher_mode"] = matcher_mode
        return stats

    # ---------- Government Guidance (Separate Module) ----------

    @app.get("/api/government/portals")
    def government_portals() -> dict[str, Any]:
        return {
            "portals": list(OFFICIAL_PORTAL_DIRECTORIES),
            "feed_status": "no_verified_notifications_loaded",
            "note": "Government recruitment guidance is kept strictly separate from private-sector matching.",
        }

    # ---------- Multilingual Voice AI (Optional, Lazy-Loaded) ----------

    @app.post("/api/voice/extract-profile")
    def voice_extract_profile(payload: VoiceExtractRequest) -> dict[str, Any]:
        res = extract_candidate_from_transcript(payload.transcript, language=payload.language)
        return res.__dict__

    @app.post("/api/voice/extract-vacancy")
    def voice_extract_vacancy(payload: VoiceExtractRequest) -> dict[str, Any]:
        res = extract_vacancy_from_transcript(payload.transcript, language=payload.language)
        return res.__dict__

    @app.post("/api/voice/tts")
    def voice_tts(payload: VoiceTTSRequest) -> Response:
        try:
            if voice_state["tts"] is None:
                from src.voice.text_to_speech import GramJobTextToSpeech

                voice_state["tts"] = GramJobTextToSpeech()
            tts_res = voice_state["tts"].synthesize(
                payload.text,
                language=payload.language,
                speaking_speed=payload.speaking_speed,
            )
            return Response(content=tts_res.wav_bytes, media_type="audio/wav")
        except FileNotFoundError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/voice/stt")
    def voice_stt(payload: dict[str, Any]) -> dict[str, Any]:
        consent = bool(payload.get("consent_granted", False))
        audio_b64 = payload.get("audio_base64")
        if not audio_b64:
            raise HTTPException(status_code=400, detail="audio_base64 is required.")
        try:
            audio_bytes = base64.b64decode(audio_b64)
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Invalid base64 audio payload.") from exc

        if voice_state["stt"] is None:
            from src.voice.speech_to_text import GramJobSpeechToText

            voice_state["stt"] = GramJobSpeechToText()
        res = voice_state["stt"].transcribe(
            audio_bytes,
            language_hint=payload.get("language_hint"),
            consent_granted=consent,
        )
        return {
            "status": res.status,
            "text": res.text,
            "detected_language_code": res.detected_language_code,
            "detected_language_name": res.detected_language_name,
            "confidence_score": res.confidence_score,
            "needs_repeat": res.needs_repeat,
            "clarification_prompt": res.clarification_prompt,
            "model_name": res.model_name,
        }

    return app


app = create_app()
