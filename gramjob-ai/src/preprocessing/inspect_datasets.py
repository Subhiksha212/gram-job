"""Phase 1: Environment check, Hugging Face dataset download, and schema/gap inspection.

Downloads `oksomu/role-radar-dataset` into `data/raw/role_radar/` and produces a
structured audit covering licenses, record counts, real vs. synthetic provenance,
missing values, geographic/language coverage, and GramJob sector gaps.
"""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
from pathlib import Path
from typing import Any

import pandas as pd

ROLE_RADAR_REPO_ID = "oksomu/role-radar-dataset"

REQUIRED_PACKAGES = {
    "pandas": "pandas",
    "numpy": "numpy",
    "sklearn": "scikit-learn",
    "sentence_transformers": "sentence-transformers",
    "datasets": "datasets",
    "huggingface_hub": "huggingface-hub",
    "fastapi": "fastapi",
    "uvicorn": "uvicorn",
    "joblib": "joblib",
    "pytest": "pytest",
}

GRAMJOB_TARGET_CATEGORIES = [
    "Agriculture and farming",
    "Hotel and catering",
    "Household and domestic work",
    "Factory and manufacturing",
    "Construction and daily-wage work",
    "Driving and delivery",
    "Tailoring and handicrafts",
    "Retail and sales",
    "Office and administration",
    "IT and software",
    "Healthcare and support services",
    "Government employment",
]

CANDIDATE_DATASETS_CATALOG = [
    {
        "name": "oksomu/role-radar-dataset",
        "source": "Hugging Face",
        "license": "Apache-2.0",
        "commercial_use_allowed": True,
        "provenance": "Mixed: 2,500 scraped real Indian job postings + 640 profiles (438 synthetic + 202 from public resumes) + LLM/rule-scored pairs + 108 human gold labels",
        "languages": ["English"],
        "suitability_for_gramjob": "Good starting point for urban white-collar/tech/sales/ops matching and ranking metrics, but lacks rural, daily-wage, informal, and regional-language jobs.",
    },
    {
        "name": "muhammetakkurt/naukri-jobs-dataset",
        "source": "Hugging Face",
        "license": "CC-BY-NC-4.0",
        "commercial_use_allowed": False,
        "provenance": "Real scraped Indian job postings (Naukri.com)",
        "languages": ["English"],
        "suitability_for_gramjob": "Non-commercial license (NC) prohibits commercial deployment; white-collar/urban bias. Inspected for reference only, excluded from commercial training.",
    },
    {
        "name": "India NCO-2015 (National Classification of Occupations) / Gokulakrishnxn/Jobs",
        "source": "Ministry of Labour & Employment (GoI) / GitHub MIT wrapper",
        "license": "Public sector framework / MIT (for GitHub JSON/CSV parser)",
        "commercial_use_allowed": True,
        "provenance": "Official Government of India occupational taxonomy aligned with ISCO-08",
        "languages": ["English (official codes map across Indian languages)"],
        "suitability_for_gramjob": "Ideal backbone for language-independent occupation/skill identifiers across agriculture, construction, tailoring, domestic work, and services.",
    },
]


def get_project_root() -> Path:
    """Return the `gramjob-ai/` directory path."""
    return Path(__file__).resolve().parents[2]


def check_environment() -> dict[str, str]:
    """Verify required Python packages are installed and return their versions without heavy imports."""
    versions: dict[str, str] = {}
    for import_name, dist_name in REQUIRED_PACKAGES.items():
        if importlib.util.find_spec(import_name) is None:
            versions[import_name] = "MISSING (module not found)"
            continue
        try:
            versions[import_name] = importlib.metadata.version(dist_name)
        except importlib.metadata.PackageNotFoundError:
            versions[import_name] = "installed (dist metadata missing)"
    return versions


def load_json_records(file_path: Path) -> list[dict[str, Any]]:
    """Load a JSON or JSONL file into a list of dictionaries."""
    with file_path.open("r", encoding="utf-8") as handle:
        try:
            raw = json.load(handle)
        except json.JSONDecodeError:
            handle.seek(0)
            return [json.loads(line) for line in handle if line.strip()]

    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        for val in raw.values():
            if isinstance(val, list):
                return val
        return [raw]
    raise ValueError(f"Unsupported JSON root type in {file_path}: {type(raw).__name__}")


