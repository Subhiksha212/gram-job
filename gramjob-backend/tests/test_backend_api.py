"""Integration tests for the standalone GramJob FastAPI backend (SQLite default + Oracle DDL)."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import GramJobDatabase
from app.main import create_app


def _build_test_client(tmp_path: Path) -> TestClient:
    db = GramJobDatabase(backend="sqlite", sqlite_path=tmp_path / "test_gramjob.db")
    app = create_app(db=db)
    return TestClient(app)


def test_oracle_ddl_schema_exists() -> None:
    ddl = BACKEND_ROOT / "app" / "oracle_schema.sql"
    assert ddl.exists()
    content = ddl.read_text(encoding="utf-8")
    for table in ("gj_users", "gj_candidates", "gj_jobs", "gj_applications"):
        assert f"CREATE TABLE {table}" in content


def test_health_and_demo_login(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"
    assert h.json()["db_backend"] == "sqlite"

    # Valid demo jobseeker login (with explicit role)
    ok_res = client.post("/api/auth/login", json={"role": "jobseeker", "mobile": "9876543210", "password": "1234"})
    assert ok_res.status_code == 200
    assert ok_res.json()["ok"] is True
    assert ok_res.json()["token"]
    assert ok_res.json()["user"]["fullName"] == "Kumar R"

    # Unified login (no role supplied) auto-detects registered role
    for mobile, expected_role in (
        ("9876543210", "jobseeker"),
        ("9876543211", "employer"),
        ("9876543212", "admin"),
    ):
        uni_res = client.post("/api/auth/login", json={"mobile": mobile, "password": "1234"})
        assert uni_res.status_code == 200
        assert uni_res.json()["user"]["role"] == expected_role

    # Invalid password rejected
    bad_res = client.post("/api/auth/login", json={"role": "jobseeker", "mobile": "9876543210", "password": "wrong"})
    assert bad_res.status_code == 401


def test_register_post_job_match_apply_and_stats(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    # Register job seeker
    js = client.post(
        "/api/auth/register/jobseeker",
        json={
            "fullName": "Selvi K",
            "age": 29,
            "village": "Villupuram",
            "stateId": "TN",
            "districtId": "tn-vpm",
            "mobile": "9000011111",
            "password": "secret",
            "picturePin": "1234",
            "education": "none",
            "skills": ["cooking"],
            "experience": "1to3",
            "jobPreferences": ["daily_wage"],
            "preferredLanguage": "ta",
            "byOperator": True,
            "operatorId": "TN-VPM-01",
        },
    )
    assert js.status_code == 200
    js_id = js.json()["user"]["id"]
    js_token = js.json()["token"]

    # Login works with EITHER numeric PIN/password OR 2-Picture PIN
    assert client.post("/api/auth/login", json={"mobile": "9000011111", "password": "secret"}).status_code == 200
    assert client.post("/api/auth/login", json={"mobile": "9000011111", "password": "1234"}).status_code == 200
    assert client.post("/api/auth/login", json={"mobile": "9000011111", "password": "9999"}).status_code == 401

    # Register employer & post matching job
    emp = client.post(
        "/api/auth/register/employer",
        json={
            "companyName": "Delta Hotel",
            "contactPerson": "Murugan",
            "mobile": "9000022222",
            "password": "secret",
            "village": "Villupuram",
            "stateId": "TN",
            "districtId": "tn-vpm",
        },
    )
    assert emp.status_code == 200
    emp_token = emp.json()["token"]

    job_res = client.post(
        "/api/jobs",
        headers={"Authorization": f"Bearer {emp_token}"},
        json={
            "title": "Hotel Kitchen Helper",
            "description": "Prepare meals and kitchen help daily.",
            "category": "Hotel and catering",
            "required_skills": ["cook", "kitchen helper"],
            "employer_name": "Delta Hotel",
            "employer_verified": True,
            "village_or_city": "Villupuram",
            "district": "Villupuram",
            "state": "Tamil Nadu",
            "daily_wage_inr": 700,
            "employment_type": "daily_wage",
            "num_vacancies": 5,
        },
    )
    assert job_res.status_code == 200
    job_id = job_res.json()["job_id"]

    # Candidate AI match
    m_res = client.get(f"/api/matches/candidate/{js_id}?top_k=5")
    assert m_res.status_code == 200
    recs = m_res.json()["recommendations"]
    assert len(recs) >= 1
    assert any(r["job_id"] == job_id for r in recs)

    # Reverse match
    rev = client.get(f"/api/matches/job/{job_id}?top_k=5")
    assert rev.status_code == 200
    assert any(r["candidate_id"] == js_id for r in rev.json()["recommendations"])

    # Apply to job
    app_res = client.post(
        f"/api/jobs/{job_id}/apply",
        headers={"Authorization": f"Bearer {js_token}"},
        json={},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "submitted"

    my_apps = client.get("/api/applications/me", headers={"Authorization": f"Bearer {js_token}"})
    assert my_apps.status_code == 200
    assert my_apps.json()["count"] == 1

    # Admin stats & Government guidance separate endpoint
    stats = client.get("/api/admin/stats")
    assert stats.status_code == 200
    assert stats.json()["total_applications"] == 1

    gov = client.get("/api/government/portals")
    assert gov.status_code == 200
    assert len(gov.json()["portals"]) >= 3


def test_voice_extraction_endpoints(tmp_path: Path) -> None:
    client = _build_test_client(tmp_path)

    p = client.post(
        "/api/voice/extract-profile",
        json={
            "transcript": "I am a farmer. I know harvesting and tractor operation. I am looking for daily-wage work near Villupuram.",
            "language": "en",
        },
    )
    assert p.status_code == 200
    assert "Agriculture and farming" in p.json()["preferred_job_categories"]

    v = client.post(
        "/api/voice/extract-vacancy",
        json={
            "transcript": "We need five hotel kitchen helpers near Villupuram. Salary is 700 rupees per day.",
            "language": "en",
        },
    )
    assert v.status_code == 200
    assert v.json()["num_vacancies"] == 5
    assert v.json()["daily_wage_inr"] == 700.0
    assert v.json()["publication_status"] == "pending_confirmation"
