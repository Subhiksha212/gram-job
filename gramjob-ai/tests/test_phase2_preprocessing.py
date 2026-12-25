"""Phase 2 tests: Survey analysis, multilingual skill normalization, Role Radar preprocessing, and synthetic dataset."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import openpyxl
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.preprocessing.generate_synthetic_rural import generate_synthetic_supplementary_dataset
from src.preprocessing.preprocess_role_radar import (
    build_grouped_splits,
    clean_role_radar_jobs,
    clean_role_radar_profiles,
    parse_indian_location,
)
from src.preprocessing.survey_analysis import (
    COLUMN_RENAME_MAP,
    MULTI_SELECT_KNOWN_OPTIONS,
    clean_and_anonymize_survey,
    inspect_and_load_survey,
    parse_multi_select,
    scrub_pii,
)
from src.skills.normalizer import infer_categories_from_skills, normalize_skill_text, normalize_skills_list
from src.skills.taxonomy import EMPLOYMENT_CATEGORIES, EMPLOYMENT_TYPES


def test_survey_xlsx_inspection_and_consent_filtering(tmp_path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Form Responses 1"
    headers = list(COLUMN_RENAME_MAP.keys())
    ws.append(headers)

    row_yes = [""] * len(headers)
    row_yes[0] = "12/25/2026 10:00:00"
    row_yes[1] = "Yes, I agree to participate"
    row_yes[3] = "Job seeker / Worker / Student"
    row_yes[7] = "Kannalam"
    row_yes[12] = "Driving (auto, car, lorry, tractor), Farming / Agriculture"
    row_yes[32] = "Call me on 9876543210 or mail test@example.com"
    ws.append(row_yes)

    row_no = [""] * len(headers)
    row_no[0] = "12/25/2026 10:05:00"
    row_no[1] = "No, I do not wish to participate"
    row_no[3] = "Local employer / Business owner / Contractor"
    ws.append(row_no)

    xlsx_path = tmp_path / "test_survey.xlsx"
    wb.save(xlsx_path)

    raw_df, wb_info = inspect_and_load_survey(xlsx_path)
    assert wb_info["source_mode"] == "excel_workbook"
    assert wb_info["sheet_names"] == ["Form Responses 1"]
    assert wb_info["total_raw_responses"] == 2
    assert wb_info["total_columns"] == 38

    cleaned_df, counts = clean_and_anonymize_survey(raw_df)
    assert counts["total_raw"] == 2
    assert counts["excluded_non_consent"] == 1
    assert counts["total_consenting"] == 1
    assert counts["consenting_job_seekers"] == 1
    assert "timestamp" not in cleaned_df.columns
    assert "9876543210" not in str(cleaned_df.loc[0, "seeker_suggestions"])
    assert "test@example.com" not in str(cleaned_df.loc[0, "seeker_suggestions"])


def test_multi_select_parser_preserves_options_with_commas() -> None:
    s = pd.Series([
        "Driving (auto, car, lorry, tractor), Farming / Agriculture",
        "Local shops, markets, and delivery, Agriculture and dairy",
    ])
    skills_counts = parse_multi_select(s.iloc[:1], MULTI_SELECT_KNOWN_OPTIONS["skills_raw"])
    assert skills_counts["Driving (auto, car, lorry, tractor)"] == 1
    assert skills_counts["Farming / Agriculture"] == 1

    sector_counts = parse_multi_select(s.iloc[1:], MULTI_SELECT_KNOWN_OPTIONS["preferred_sectors"])
    assert sector_counts["Local shops, markets, and delivery"] == 1
    assert sector_counts["Agriculture and dairy"] == 1


def test_scrub_pii_patterns() -> None:
    text = "Contact +91 9876543210, user@domain.in, ID 1234 5678 9012"
    cleaned = scrub_pii(text)
    assert "[REDACTED_PHONE]" in cleaned
    assert "[REDACTED_EMAIL]" in cleaned
    assert "[REDACTED_ID]" in cleaned


def test_multilingual_skill_normalization() -> None:
    # Tamil, Hindi, Telugu, Kannada, and English aliases map to canonical skill IDs
    assert "SKILL_TAILORING_HANDICRAFTS" in normalize_skill_text("தையல் மற்றும் எம்பிராய்டரி")
    assert "SKILL_AGRI_TRACTOR_MACHINERY" in normalize_skill_text("ट्रैक्टर चलाना")
    assert "SKILL_AGRI_FARMING" in normalize_skill_text("వ్యవసాయం మరియు పంట కోత")
    assert "SKILL_COOKING_CATERING" in normalize_skill_text("ಅಡುಗೆ ಮತ್ತು ಹೋಟೆಲ್")
    assert "SKILL_IT_SOFTWARE" in normalize_skills_list(["Python", "FastAPI", "SQL"])
    assert infer_categories_from_skills(["SKILL_TAILORING_HANDICRAFTS"]) == ["Tailoring and handicrafts"]


def test_role_radar_india_filter_and_grouped_splits() -> None:
    assert parse_indian_location("Bengaluru, Karnataka, India")[0] is True
    assert parse_indian_location("Cincinnati, OH")[0] is False
    assert parse_indian_location("Remote", remote_hint=True)[0] is True

    jobs_df, stats = clean_role_radar_jobs([
        {"id": "1", "title": "Python Backend Dev", "location": "Chennai, Tamil Nadu, India", "description": "Python SQL", "role_family_hint": "backend", "employment_type": "Full-time"},
        {"id": "2", "title": "US Sales Rep", "location": "Cincinnati, OH", "description": "Sales", "role_family_hint": "sales", "employment_type": "Full-time"},
    ])
    assert stats["kept_india_jobs"] == 1
    assert stats["dropped_non_india_jobs"] == 1
    assert jobs_df.loc[0, "is_synthetic"] == False  # noqa: E712

    profiles_df, p_stats = clean_role_radar_profiles([
        {"profile_id": "P1", "skills_primary": ["Python"], "skills_secondary": [], "roles": ["Dev"], "experience_years": 2, "data_origin": None},
        {"profile_id": "P2", "skills_primary": ["Sales"], "skills_secondary": [], "roles": ["Rep"], "experience_years": 3, "data_origin": "resume_dataset"},
    ])
    assert p_stats["synthetic_profiles"] == 1
    assert p_stats["public_resume_profiles"] == 1

    # Verify grouped split prevents candidate leakage
    pairs = pd.DataFrame([
        {"pair_id": f"P{i}_1", "profile_id": f"P{i}", "job_id": "1"} for i in range(1, 11)
    ] + [
        {"pair_id": f"P{i}_1b", "profile_id": f"P{i}", "job_id": "1"} for i in range(1, 11)
    ])
    labels = pd.DataFrame([{"pair_id": pid, "composite": 80.0} for pid in pairs["pair_id"]])
    tr, va, te = build_grouped_splits(pairs, labels, {"1"})
    assert set(tr["profile_id"]).isdisjoint(set(va["profile_id"]))
    assert set(tr["profile_id"]).isdisjoint(set(te["profile_id"]))
    assert set(va["profile_id"]).isdisjoint(set(te["profile_id"]))


def test_synthetic_rural_dataset_labels_and_coverage() -> None:
    summary = generate_synthetic_supplementary_dataset()
    assert summary["candidates"] == 12
    assert summary["jobs"] == 12

    synth_dir = PROJECT_ROOT / "data" / "synthetic"
    jobs = json.loads((synth_dir / "synthetic_jobs.json").read_text(encoding="utf-8"))
    cands = json.loads((synth_dir / "synthetic_candidates.json").read_text(encoding="utf-8"))

    assert all(j["is_synthetic"] is True and j["data_origin"] == "synthetic_gramjob_rural_v1" for j in jobs)
    assert all(c["is_synthetic"] is True and c["data_origin"] == "synthetic_gramjob_rural_v1" for c in cands)
    assert set(j["category"] for j in jobs) == set(EMPLOYMENT_CATEGORIES)
    assert {"daily_wage", "full_time", "part_time", "contract", "temporary", "permanent"}.issubset(
        set(j["employment_type"] for j in jobs)
    )
    assert len(EMPLOYMENT_TYPES) == 6