def inspect_dataframe(df: pd.DataFrame, name: str) -> dict[str, Any]:
    """Return schema, missing-value counts, and sample distributions for a DataFrame."""
    missing = {str(col): int(cnt) for col, cnt in df.isnull().sum().items() if cnt > 0}
    distributions: dict[str, dict[str, int]] = {}

    keyword_filters = ("city", "location", "state", "role", "family", "industry", "category", "seniority", "source", "type", "lang", "remote")
    for col in df.columns:
        col_name = str(col)
        if any(key in col_name.lower() for key in keyword_filters):
            non_null = df[col].dropna()
            if not non_null.empty and isinstance(non_null.iloc[0], (str, int, float, bool)):
                top_counts = df[col].value_counts().head(10).to_dict()
                distributions[col_name] = {str(k): int(v) for k, v in top_counts.items()}

    return {
        "file": name,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": [str(c) for c in df.columns],
        "missing_values": missing,
        "top_distributions": distributions,
    }


def download_role_radar(raw_dir: Path) -> dict[str, Any]:
    """Download all JSON/JSONL/README files from `oksomu/role-radar-dataset` to `raw_dir`."""
    from huggingface_hub import HfApi, hf_hub_download

    raw_dir.mkdir(parents=True, exist_ok=True)
    api = HfApi()
    info = api.dataset_info(repo_id=ROLE_RADAR_REPO_ID)
    repo_files = api.list_repo_files(repo_id=ROLE_RADAR_REPO_ID, repo_type="dataset")

    downloaded: list[str] = []
    for fname in repo_files:
        if fname.endswith((".json", ".jsonl", ".md", ".csv", ".parquet")):
            hf_hub_download(
                repo_id=ROLE_RADAR_REPO_ID,
                filename=fname,
                repo_type="dataset",
                local_dir=str(raw_dir),
            )
            downloaded.append(fname)

    card_license = getattr(info.card_data, "license", None) if info.card_data else None
    return {
        "repo_id": info.id,
        "license": card_license or "Check README.md",
        "tags": list(info.tags or []),
        "repo_files": repo_files,
        "downloaded_files": downloaded,
    }


def inspect_local_role_radar(raw_dir: Path) -> list[dict[str, Any]]:
    """Inspect all downloaded JSON/JSONL files in `raw_dir`."""
    if not raw_dir.exists():
        return []

    reports: list[dict[str, Any]] = []
    json_paths = sorted([*raw_dir.rglob("*.json"), *raw_dir.rglob("*.jsonl")])
    for path in json_paths:
        # Skip Hugging Face cache metadata and bundled ONNX tokenizer/config folders
        rel_parts = path.relative_to(raw_dir).parts
        if ".cache" in rel_parts or "models" in rel_parts:
            continue
        records = load_json_records(path)
        df = pd.DataFrame(records)
        reports.append(inspect_dataframe(df, path.relative_to(raw_dir).as_posix()))
    return reports


def run_phase1_audit(download: bool = True) -> dict[str, Any]:
    """Run full Phase 1 environment and dataset audit and save summary JSON."""
    root = get_project_root()
    raw_dir = root / "data" / "raw" / "role_radar"
    processed_dir = root / "data" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    env_versions = check_environment()
    repo_meta: dict[str, Any] | None = None
    if download:
        repo_meta = download_role_radar(raw_dir)

    file_reports = inspect_local_role_radar(raw_dir)

    audit = {
        "environment": env_versions,
        "role_radar_metadata": repo_meta,
        "role_radar_files": file_reports,
        "gramjob_target_categories": GRAMJOB_TARGET_CATEGORIES,
        "dataset_catalog": CANDIDATE_DATASETS_CATALOG,
    }

    output_path = processed_dir / "phase1_dataset_audit.json"
    output_path.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    return audit


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="GramJob Phase 1: Environment and Dataset Inspection")
    parser.add_argument("--no-download", action="store_true", help="Inspect already-downloaded files only")
    args = parser.parse_args()

    result = run_phase1_audit(download=not args.no_download)
    print("=== Environment Packages ===")
    for pkg, ver in result["environment"].items():
        print(f"  {pkg:24s}: {ver}")

    if result["role_radar_metadata"]:
        meta = result["role_radar_metadata"]
        print("\n=== Role Radar Repository ===")
        print(f"  Repo ID : {meta['repo_id']}")
        print(f"  License : {meta['license']}")
        print(f"  Files   : {meta['downloaded_files']}")

    print("\n=== Inspected Files ===")
    for rep in result["role_radar_files"]:
        print(f"\n  File: {rep['file']} | Rows: {rep['rows']} | Cols: {rep['columns']}")
        print(f"  Columns : {rep['column_names']}")
        print(f"  Missing : {rep['missing_values'] or 'None'}")
        if rep["top_distributions"]:
            print("  Distributions:")
            for col, dist in rep["top_distributions"].items():
                print(f"    - {col}: {dist}")
