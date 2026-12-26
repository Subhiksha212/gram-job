"""Modular database repository supporting Oracle Database (`python-oracledb`) and SQLite fallback.

To connect to Oracle Database, set:
    GRAMJOB_DB_BACKEND=oracle
    ORACLE_USER=<username>
    ORACLE_PASSWORD=<password>
    ORACLE_DSN=<host:port/service_name>

When unset (local development & automated tests), defaults cleanly to SQLite with the exact same schema.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from typing import Any

from app.auth_utils import hash_password, verify_password
from app.config import ensure_ai_on_path, get_default_sqlite_path

ensure_ai_on_path()

from src.preprocessing.schemas import CandidateProfile, JobVacancy
from src.skills.normalizer import infer_categories_from_skills, normalize_skills_list

# Map frontend education/experience codes to backend CandidateProfile values
_EDU_MAP: dict[str, str] = {
    "none": "none",
    "no_formal": "none",
    "primary": "primary",
    "8th": "middle_or_high_school",
    "secondary": "middle_or_high_school",
    "10th": "middle_or_high_school",
    "12th": "higher_secondary",
    "higher_secondary": "higher_secondary",
    "iti": "iti_diploma",
    "diploma": "iti_diploma",
    "graduate": "graduate",
    "undergraduate": "graduate",
    "postgraduate": "postgraduate",
    "other": "none",
}

_EXP_MAP: dict[str, float] = {
    "fresher": 0.0,
    "less1": 0.5,
    "1to2": 1.5,
    "1to3": 2.0,
    "3to5": 4.0,
    "5to10": 7.5,
    "5plus": 6.0,
    "10plus": 12.0,
}

_TRAVEL_KM_MAP: dict[str, float] = {
    "within_village": 3.0,
    "within_5_km": 5.0,
    "within_10_km": 10.0,
    "within_25_km": 25.0,
    "within_50_km": 50.0,
    "within_district": 60.0,
    "within_state": 300.0,
    "anywhere_india": 1500.0,
}

_TRAVEL_MOBILITY_MAP: dict[str, str] = {
    "within_village": "local_only",
    "within_5_km": "local_only",
    "within_10_km": "nearby_towns",
    "within_25_km": "nearby_towns",
    "within_50_km": "nearby_towns",
    "within_district": "district_wide",
    "within_state": "relocate_within_state",
    "anywhere_india": "relocate_any_state",
}

_STATE_NAME_BY_ID: dict[str, str] = {
    "TN": "Tamil Nadu",
    "KA": "Karnataka",
    "KL": "Kerala",
    "AP": "Andhra Pradesh",
    "TS": "Telangana",
    "MH": "Maharashtra",
    "GJ": "Gujarat",
    "WB": "West Bengal",
    "UP": "Uttar Pradesh",
    "PB": "Punjab",
    "DL": "Delhi",
    "RJ": "Rajasthan",
}

_DISTRICT_NAME_BY_ID: dict[str, str] = {
    "tn-cbe": "Coimbatore",
    "tn-mdu": "Madurai",
    "tn-chn": "Chennai",
    "tn-vpm": "Villupuram",
    "tn-tpr": "Tiruppur",
    "tn-slm": "Salem",
    "tn-try": "Tiruchirappalli",
}

_SKILL_KEY_TO_LABEL: dict[str, str] = {
    "driving": "driving",
    "farming": "farming",
    "cooking": "cooking",
    "tailoring": "tailoring",
    "mason": "mason",
    "construction": "brickwork",
    "plumbing": "plumbing",
    "electrical": "electrical",
    "cleaning": "housekeeping",
    "shop": "shop sales",
    "delivery": "delivery",
    "factory": "packaging",
    "computer": "data entry",
    "healthcare": "patient care",
}

_LANG_NAME_BY_CODE: dict[str, str] = {
    "ta": "Tamil",
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
}


def _to_json(val: Any) -> str:
    return json.dumps(val, ensure_ascii=False)


def _from_json(val: Any, default: Any) -> Any:
    if val is None:
        return default
    if isinstance(val, (list, dict)):
        return val
    text = val.read() if hasattr(val, "read") else str(val)
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _default_sqlite_path() -> Path:
    return get_default_sqlite_path()


class GramJobDatabase:
    """Unified repository for Oracle Database (`oracledb`) and SQLite local dev fallback."""

    def __init__(self, backend: str | None = None, sqlite_path: str | Path | None = None) -> None:
        requested = (backend or os.environ.get("GRAMJOB_DB_BACKEND") or "sqlite").strip().lower()
        if requested not in {"sqlite", "oracle"}:
            raise ValueError(f"Unsupported GRAMJOB_DB_BACKEND '{requested}'. Use 'oracle' or 'sqlite'.")
        self.backend = requested
        self.sqlite_path = Path(sqlite_path or os.environ.get("GRAMJOB_SQLITE_PATH") or _default_sqlite_path())
        self._lock = threading.Lock()
        self._oracle_pool: Any = None

        if self.backend == "oracle":
            self._init_oracle()
        else:
            self._init_sqlite()

        self.seed_defaults_if_empty()

    # ---------- Oracle ----------

    def _init_oracle(self) -> None:
        try:
            import oracledb  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Oracle backend selected, but 'oracledb' is not installed. Run: pip install oracledb"
            ) from exc

        user = os.environ.get("ORACLE_USER")
        password = os.environ.get("ORACLE_PASSWORD")
        dsn = os.environ.get("ORACLE_DSN")
        if not (user and password and dsn):
            raise RuntimeError(
                "Missing Oracle credentials. Set ORACLE_USER, ORACLE_PASSWORD, and ORACLE_DSN."
            )

        self._oracle_pool = oracledb.create_pool(
            user=user,
            password=password,
            dsn=dsn,
            min=int(os.environ.get("ORACLE_POOL_MIN", "1")),
            max=int(os.environ.get("ORACLE_POOL_MAX", "4")),
            increment=1,
        )

    def _ph(self, index: int) -> str:
        return f":{index}" if self.backend == "oracle" else "?"

    def _get_conn(self) -> Any:
        if self.backend == "oracle":
            return self._oracle_pool.acquire()
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.sqlite_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _release_conn(self, conn: Any) -> None:
        if self.backend == "oracle":
            self._oracle_pool.release(conn)
        else:
            conn.close()

    def _execute(self, sql: str, params: tuple[Any, ...] = (), *, fetch: str | None = None) -> Any:
        if self.backend == "oracle":
            # Convert `?` placeholders to positional Oracle `:1, :2, ...`
            idx = 0
            out: list[str] = []
            for ch in sql:
                if ch == "?":
                    idx += 1
                    out.append(f":{idx}")
                else:
                    out.append(ch)
            sql = "".join(out)

        with self._lock:
            conn = self._get_conn()
            try:
                cur = conn.cursor()
                cur.execute(sql, params)
                if fetch == "one":
                    row = cur.fetchone()
                    if row is None:
                        return None
                    if self.backend == "oracle":
                        cols = [d[0].lower() for d in cur.description]
                        return dict(zip(cols, row))
                    return dict(row)
                if fetch == "all":
                    rows = cur.fetchall()
                    if self.backend == "oracle":
                        cols = [d[0].lower() for d in cur.description]
                        return [dict(zip(cols, r)) for r in rows]
                    return [dict(r) for r in rows]
                conn.commit()
                return cur.rowcount
            finally:
                self._release_conn(conn)

    # ---------- SQLite DDL ----------

    def _init_sqlite(self) -> None:
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            conn = self._get_conn()
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS gj_users (
                        id TEXT PRIMARY KEY,
                        role TEXT NOT NULL CHECK (role IN ('jobseeker', 'employer', 'admin')),
                        mobile TEXT NOT NULL,
                        password_hash TEXT NOT NULL,
                        picture_pin_hash TEXT,
                        full_name TEXT,
                        company_name TEXT,
                        contact_person TEXT,
                        operator_id TEXT,
                        village TEXT,
                        state_id TEXT,
                        district_id TEXT,
                        profile_json TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE (mobile, role)
                    );

                    CREATE TABLE IF NOT EXISTS gj_candidates (
                        candidate_id TEXT PRIMARY KEY,
                        user_id TEXT,
                        education_level TEXT DEFAULT 'none' NOT NULL,
                        practical_skills_json TEXT DEFAULT '[]',
                        professional_skills_json TEXT DEFAULT '[]',
                        transferable_skills_json TEXT DEFAULT '[]',
                        canonical_skills_json TEXT DEFAULT '[]',
                        experience_years REAL DEFAULT 0,
                        previous_occupation TEXT,
                        preferred_categories_json TEXT DEFAULT '[]',
                        preferred_emp_types_json TEXT DEFAULT '[]',
                        expected_salary_monthly_inr REAL,
                        village TEXT,
                        district TEXT,
                        state TEXT,
                        pin_code TEXT,
                        preferred_working_distance_km REAL DEFAULT 15,
                        mobility_mode TEXT DEFAULT 'nearby_towns',
                        preferred_languages_json TEXT DEFAULT '["Tamil"]',
                        availability TEXT DEFAULT 'immediate',
                        willing_to_relocate INTEGER DEFAULT 0 NOT NULL,
                        needs_e_sevai_assistance INTEGER DEFAULT 0 NOT NULL,
                        prefers_voice INTEGER DEFAULT 0 NOT NULL,
                        needs_read_aloud INTEGER DEFAULT 0 NOT NULL,
                        preferred_alert_channel TEXT DEFAULT 'whatsapp',
                        data_origin TEXT DEFAULT 'application_user',
                        is_synthetic INTEGER DEFAULT 0 NOT NULL,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES gj_users(id) ON DELETE SET NULL
                    );

                    CREATE TABLE IF NOT EXISTS gj_jobs (
                        job_id TEXT PRIMARY KEY,
                        employer_id TEXT,
                        title TEXT NOT NULL,
                        description TEXT DEFAULT '',
                        responsibilities TEXT DEFAULT '',
                        category TEXT DEFAULT 'Office and administration',
                        required_skills_json TEXT DEFAULT '[]',
                        preferred_skills_json TEXT DEFAULT '[]',
                        canonical_skills_json TEXT DEFAULT '[]',
                        minimum_education TEXT DEFAULT 'none',
                        requires_formal_education INTEGER DEFAULT 0 NOT NULL,
                        required_experience_years REAL DEFAULT 0,
                        employer_name TEXT DEFAULT 'Local Employer',
                        employer_verified INTEGER DEFAULT 1 NOT NULL,
                        village_or_city TEXT,
                        district TEXT,
                        state TEXT,
                        pin_code TEXT,
                        remote_allowed INTEGER DEFAULT 0 NOT NULL,
                        salary_monthly_inr REAL,
                        daily_wage_inr REAL,
                        employment_type TEXT DEFAULT 'full_time',
                        working_hours TEXT,
                        num_vacancies INTEGER DEFAULT 1 NOT NULL,
                        preferred_languages_json TEXT DEFAULT '["Tamil","English"]',
                        application_deadline TEXT,
                        posted_via_voice INTEGER DEFAULT 0 NOT NULL,
                        lat REAL,
                        lng REAL,
                        localized_json TEXT,
                        data_origin TEXT DEFAULT 'application_employer',
                        is_synthetic INTEGER DEFAULT 0 NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (employer_id) REFERENCES gj_users(id) ON DELETE SET NULL
                    );

                    CREATE TABLE IF NOT EXISTS gj_applications (
                        id TEXT PRIMARY KEY,
                        job_id TEXT NOT NULL,
                        candidate_id TEXT NOT NULL,
                        status TEXT DEFAULT 'submitted' NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE (job_id, candidate_id),
                        FOREIGN KEY (job_id) REFERENCES gj_jobs(job_id) ON DELETE CASCADE,
                        FOREIGN KEY (candidate_id) REFERENCES gj_candidates(candidate_id) ON DELETE CASCADE
                    );

                    CREATE TABLE IF NOT EXISTS gj_otp_codes (
                        id TEXT PRIMARY KEY,
                        mobile TEXT NOT NULL,
                        role TEXT DEFAULT 'jobseeker' NOT NULL,
                        otp_hash TEXT NOT NULL,
                        expires_at INTEGER NOT NULL,
                        attempts INTEGER DEFAULT 0 NOT NULL,
                        used INTEGER DEFAULT 0 NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
                conn.commit()
                # Safe SQLite migration for existing DBs created before picture_pin_hash existed
                cols = {r[1] for r in conn.execute("PRAGMA table_info(gj_users)").fetchall()}
                if "picture_pin_hash" not in cols:
                    conn.execute("ALTER TABLE gj_users ADD COLUMN picture_pin_hash TEXT;")
                    conn.commit()
            finally:
                self._release_conn(conn)

    # ---------- Seeding ----------

    def seed_defaults_if_empty(self) -> None:
        """Seed demo accounts (matching frontend users.js) and starter jobs once when empty."""
        user_count = self._execute("SELECT COUNT(*) AS cnt FROM gj_users", fetch="one")
        if user_count and int(list(user_count.values())[0]) == 0:
            demo_pw = hash_password("1234")
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, full_name, village, state_id, district_id, profile_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "user-seeker-1",
                    "jobseeker",
                    "9876543210",
                    demo_pw,
                    "Kumar R",
                    "Perur",
                    "TN",
                    "tn-cbe",
                    _to_json({"education": "10th", "experience": "1to3", "skills": ["driving", "farming"], "preferredLanguage": "ta"}),
                ),
            )
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, company_name, contact_person, village, state_id, district_id, profile_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "user-employer-1",
                    "employer",
                    "9876543211",
                    demo_pw,
                    "Kaveri Farm Services",
                    "Selvam M",
                    "Melur",
                    "TN",
                    "tn-mdu",
                    _to_json({}),
                ),
            )
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, full_name, operator_id, state_id, district_id, profile_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    "user-admin-1",
                    "admin",
                    "9876543212",
                    demo_pw,
                    "Meenakshi S",
                    "TN-CBE-104",
                    "TN",
                    "tn-cbe",
                    _to_json({}),
                ),
            )
            self.upsert_candidate(
                CandidateProfile(
                    candidate_id="user-seeker-1",
                    education_level="middle_or_high_school",
                    practical_skills=["driving", "farming"],
                    canonical_skills=normalize_skills_list(["driving", "farming"]),
                    experience_years=2.0,
                    preferred_job_categories=["Driving and delivery", "Agriculture and farming"],
                    preferred_employment_types=["full_time", "daily_wage"],
                    village="Perur",
                    district="Coimbatore",
                    state="Tamil Nadu",
                    preferred_languages=["Tamil"],
                    data_origin="demo_seed",
                    is_synthetic=True,
                ),
                user_id="user-seeker-1",
            )

        job_count = self._execute("SELECT COUNT(*) AS cnt FROM gj_jobs", fetch="one")
        if job_count and int(list(job_count.values())[0]) == 0:
            starter_jobs = [
                {
                    "job_id": "job-1",
                    "employer_id": "user-employer-1",
                    "title": "Tractor Driver",
                    "description": "Drive the farm tractor to plough fields and carry crops to nearby village markets.",
                    "category": "Agriculture and farming",
                    "required_skills": ["tractor operator", "driving", "farming"],
                    "employer_name": "Kaveri Farm Services",
                    "village_or_city": "Melur",
                    "district": "Madurai",
                    "state": "Tamil Nadu",
                    "salary_monthly_inr": 15000.0,
                    "employment_type": "full_time",
                    "working_hours": "7:00 AM - 4:00 PM",
                    "lat": 10.03,
                    "lng": 78.34,
                },
                {
                    "job_id": "job-2",
                    "employer_id": "user-employer-1",
                    "title": "Tailoring & Stitching Operator",
                    "description": "Operate sewing machine for cotton garments in local unit.",
                    "category": "Tailoring and handicrafts",
                    "required_skills": ["tailoring", "stitching", "sewing machine"],
                    "employer_name": "Kongu Garments",
                    "village_or_city": "Tiruppur",
                    "district": "Tiruppur",
                    "state": "Tamil Nadu",
                    "salary_monthly_inr": 14500.0,
                    "employment_type": "full_time",
                    "working_hours": "9:00 AM - 6:00 PM",
                    "lat": 11.1085,
                    "lng": 77.3411,
                },
                {
                    "job_id": "job-3",
                    "employer_id": "user-employer-1",
                    "title": "Hotel Cook & Kitchen Helper",
                    "description": "Prepare meals and assist with catering kitchen work.",
                    "category": "Hotel and catering",
                    "required_skills": ["cook", "kitchen helper", "catering"],
                    "employer_name": "Annapoorna Mess",
                    "village_or_city": "Coimbatore",
                    "district": "Coimbatore",
                    "state": "Tamil Nadu",
                    "daily_wage_inr": 700.0,
                    "employment_type": "daily_wage",
                    "working_hours": "7:00 AM - 4:00 PM",
                    "lat": 11.0168,
                    "lng": 76.9558,
                },
                {
                    "job_id": "job-4",
                    "employer_id": "user-employer-1",
                    "title": "Building Mason & Brickwork Worker",
                    "description": "Residential brickwork, plastering, and site work with daily payment.",
                    "category": "Construction and daily-wage work",
                    "required_skills": ["mason", "brickwork", "site cleaning"],
                    "employer_name": "Sri Murugan Builders",
                    "village_or_city": "Villupuram",
                    "district": "Villupuram",
                    "state": "Tamil Nadu",
                    "daily_wage_inr": 800.0,
                    "employment_type": "daily_wage",
                    "working_hours": "8:00 AM - 5:00 PM",
                    "lat": 11.9401,
                    "lng": 79.4861,
                },
                {
                    "job_id": "job-5",
                    "employer_id": "user-employer-1",
                    "title": "Local Delivery Rider",
                    "description": "Deliver groceries and parcels across town on two-wheeler.",
                    "category": "Driving and delivery",
                    "required_skills": ["driving", "delivery", "two wheeler"],
                    "employer_name": "Nellai Express",
                    "village_or_city": "Coimbatore",
                    "district": "Coimbatore",
                    "state": "Tamil Nadu",
                    "salary_monthly_inr": 16000.0,
                    "employment_type": "part_time",
                    "working_hours": "4:00 PM - 9:00 PM",
                    "lat": 10.976,
                    "lng": 76.908,
                },
            ]
            for j in starter_jobs:
                self.create_job(j, data_origin="demo_seed", is_synthetic=True)

    # ---------- User & Auth methods ----------

    def _row_to_safe_user(self, row: dict[str, Any]) -> dict[str, Any]:
        extra = _from_json(row.get("profile_json"), {})
        user: dict[str, Any] = {
            "id": row["id"],
            "role": row["role"],
            "mobile": row["mobile"],
            "village": row.get("village") or "",
            "stateId": row.get("state_id") or "",
            "districtId": row.get("district_id") or "",
        }
        if row.get("full_name"):
            user["fullName"] = row["full_name"]
        if row.get("company_name"):
            user["companyName"] = row["company_name"]
        if row.get("contact_person"):
            user["contactPerson"] = row["contact_person"]
        if row.get("operator_id"):
            user["operatorId"] = row["operator_id"]
        if isinstance(extra, dict):
            for k, v in extra.items():
                user.setdefault(k, v)
        return user

    def _credentials_match(self, row: dict[str, Any], secret: str) -> bool:
        if verify_password(secret, row["password_hash"]):
            return True
        pic_hash = row.get("picture_pin_hash")
        if pic_hash and verify_password(secret, pic_hash):
            return True
        return False

    def authenticate_user(self, role: str | None, mobile: str, password: str) -> dict[str, Any] | None:
        clean_mobile = str(mobile).strip()
        if role:
            row = self._execute(
                "SELECT * FROM gj_users WHERE role = ? AND mobile = ?",
                (role, clean_mobile),
                fetch="one",
            )
            if not row or not self._credentials_match(row, password):
                return None
            return self._row_to_safe_user(row)

        rows = self._execute(
            "SELECT * FROM gj_users WHERE mobile = ? ORDER BY created_at DESC",
            (clean_mobile,),
            fetch="all",
        )
        for row in rows:
            if self._credentials_match(row, password):
                return self._row_to_safe_user(row)
        return None

    def register_jobseeker(self, payload: dict[str, Any]) -> dict[str, Any]:
        mobile = str(payload["mobile"]).strip()
        existing = self._execute(
            "SELECT id FROM gj_users WHERE role = 'jobseeker' AND mobile = ?",
            (mobile,),
            fetch="one",
        )
        user_id = existing["id"] if existing else f"user-seeker-{int(time.time() * 1000)}"
        pw_hash = hash_password(payload["password"])
        raw_pic_pin = str(payload.get("picturePin") or "").strip()
        pic_pin_hash = hash_password(raw_pic_pin) if raw_pic_pin else None
        extra = {
            "age": int(payload.get("age", 18)),
            "dateOfBirth": str(payload.get("dateOfBirth", "")).strip(),
            "gender": str(payload.get("gender", "")).strip(),  # stored only; NEVER sent to AI ranker
            "pincode": str(payload.get("pincode", "")).strip(),
            "travelDistance": str(payload.get("travelDistance", "within_25_km")).strip(),
            "education": payload.get("education", "none"),
            "skills": payload.get("skills", []),
            "otherSkill": str(payload.get("otherSkill", "")).strip(),
            "hasExperience": bool(payload.get("hasExperience", False)),
            "previousWork": str(payload.get("previousWork", "")).strip(),
            "experience": payload.get("experience", "fresher"),
            "certificates": str(payload.get("certificates", "")).strip(),
            "preferredCategories": payload.get("preferredCategories", []),
            "expectedSalary": payload.get("expectedSalary"),
            "payBasis": str(payload.get("payBasis", "monthly")).strip(),
            "jobPreferences": payload.get("jobPreferences", []),
            "otherPreference": str(payload.get("otherPreference", "")).strip(),
            "startWhen": str(payload.get("startWhen", "immediately")).strip(),
            "relocate": str(payload.get("relocate", "no")).strip(),
            "crossDistrictOrState": str(payload.get("crossDistrictOrState", "no")).strip(),
            "preferredLanguage": payload.get("preferredLanguage", "en"),
            "jobInfoLanguage": str(payload.get("jobInfoLanguage", "")).strip() or payload.get("preferredLanguage", "en"),
            "prefersVoice": bool(payload.get("prefersVoice", False)),
            "wantsReadAloud": bool(payload.get("wantsReadAloud", False)),
            "notificationChannels": payload.get("notificationChannels", []),
            "notificationConsent": bool(payload.get("notificationConsent", False)),
            "notificationConsentAt": str(payload.get("notificationConsentAt", "")).strip(),
            "byOperator": bool(payload.get("byOperator", False)),
            "operatorId": str(payload.get("operatorId", "")).strip(),
        }
        if existing:
            self._execute(
                """UPDATE gj_users SET password_hash = ?, picture_pin_hash = ?, full_name = ?, village = ?, state_id = ?,
                   district_id = ?, operator_id = ?, profile_json = ? WHERE id = ?""",
                (
                    pw_hash,
                    pic_pin_hash,
                    payload["fullName"].strip(),
                    payload.get("village", "").strip(),
                    payload.get("stateId", "TN"),
                    payload.get("districtId", ""),
                    extra["operatorId"],
                    _to_json(extra),
                    user_id,
                ),
            )
        else:
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, picture_pin_hash, full_name, village, state_id, district_id, operator_id, profile_json)
                   VALUES (?, 'jobseeker', ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    mobile,
                    pw_hash,
                    pic_pin_hash,
                    payload["fullName"].strip(),
                    payload.get("village", "").strip(),
                    payload.get("stateId", "TN"),
                    payload.get("districtId", ""),
                    extra["operatorId"],
                    _to_json(extra),
                ),
            )

        # Build aligned CandidateProfile for AI Matching
        raw_skills = [_SKILL_KEY_TO_LABEL.get(s, s) for s in extra["skills"] if s != "other"]
        if extra["otherSkill"]:
            raw_skills.append(extra["otherSkill"])
        canon_skills = normalize_skills_list(raw_skills)
        inferred_cats = infer_categories_from_skills(canon_skills)
        categories = list(dict.fromkeys([*(extra["preferredCategories"] or []), *inferred_cats]))
        state_name = _STATE_NAME_BY_ID.get(payload.get("stateId", ""), payload.get("stateId"))
        district_name = _DISTRICT_NAME_BY_ID.get(payload.get("districtId", ""), payload.get("districtId") or None)
        lang_name = _LANG_NAME_BY_CODE.get(extra["jobInfoLanguage"], _LANG_NAME_BY_CODE.get(extra["preferredLanguage"], "English"))
        expected_monthly = None
        if extra["expectedSalary"] is not None:
            try:
                sal = float(extra["expectedSalary"])
                expected_monthly = sal * 26.0 if extra["payBasis"] == "daily" else sal
            except (TypeError, ValueError):
                expected_monthly = None
        travel_key = extra["travelDistance"] or "within_25_km"
        willing_relocate = extra["relocate"] == "yes" or extra["crossDistrictOrState"] == "yes"

        profile = CandidateProfile(
            candidate_id=user_id,
            education_level=_EDU_MAP.get(extra["education"], "none"),  # type: ignore[arg-type]
            practical_skills=raw_skills,
            canonical_skills=canon_skills,
            experience_years=_EXP_MAP.get(extra["experience"], 0.0),
            previous_occupation=extra["previousWork"] or None,
            preferred_job_categories=categories,
            preferred_employment_types=extra["jobPreferences"] or ["full_time", "daily_wage"],
            expected_salary_monthly_inr=expected_monthly,
            village=payload.get("village", "").strip() or None,
            district=district_name,
            state=state_name or None,
            pin_code=extra["pincode"] or None,
            preferred_working_distance_km=_TRAVEL_KM_MAP.get(travel_key, 25.0),
            mobility_mode=_TRAVEL_MOBILITY_MAP.get(travel_key, "nearby_towns"),  # type: ignore[arg-type]
            preferred_languages=[lang_name],
            availability=extra["startWhen"] or "immediate",
            willing_to_relocate=willing_relocate,
            needs_e_sevai_assistance=extra["byOperator"],
            prefers_voice=extra["prefersVoice"],
            needs_read_aloud=extra["wantsReadAloud"],
            preferred_alert_channel=(extra["notificationChannels"][0] if extra["notificationChannels"] else "sms"),
            data_origin="application_user",
            is_synthetic=False,
        )
        self.upsert_candidate(profile, user_id=user_id)
        row = self._execute("SELECT * FROM gj_users WHERE id = ?", (user_id,), fetch="one")
        return self._row_to_safe_user(row)

    def register_employer(self, payload: dict[str, Any]) -> dict[str, Any]:
        mobile = str(payload["mobile"]).strip()
        existing = self._execute(
            "SELECT id FROM gj_users WHERE role = 'employer' AND mobile = ?",
            (mobile,),
            fetch="one",
        )
        user_id = existing["id"] if existing else f"user-employer-{int(time.time() * 1000)}"
        pw_hash = hash_password(payload["password"])
        raw_pic_pin = str(payload.get("picturePin") or "").strip()
        pic_pin_hash = hash_password(raw_pic_pin) if raw_pic_pin else None
        extra = {
            "businessCategory": str(payload.get("businessCategory", "")).strip(),
            "pincode": str(payload.get("pincode", "")).strip(),
            "workerTypes": str(payload.get("workerTypes", "")).strip(),
            "requiredSkills": payload.get("requiredSkills", []),
            "workerCount": payload.get("workerCount"),
            "offeredWage": str(payload.get("offeredWage", "")).strip(),
            "employmentTypes": payload.get("employmentTypes", []),
            "workingHours": str(payload.get("workingHours", "")).strip(),
            "hiringTimeline": str(payload.get("hiringTimeline", "")).strip(),
            "requiredLanguages": payload.get("requiredLanguages", []),
            "prefersVoicePosting": bool(payload.get("prefersVoicePosting", False)),
            "autoRecommendCandidates": bool(payload.get("autoRecommendCandidates", True)),
            "verificationNote": str(payload.get("verificationNote", "")).strip(),
            "employerVerified": False,  # Always pending until verification completes
            "verificationStatus": "pending_verification",
        }
        if existing:
            self._execute(
                """UPDATE gj_users SET password_hash = ?, picture_pin_hash = ?, company_name = ?, contact_person = ?,
                   village = ?, state_id = ?, district_id = ?, profile_json = ? WHERE id = ?""",
                (
                    pw_hash,
                    pic_pin_hash,
                    payload["companyName"].strip(),
                    payload["contactPerson"].strip(),
                    payload.get("village", "").strip(),
                    payload.get("stateId", "TN"),
                    payload.get("districtId", ""),
                    _to_json(extra),
                    user_id,
                ),
            )
        else:
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, picture_pin_hash, company_name, contact_person, village, state_id, district_id, profile_json)
                   VALUES (?, 'employer', ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    mobile,
                    pw_hash,
                    pic_pin_hash,
                    payload["companyName"].strip(),
                    payload["contactPerson"].strip(),
                    payload.get("village", "").strip(),
                    payload.get("stateId", "TN"),
                    payload.get("districtId", ""),
                    _to_json(extra),
                ),
            )
        row = self._execute("SELECT * FROM gj_users WHERE id = ?", (user_id,), fetch="one")
        return self._row_to_safe_user(row)

    # ---------- Candidates ----------

    def upsert_candidate(self, profile: CandidateProfile, user_id: str | None = None) -> CandidateProfile:
        canon = list(
            dict.fromkeys([
                *profile.canonical_skills,
                *normalize_skills_list([*profile.practical_skills, *profile.professional_skills, *profile.transferable_skills]),
            ])
        )
        existing = self._execute(
            "SELECT candidate_id FROM gj_candidates WHERE candidate_id = ?",
            (profile.candidate_id,),
            fetch="one",
        )
        params = (
            user_id,
            profile.education_level,
            _to_json(profile.practical_skills),
            _to_json(profile.professional_skills),
            _to_json(profile.transferable_skills),
            _to_json(canon),
            float(profile.experience_years),
            profile.previous_occupation,
            _to_json(profile.preferred_job_categories),
            _to_json(profile.preferred_employment_types),
            profile.expected_salary_monthly_inr,
            profile.village,
            profile.district,
            profile.state,
            profile.pin_code,
            profile.preferred_working_distance_km,
            profile.mobility_mode,
            _to_json(profile.preferred_languages),
            profile.availability,
            1 if profile.willing_to_relocate else 0,
            1 if profile.needs_e_sevai_assistance else 0,
            1 if profile.prefers_voice else 0,
            1 if profile.needs_read_aloud else 0,
            profile.preferred_alert_channel,
            profile.data_origin,
            1 if profile.is_synthetic else 0,
        )
        if existing:
            self._execute(
                """UPDATE gj_candidates SET user_id=?, education_level=?, practical_skills_json=?,
                   professional_skills_json=?, transferable_skills_json=?, canonical_skills_json=?,
                   experience_years=?, previous_occupation=?, preferred_categories_json=?,
                   preferred_emp_types_json=?, expected_salary_monthly_inr=?, village=?, district=?,
                   state=?, pin_code=?, preferred_working_distance_km=?, mobility_mode=?,
                   preferred_languages_json=?, availability=?, willing_to_relocate=?,
                   needs_e_sevai_assistance=?, prefers_voice=?, needs_read_aloud=?,
                   preferred_alert_channel=?, data_origin=?, is_synthetic=? WHERE candidate_id=?""",
                (*params, profile.candidate_id),
            )
        else:
            self._execute(
                """INSERT INTO gj_candidates (
                   candidate_id, user_id, education_level, practical_skills_json,
                   professional_skills_json, transferable_skills_json, canonical_skills_json,
                   experience_years, previous_occupation, preferred_categories_json,
                   preferred_emp_types_json, expected_salary_monthly_inr, village, district,
                   state, pin_code, preferred_working_distance_km, mobility_mode,
                   preferred_languages_json, availability, willing_to_relocate,
                   needs_e_sevai_assistance, prefers_voice, needs_read_aloud,
                   preferred_alert_channel, data_origin, is_synthetic)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (profile.candidate_id, *params),
            )
        return profile.model_copy(update={"canonical_skills": canon})

    def _row_to_candidate(self, row: dict[str, Any]) -> CandidateProfile:
        return CandidateProfile(
            candidate_id=row["candidate_id"],
            education_level=row.get("education_level") or "none",
            practical_skills=_from_json(row.get("practical_skills_json"), []),
            professional_skills=_from_json(row.get("professional_skills_json"), []),
            transferable_skills=_from_json(row.get("transferable_skills_json"), []),
            canonical_skills=_from_json(row.get("canonical_skills_json"), []),
            experience_years=float(row.get("experience_years") or 0.0),
            previous_occupation=row.get("previous_occupation"),
            preferred_job_categories=_from_json(row.get("preferred_categories_json"), []),
            preferred_employment_types=_from_json(row.get("preferred_emp_types_json"), []),
            expected_salary_monthly_inr=row.get("expected_salary_monthly_inr"),
            village=row.get("village"),
            district=row.get("district"),
            state=row.get("state"),
            pin_code=row.get("pin_code"),
            preferred_working_distance_km=row.get("preferred_working_distance_km"),
            mobility_mode=row.get("mobility_mode") or "nearby_towns",
            preferred_languages=_from_json(row.get("preferred_languages_json"), ["Tamil"]),
            availability=row.get("availability") or "immediate",
            willing_to_relocate=bool(row.get("willing_to_relocate")),
            needs_e_sevai_assistance=bool(row.get("needs_e_sevai_assistance")),
            prefers_voice=bool(row.get("prefers_voice")),
            needs_read_aloud=bool(row.get("needs_read_aloud")),
            preferred_alert_channel=row.get("preferred_alert_channel") or "whatsapp",
            data_origin=row.get("data_origin") or "application_user",
            is_synthetic=bool(row.get("is_synthetic")),
        )

    def get_candidate(self, candidate_id: str) -> CandidateProfile | None:
        row = self._execute(
            "SELECT * FROM gj_candidates WHERE candidate_id = ?",
            (candidate_id,),
            fetch="one",
        )
        return self._row_to_candidate(row) if row else None

    def list_candidates(self) -> list[CandidateProfile]:
        rows = self._execute("SELECT * FROM gj_candidates", fetch="all")
        return [self._row_to_candidate(r) for r in rows]

    # ---------- Jobs ----------

    def create_job(
        self,
        data: dict[str, Any],
        *,
        employer_id: str | None = None,
        data_origin: str = "application_employer",
        is_synthetic: bool = False,
    ) -> dict[str, Any]:
        job_id = data.get("job_id") or f"job-{int(time.time() * 1000)}"
        req_skills = data.get("required_skills") or []
        canon = normalize_skills_list([data["title"], data.get("description", ""), data.get("responsibilities", ""), *req_skills])
        loc_display = ", ".join(x for x in [data.get("village_or_city"), data.get("district") or data.get("state")] if x) or "Local Area"
        localized = data.get("localized") or {
            "title": {"en": data["title"]},
            "company": {"en": data.get("employer_name") or "Local Employer"},
            "location": {"en": loc_display},
            "skills": {"en": req_skills},
            "workTime": {"en": data.get("working_hours") or "9:00 AM - 5:00 PM"},
            "description": {"en": data.get("description") or ""},
        }
        self._execute(
            """INSERT INTO gj_jobs (
               job_id, employer_id, title, description, responsibilities, category,
               required_skills_json, preferred_skills_json, canonical_skills_json,
               minimum_education, requires_formal_education, required_experience_years,
               employer_name, employer_verified, village_or_city, district, state, pin_code,
               remote_allowed, salary_monthly_inr, daily_wage_inr, employment_type,
               working_hours, num_vacancies, preferred_languages_json, application_deadline,
               posted_via_voice, lat, lng, localized_json, data_origin, is_synthetic)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                job_id,
                employer_id or data.get("employer_id"),
                data["title"],
                data.get("description", ""),
                data.get("responsibilities", ""),
                data.get("category", "Office and administration"),
                _to_json(req_skills),
                _to_json(data.get("preferred_skills") or []),
                _to_json(canon),
                data.get("minimum_education", "none"),
                1 if data.get("requires_formal_education") else 0,
                float(data.get("required_experience_years") or 0.0),
                data.get("employer_name") or "Local Employer",
                1 if data.get("employer_verified", True) else 0,
                data.get("village_or_city"),
                data.get("district"),
                data.get("state"),
                data.get("pin_code"),
                1 if data.get("remote_allowed") else 0,
                data.get("salary_monthly_inr"),
                data.get("daily_wage_inr"),
                data.get("employment_type", "full_time"),
                data.get("working_hours"),
                int(data.get("num_vacancies") or 1),
                _to_json(data.get("preferred_languages") or ["Tamil", "English"]),
                data.get("application_deadline"),
                1 if data.get("posted_via_voice") else 0,
                data.get("lat"),
                data.get("lng"),
                _to_json(localized),
                data_origin,
                1 if is_synthetic else 0,
            ),
        )
        return self.get_job_api_dict(job_id)  # type: ignore[return-value]

    def _row_to_job_vacancy(self, row: dict[str, Any]) -> JobVacancy:
        return JobVacancy(
            job_id=row["job_id"],
            title=row["title"],
            description=row.get("description") or "",
            responsibilities=row.get("responsibilities") or "",
            category=row.get("category") or "Office and administration",
            required_skills=_from_json(row.get("required_skills_json"), []),
            preferred_skills=_from_json(row.get("preferred_skills_json"), []),
            canonical_required_skills=_from_json(row.get("canonical_skills_json"), []),
            minimum_education=row.get("minimum_education") or "none",
            requires_formal_education=bool(row.get("requires_formal_education")),
            required_experience_years=float(row.get("required_experience_years") or 0.0),
            employer_name=row.get("employer_name") or "Local Employer",
            employer_verified=bool(row.get("employer_verified")),
            village_or_city=row.get("village_or_city"),
            district=row.get("district"),
            state=row.get("state"),
            pin_code=row.get("pin_code"),
            remote_allowed=bool(row.get("remote_allowed")),
            salary_monthly_inr=row.get("salary_monthly_inr"),
            daily_wage_inr=row.get("daily_wage_inr"),
            employment_type=row.get("employment_type") or "full_time",
            working_hours=row.get("working_hours"),
            num_vacancies=int(row.get("num_vacancies") or 1),
            preferred_languages=_from_json(row.get("preferred_languages_json"), ["Tamil", "English"]),
            application_deadline=row.get("application_deadline"),
            posted_via_voice=bool(row.get("posted_via_voice")),
            data_origin=row.get("data_origin") or "application_employer",
            is_synthetic=bool(row.get("is_synthetic")),
        )

    def _row_to_frontend_job(self, row: dict[str, Any]) -> dict[str, Any]:
        loc = _from_json(row.get("localized_json"), {})
        salary_monthly = row.get("salary_monthly_inr")
        daily_wage = row.get("daily_wage_inr")
        display_salary = float(salary_monthly) if salary_monthly else (float(daily_wage) * 26.0 if daily_wage else 0.0)
        place = ", ".join(x for x in [row.get("village_or_city"), row.get("district") or row.get("state")] if x) or "Local Area"
        return {
            "id": row["job_id"],
            "job_id": row["job_id"],
            "employer_id": row.get("employer_id"),
            "lat": row.get("lat") if row.get("lat") is not None else 11.0168,
            "lng": row.get("lng") if row.get("lng") is not None else 76.9558,
            "salaryAmount": display_salary,
            "salary_monthly_inr": salary_monthly,
            "daily_wage_inr": daily_wage,
            "matchPercentage": 85,
            "category": row.get("category"),
            "employment_type": row.get("employment_type"),
            "num_vacancies": int(row.get("num_vacancies") or 1),
            "employer_verified": bool(row.get("employer_verified")),
            "title": loc.get("title") or {"en": row["title"]},
            "company": loc.get("company") or {"en": row.get("employer_name") or "Local Employer"},
            "location": loc.get("location") or {"en": place},
            "skills": loc.get("skills") or {"en": _from_json(row.get("required_skills_json"), [])},
            "workTime": loc.get("workTime") or {"en": row.get("working_hours") or "9:00 AM - 5:00 PM"},
            "description": loc.get("description") or {"en": row.get("description") or ""},
            "required_skills": _from_json(row.get("required_skills_json"), []),
            "village_or_city": row.get("village_or_city"),
            "district": row.get("district"),
            "state": row.get("state"),
        }

    def get_job_vacancy(self, job_id: str) -> JobVacancy | None:
        row = self._execute("SELECT * FROM gj_jobs WHERE job_id = ?", (job_id,), fetch="one")
        return self._row_to_job_vacancy(row) if row else None

    def get_job_api_dict(self, job_id: str) -> dict[str, Any] | None:
        row = self._execute("SELECT * FROM gj_jobs WHERE job_id = ?", (job_id,), fetch="one")
        return self._row_to_frontend_job(row) if row else None

    def list_job_vacancies(self) -> list[JobVacancy]:
        rows = self._execute("SELECT * FROM gj_jobs", fetch="all")
        return [self._row_to_job_vacancy(r) for r in rows]

    def list_jobs_for_frontend(self) -> list[dict[str, Any]]:
        rows = self._execute("SELECT * FROM gj_jobs ORDER BY job_id DESC", fetch="all")
        return [self._row_to_frontend_job(r) for r in rows]

    # ---------- Applications & Stats ----------

    def apply_to_job(self, job_id: str, candidate_id: str) -> dict[str, Any]:
        existing = self._execute(
            "SELECT id, status FROM gj_applications WHERE job_id = ? AND candidate_id = ?",
            (job_id, candidate_id),
            fetch="one",
        )
        if existing:
            return {"ok": True, "application_id": existing["id"], "status": existing["status"], "duplicate": True}
        app_id = f"app-{int(time.time() * 1000)}"
        self._execute(
            "INSERT INTO gj_applications (id, job_id, candidate_id, status) VALUES (?, ?, ?, 'submitted')",
            (app_id, job_id, candidate_id),
        )
        return {"ok": True, "application_id": app_id, "status": "submitted", "duplicate": False}

    def list_applications_for_candidate(self, candidate_id: str) -> list[dict[str, Any]]:
        return self._execute(
            "SELECT id, job_id, candidate_id, status, created_at FROM gj_applications WHERE candidate_id = ?",
            (candidate_id,),
            fetch="all",
        )

    def get_stats(self) -> dict[str, Any]:
        def _count(table: str) -> int:
            r = self._execute(f"SELECT COUNT(*) AS cnt FROM {table}", fetch="one")
            return int(list(r.values())[0]) if r else 0

        return {
            "db_backend": self.backend,
            "total_jobs": _count("gj_jobs"),
            "total_candidates": _count("gj_candidates"),
            "total_accounts": _count("gj_users"),
            "total_applications": _count("gj_applications"),
        }

    # ---------- Phone + OTP Authentication ----------

    def create_otp_code(self, mobile: str, role: str = "jobseeker", ttl_seconds: int = 300) -> tuple[str, int]:
        """Generate and store a hashed 6-digit OTP; invalidates previous unused OTPs for this mobile+role."""
        clean_mobile = "".join(ch for ch in str(mobile) if ch.isdigit())[-10:]
        otp_code = str(secrets.randbelow(900000) + 100000)
        expires_at = int(time.time()) + ttl_seconds
        otp_id = f"otp-{int(time.time() * 1000)}-{secrets.token_hex(4)}"

        self._execute(
            "UPDATE gj_otp_codes SET used = 1 WHERE mobile = ? AND role = ? AND used = 0",
            (clean_mobile, role),
        )
        self._execute(
            """INSERT INTO gj_otp_codes (id, mobile, role, otp_hash, expires_at, attempts, used)
               VALUES (?, ?, ?, ?, ?, 0, 0)""",
            (otp_id, clean_mobile, role, hash_password(otp_code), expires_at),
        )
        return otp_code, ttl_seconds

    def verify_otp_and_login(
        self,
        mobile: str,
        otp: str,
        role: str = "jobseeker",
    ) -> tuple[bool, str, dict[str, Any] | None, bool]:
        """Verify OTP, mark as used, and return (ok, error_or_msg, safe_user, is_new_user)."""
        clean_mobile = "".join(ch for ch in str(mobile) if ch.isdigit())[-10:]
        clean_otp = str(otp or "").strip()

        rows = self._execute(
            """SELECT id, otp_hash, expires_at, attempts, used
               FROM gj_otp_codes
               WHERE mobile = ? AND role = ? AND used = 0
               ORDER BY expires_at DESC""",
            (clean_mobile, role),
            fetch="all",
        )
        if not rows:
            return False, "No active OTP found for this phone number. Please request a new OTP.", None, False

        rec = rows[0]
        if int(rec["attempts"]) >= 5:
            self._execute("UPDATE gj_otp_codes SET used = 1 WHERE id = ?", (rec["id"],))
            return False, "Too many wrong attempts. Please request a new OTP.", None, False
        if int(rec["expires_at"]) < int(time.time()):
            self._execute("UPDATE gj_otp_codes SET used = 1 WHERE id = ?", (rec["id"],))
            return False, "OTP has expired. Please request a new OTP.", None, False

        if not verify_password(clean_otp, rec["otp_hash"]):
            self._execute(
                "UPDATE gj_otp_codes SET attempts = attempts + 1 WHERE id = ?",
                (rec["id"],),
            )
            return False, "Invalid OTP. Please check and try again.", None, False

        # Valid OTP: mark used immediately so it cannot be replayed
        self._execute("UPDATE gj_otp_codes SET used = 1 WHERE id = ?", (rec["id"],))

        # Look up existing user with same mobile + role
        existing = self._execute(
            "SELECT * FROM gj_users WHERE role = ? AND mobile = ?",
            (role, clean_mobile),
            fetch="one",
        )
        if existing:
            return True, "ok", self._row_to_safe_user(existing), False

        # First-time phone number -> auto-create lightweight account so user can enter Home screen
        new_id = f"user-{role}-{int(time.time() * 1000)}"
        random_pw_hash = hash_password(secrets.token_hex(16))
        default_name = f"User {clean_mobile[-4:]}"
        if role == "employer":
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, company_name, contact_person, state_id, profile_json)
                   VALUES (?, 'employer', ?, ?, ?, ?, 'TN', ?)""",
                (new_id, clean_mobile, random_pw_hash, default_name, default_name, _to_json({})),
            )
        elif role == "admin":
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, full_name, operator_id, state_id, profile_json)
                   VALUES (?, 'admin', ?, ?, ?, ?, 'TN', ?)""",
                (new_id, clean_mobile, random_pw_hash, default_name, f"OP-{clean_mobile[-4:]}", _to_json({})),
            )
        else:
            self._execute(
                """INSERT INTO gj_users (id, role, mobile, password_hash, full_name, state_id, profile_json)
                   VALUES (?, 'jobseeker', ?, ?, ?, 'TN', ?)""",
                (new_id, clean_mobile, random_pw_hash, default_name, _to_json({"preferredLanguage": "ta", "skills": []})),
            )
            self.upsert_candidate(
                CandidateProfile(
                    candidate_id=new_id,
                    education_level="none",
                    practical_skills=[],
                    preferred_languages=["Tamil"],
                    prefers_voice=True,
                    needs_read_aloud=True,
                    data_origin="otp_login_user",
                    is_synthetic=False,
                ),
                user_id=new_id,
            )

        created = self._execute("SELECT * FROM gj_users WHERE id = ?", (new_id,), fetch="one")
        return True, "ok", self._row_to_safe_user(created), True
