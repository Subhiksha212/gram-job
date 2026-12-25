"""Phase 1 unit tests for environment setup and dataset inspection helpers."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.preprocessing.inspect_datasets import (
    CANDIDATE_DATASETS_CATALOG,
    GRAMJOB_TARGET_CATEGORIES,
    check_environment,
    inspect_dataframe,
    load_json_records,
)


def test_project_directory_structure_exists() -> None:
    expected_dirs = [
        "data/raw",
        "data/processed",
        "data/synthetic",
        "models",
        "notebooks",
        "src/preprocessing",
        "src/skills",
        "src/matching",
        "src/training",
        "src/evaluation",
        "src/api",
        "tests",
    ]
    for rel in expected_dirs:
        assert (PROJECT_ROOT / rel).is_dir(), f"Missing required directory: {rel}"


def test_required_packages_installed() -> None:
    versions = check_environment()
    missing = [pkg for pkg, ver in versions.items() if ver.startswith("MISSING")]
    assert not missing, f"Missing required packages: {missing}"


def test_load_json_records_variants(tmp_path: Path) -> None:
    list_file = tmp_path / "list.json"
    list_file.write_text(json.dumps([{"id": 1, "title": "Mason"}, {"id": 2, "title": "Tailor"}]), encoding="utf-8")
    assert len(load_json_records(list_file)) == 2

    wrapped_file = tmp_path / "wrapped.json"
    wrapped_file.write_text(json.dumps({"jobs": [{"id": 10, "city": "Madurai"}]}), encoding="utf-8")
    assert load_json_records(wrapped_file)[0]["city"] == "Madurai"

    jsonl_file = tmp_path / "lines.jsonl"
    jsonl_file.write_text('{"id": 1}\n{"id": 2}\n', encoding="utf-8")
    assert len(load_json_records(jsonl_file)) == 2


def test_inspect_dataframe_reports_missing_and_distributions() -> None:
    df = pd.DataFrame(
        [
            {"job_id": "J1", "city": "Chennai", "role_family": "backend"},
            {"job_id": "J2", "city": None, "role_family": "sales"},
        ]
    )
    report = inspect_dataframe(df, "sample.json")
    assert report["rows"] == 2
    assert report["columns"] == 3
    assert report["missing_values"] == {"city": 1}
    assert "role_family" in report["top_distributions"]

    # Ensure integer column names (e.g., list-of-primitives JSON) do not crash inspection
    int_col_df = pd.DataFrame(["alpha", "beta"])
    int_report = inspect_dataframe(int_col_df, "primitives.json")
    assert int_report["column_names"] == ["0"]


def test_dataset_catalog_and_categories_defined() -> None:
    assert len(GRAMJOB_TARGET_CATEGORIES) == 12
    assert any(d["name"] == "oksomu/role-radar-dataset" for d in CANDIDATE_DATASETS_CATALOG)
