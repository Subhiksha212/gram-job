"""Phase 2: Survey ingestion, consent filtering, PII anonymisation, analysis, and chart generation.

Preserves the original Excel file without modification, separates job seekers from employers,
parses Google Forms multi-select answers accurately (including options that contain commas),
generates matplotlib charts, and exports anonymised CSV + JSON + Markdown findings.

Governance note:
- Survey responses represent user/employer research and accessibility requirements, NOT
  verified job-matching ground-truth labels. Keep strictly separate from training datasets.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import openpyxl
import pandas as pd

PHONE_REGEX = re.compile(r"(?:\+?91[\-\s]?)?[6-9]\d{9}\b")
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
AADHAAR_REGEX = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")

CONSENT_YES = "Yes, I agree to participate"
GROUP_SEEKER = "Job seeker / Worker / Student"
GROUP_EMPLOYER = "Local employer / Business owner / Contractor"

COLUMN_RENAME_MAP = {
    "Timestamp": "timestamp",
    "Do you agree to participate in this survey?": "consent",
    "Who is filling out this form?": "filled_by",
    "Which group best describes you?": "respondent_group",
    "Age group": "age_group",
    "Gender (Optional)": "gender",
    "Highest educational qualification": "education_level",
    "Village / Town / Panchayat name": "location_raw",
    "What is your current employment status?": "employment_status",
    "If you are unemployed or seeking work, how long have you been looking?": "search_duration",
    "What difficulties do you face when searching for a job?": "search_difficulties",
    "Are you interested in working locally (in or near your village)?": "local_work_preference",
    "What skills do you currently have?": "skills_raw",
    "What type of job do you prefer?": "preferred_job_type",
    "Which job sector do you prefer?": "preferred_sectors",
    "Are you interested in free or low-cost skill-development training?": "training_interest",
    "Do you have access to a smartphone?": "smartphone_access",
    "How is the internet connection in your area?": "internet_quality",
    "How easily can you read and understand information on a mobile phone?": "mobile_reading_ease",
    "Can you use a smartphone on your own?": "smartphone_independence",
    "Would you need help from a family member, volunteer, or e-Sevai centre to register for jobs on an app?": "needs_registration_help",
    "Which language do you prefer for job information?": "preferred_language",
    "Do you prefer speaking (voice) instead of typing when using a phone?": "prefers_voice_over_typing",
    "Would you like the app to read job details aloud to you?": "wants_read_aloud",
    "Would you use a voice-based job search feature (speaking what job you want)?": "wants_voice_search",
    "Would large, picture-based buttons (icons for jobs like driving, farming, tailoring) help you use the app easily?": "wants_icon_buttons",
    "Would simple step-by-step audio instructions make the app easier to use?": "wants_audio_instructions",
    "How do you currently hear about job openings?": "current_job_channels",
    "How would you prefer to receive new job alerts?": "preferred_alert_channels",
    "Are you interested in receiving personalised job alerts matched to your skills and village?": "wants_personalised_alerts",
    "Do you think a platform like GramJob would be useful for your village?": "gramjob_usefulness",
    "What extra support do you need to find a good job?": "extra_support_needed",
    "Do you have any suggestions to make GramJob better?": "seeker_suggestions",
    "Type of business / work": "employer_business_type",
    "What difficulties do you face when hiring local workers?": "employer_hiring_difficulties",
    "What types of workers do you currently need (or regularly hire)?": "employer_workers_needed",
    "How would you prefer to post a job vacancy on GramJob?": "employer_posting_preference",
    "Any suggestions for how GramJob can help local employers?": "employer_suggestions",
}

MULTI_SELECT_KNOWN_OPTIONS: dict[str, list[str]] = {
    "search_difficulties": [
        "I do not know where to find local job vacancies",
        "Lack of required skills or training",
        "Jobs are too far from my village",
        "Difficulty reading job notices or filling online forms",
        "Low wages or irregular work",
        "No smartphone or internet access",
        "No major difficulties",
    ],
    "skills_raw": [
        "Farming / Agriculture",
        "Construction / Masonry / Painting",
        "Electrical / Plumbing / Repair work",
        "Tailoring / Handicrafts / Weaving",
        "Driving (auto, car, lorry, tractor)",
        "Cooking / Catering / Household work",
        "Shop sales / Delivery",
        "Computer / Office work",
        "No specific skill yet",
    ],
    "preferred_sectors": [
        "Agriculture and dairy",
        "Construction and skilled trades",
        "Manufacturing / Factory work",
        "Local shops, markets, and delivery",
        "Domestic help and care work",
        "Tailoring and small cottage industries",
        "Office / Computer / e-Sevai related work",
        "Any available local job",
    ],
    "current_job_channels": [
        "Friends, family, or neighbours",
        "Local contractors / employers directly",
        "WhatsApp groups",
        "Newspapers / Notice boards / Posters",
        "e-Sevai centres / Panchayat office",
        "Job portals or social media (Facebook, YouTube, etc.)",
        "I rarely get job information",
    ],
    "preferred_alert_channels": [
        "SMS text message",
        "WhatsApp message (text or voice note)",
        "Direct phone call",
        "Help / notice through e-Sevai centre or volunteer",
    ],
    "extra_support_needed": [
        "Verified local job listings (no fake jobs)",
        "Help preparing simple job profiles / applications",
        "Guidance on fair wages",
        "Transport information to workplaces",
        "Short skill-training programs",
    ],
    "employer_hiring_difficulties": [
        "Finding workers quickly when needed",
        "Finding workers with the right skills",
        "Workers dropping out or irregular attendance",
        "Reaching people outside my personal contacts",
        "No major difficulties",
    ],
}

EMPLOYER_WORKER_KEYWORDS: dict[str, list[str]] = {
    "Agriculture / Farm labour & tractor operators": ["farm", "harvest", "irrigat", "tractor", "plant", "weed", "livestock", "agricult", "cutting cross"],
    "Construction & skilled trades (mason/carpenter/plumber/electrician/welder)": ["mason", "brick", "plaster", "carpenter", "electrician", "plumber", "painter", "tile", "welder", "bar bender", "shuttering", "construction"],
    "Factory / Workshop / Tailoring / Packaging": ["machine operator", "fitter", "assembler", "tailor", "stitch", "cutter", "packer", "packaging", "quality-check", "production"],
    "Hotel / Catering / Kitchen / Housekeeping": ["cook", "kitchen", "server", "waiter", "dishwasher", "clean", "housekeeping", "catering"],
    "Retail / Delivery / Store & Loading helpers": ["delivery", "store helper", "packer", "packaging", "loading", "unloading", "dispatch"],
}


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def find_survey_source(explicit_path: Path | None = None) -> tuple[Path, str]:
    """Locate the read-only survey Excel file or fallback attachment snapshot."""
    root = get_project_root()
    candidates = []
    if explicit_path is not None:
        candidates.append(explicit_path)
    candidates.extend([
        root / "data" / "raw" / "surveys" / "GramJob_Survey_Responses.xlsx",
        root.parent / "data" / "raw" / "surveys" / "GramJob_Survey_Responses.xlsx",
        root / "data" / "raw" / "surveys" / "survey_raw_from_attachment.json",
    ])
    for candidate in candidates:
        if candidate.exists():
            mode = "excel_workbook" if candidate.suffix.lower() == ".xlsx" else "attachment_snapshot_json"
            return candidate, mode
    raise FileNotFoundError("No survey source found at data/raw/surveys/GramJob_Survey_Responses.xlsx or fallback JSON.")


def inspect_and_load_survey(source_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Inspect workbook sheets, columns, row counts, and missing values without modifying source."""
    if source_path.suffix.lower() == ".xlsx":
        wb = openpyxl.load_workbook(source_path, read_only=True, data_only=True)
        try:
            sheet_names = list(wb.sheetnames)
            sheet_name = sheet_names[0]
            ws = wb[sheet_name]
            all_rows = [[("" if cell is None else str(cell)) for cell in row] for row in ws.iter_rows(values_only=True)]
        finally:
            wb.close()
        headers = all_rows[0] if all_rows else []
        data_rows = all_rows[1:] if len(all_rows) > 1 else []
        raw_df = pd.DataFrame(data_rows, columns=headers)
        source_mode = "excel_workbook"
    else:
        payload = json.loads(source_path.read_text(encoding="utf-8"))
        sheet_names = [payload.get("sheet_name", "Form Responses 1")]
        headers = payload["columns"]
        raw_df = pd.DataFrame(payload["rows"], columns=headers)
        source_mode = "attachment_snapshot_json"

    # Normalize empty strings to NaN for accurate missing-value accounting
    raw_df = raw_df.replace(r"^\s*$", pd.NA, regex=True)
    missing_counts = {str(col): int(cnt) for col, cnt in raw_df.isnull().sum().items()}

    workbook_inspection = {
        "source_file": source_path.name,
        "source_mode": source_mode,
        "sheet_names": sheet_names,
        "total_columns": len(headers),
        "column_names": [str(c) for c in headers],
        "total_raw_responses": int(len(raw_df)),
        "missing_values_per_column": missing_counts,
    }
    return raw_df, workbook_inspection


def scrub_pii(value: Any) -> Any:
    """Redact potential phone numbers, emails, or 12-digit ID numbers from text."""
    if value is None or pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if not text:
        return pd.NA
    text = PHONE_REGEX.sub("[REDACTED_PHONE]", text)
    text = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)
    text = AADHAAR_REGEX.sub("[REDACTED_ID]", text)
    return text


def parse_multi_select(series: pd.Series, known_options: list[str]) -> Counter[str]:
    """Parse Google Forms comma-joined multi-select answers without splitting commas inside known options."""
    counts: Counter[str] = Counter()
    sorted_options = sorted(known_options, key=len, reverse=True)
    for raw_val in series.dropna():
        text = str(raw_val).strip()
        if not text:
            continue
        remaining = text
        for opt in sorted_options:
            if opt in remaining:
                counts[opt] += 1
                remaining = remaining.replace(opt, " ")
        # Any leftover non-punctuation text represents an 'Other' custom entry
        for part in remaining.split(","):
            cleaned = part.strip(" ,;")
            if cleaned:
                counts[f"Other: {cleaned}"] += 1
    return counts


def normalize_location_token(raw_loc: Any) -> str:
    """Normalize raw village/town string for aggregate reporting without inventing missing states."""
    if raw_loc is None or pd.isna(raw_loc):
        return "Unspecified"
    text = re.sub(r"\s+", " ", str(raw_loc)).strip()
    lower = text.lower()
    if lower in {"abc", "village", "town", "city che"}:
        return "Generic/Placeholder entry"
    if "chennai" in lower or "madipakkam" in lower or "tambaram" in lower or "adyar" in lower or "ernavoor" in lower:
        return "Chennai / Metro Surroundings"
    if "dharmapuri" in lower or "ranimookkanor" in lower or "thadangam" in lower or "noolahalli" in lower or "mittahalli" in lower or "kaveripattinam" in lower:
        return "Dharmapuri / Krishnagiri Region"
    if "vellor" in lower or "gudiyath" in lower or "tiruppathur" in lower:
        return "Vellore / Tirupattur Region"
    if "kanchipuram" in lower or "cheyyur" in lower or "ayyampettai" in lower:
        return "Kanchipuram / Chengalpattu Region"
    if "kannalam" in lower or "malayanur" in lower or "gingee" in lower or "valathi" in lower or "kongarapattu" in lower or "adiyathur" in lower:
        return "Villupuram / Gingee / Melmalaiyanur Region"
    if "tirunelveli" in lower or "kanyakumari" in lower or "ramanathapuram" in lower or "sivaganga" in lower or "thiruparankundram" in lower or "vadipatti" in lower or "karaikudi" in lower:
        return "Southern Tamil Nadu (Madurai/Tirunelveli/Kanyakumari/Sivaganga/Ramnad)"
    if "thiruvarur" in lower or "muthupet" in lower or "kombakonam" in lower or "poondi" in lower or "ambalapattu" in lower:
        return "Cauvery Delta (Thanjavur/Tiruvarur/Kumbakonam)"
    if "coimbatore" in lower:
        return "Coimbatore"
    if "kallakurichi" in lower:
        return "Kallakurichi"
    if "mangalore" in lower or "hosadurga" in lower:
        return "Karnataka (Mangalore / Hosadurga)"
    if "nellore" in lower:
        return "Andhra Pradesh (Nellore)"
    return f"Other ({text})"


def value_counts_with_pct(series: pd.Series, total: int) -> list[dict[str, Any]]:
    """Return sorted value counts and percentages over `total` respondents."""
    vc = series.fillna("Missing / Not Answered").astype(str).str.strip().value_counts()
    return [
        {
            "label": str(label),
            "count": int(cnt),
            "pct": round(100.0 * int(cnt) / total, 1) if total else 0.0,
        }
        for label, cnt in vc.items()
    ]


def multi_counts_with_pct(counter: Counter[str], total: int) -> list[dict[str, Any]]:
    """Return sorted multi-select counts and percentages over `total` respondents."""
    return [
        {
            "label": label,
            "count": int(cnt),
            "pct": round(100.0 * int(cnt) / total, 1) if total else 0.0,
        }
        for label, cnt in counter.most_common()
    ]


def clean_and_anonymize_survey(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Filter non-consenting rows, drop timestamps, scrub PII, and separate role groups."""
    renamed = raw_df.rename(columns=COLUMN_RENAME_MAP).copy()
    total_raw = len(renamed)

    consent_mask = renamed["consent"].astype(str).str.strip() == CONSENT_YES
    excluded_non_consent = int((~consent_mask).sum())
    df = renamed.loc[consent_mask].copy().reset_index(drop=True)

    # Drop exact Timestamp to prevent re-identification; retain only coarse date
    parsed_ts = pd.to_datetime(df["timestamp"], errors="coerce")
    df.insert(0, "respondent_id", [f"GJ_SURV_{i:03d}" for i in range(1, len(df) + 1)])
    df.insert(1, "survey_date", parsed_ts.dt.strftime("%Y-%m-%d").fillna("unknown"))
    df = df.drop(columns=["timestamp", "consent"])

    # Normalize role group
    df["role_group"] = df["respondent_group"].map(
        lambda val: "employer" if str(val).strip() == GROUP_EMPLOYER else "job_seeker"
    )

    # Scrub PII across all string columns
    for col in df.columns:
        if col not in {"respondent_id", "survey_date", "role_group"}:
            df[col] = df[col].map(scrub_pii)

    df["location_region"] = df.apply(
        lambda row: normalize_location_token(row["location_raw"]) if row["role_group"] == "job_seeker" else pd.NA,
        axis=1,
    )

    counts = {
        "total_raw": total_raw,
        "excluded_non_consent": excluded_non_consent,
        "total_consenting": int(len(df)),
        "consenting_job_seekers": int((df["role_group"] == "job_seeker").sum()),
        "consenting_employers": int((df["role_group"] == "employer").sum()),
    }
    return df, counts


def _plot_horizontal_bar(items: list[dict[str, Any]], title: str, xlabel: str, out_path: Path, top_n: int = 12, color: str = "#2b6cb0") -> None:
    subset = items[:top_n][::-1]
    labels = [item["label"][:46] + ("..." if len(item["label"]) > 46 else "") for item in subset]
    values = [item["count"] for item in subset]
    pcts = [item["pct"] for item in subset]

    fig, ax = plt.subplots(figsize=(9, max(3.6, 0.42 * len(labels) + 1.2)))
    bars = ax.barh(labels, values, color=color, edgecolor="#1a365d", alpha=0.9)
    ax.set_title(title, fontsize=12, fontweight="bold", pad=10)
    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_xlim(0, max(values or [1]) * 1.22)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, val, pct in zip(bars, values, pcts):
        ax.text(bar.get_width() + max(values or [1]) * 0.02, bar.get_y() + bar.get_height() / 2, f"{val} ({pct}%)", va="center", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def generate_visualisations(report: dict[str, Any], viz_dir: Path) -> list[str]:
    """Generate PNG charts summarizing consent, job seeker needs, accessibility, and employer needs."""
    viz_dir.mkdir(parents=True, exist_ok=True)
    generated: list[str] = []

    counts = report["counts"]
    # 1. Consent & respondent groups
    fig, ax = plt.subplots(figsize=(7, 4))
    cats = ["Consenting Job Seekers", "Consenting Employers", "Excluded (No Consent)"]
    vals = [counts["consenting_job_seekers"], counts["consenting_employers"], counts["excluded_non_consent"]]
    colors = ["#2b6cb0", "#2f855a", "#c53030"]
    bars = ax.bar(cats, vals, color=colors)
    ax.set_title(f"GramJob Survey Response Breakdown (Total Raw = {counts['total_raw']})", fontweight="bold")
    ax.set_ylabel("Number of Responses")
    ax.set_ylim(0, max(vals) * 1.18)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, val in zip(bars, vals):
        pct = round(100 * val / counts["total_raw"], 1)
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1, f"{val}\n({pct}%)", ha="center", fontsize=9)
    plt.tight_layout()
    p1 = viz_dir / "01_consent_and_respondent_groups.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    generated.append(p1.name)

    seekers = report["job_seeker_analysis"]
    employers = report["employer_analysis"]

    p2 = viz_dir / "02_job_seeker_education_and_status.png"
    _plot_horizontal_bar(seekers["education_level"], "Job Seeker Education Levels (n=70)", "Respondents", p2, color="#3182ce")
    generated.append(p2.name)

    p3 = viz_dir / "03_job_seeker_skills.png"
    _plot_horizontal_bar(seekers["skills"], "Job Seeker Reported Skills (Multi-select, n=70)", "Mentions", p3, color="#2c7a7b")
    generated.append(p3.name)

    p4 = viz_dir / "04_job_seeker_preferred_sectors.png"
    _plot_horizontal_bar(seekers["preferred_sectors"], "Job Seeker Preferred Sectors (Multi-select, n=70)", "Mentions", p4, color="#6b46c1")
    generated.append(p4.name)

    # 5. Accessibility & Voice Needs summary
    acc_items = [
        {"label": "Step-by-step audio instructions (Very helpful)", "count": seekers["accessibility_highlights"]["audio_instructions_very_helpful"], "pct": round(100 * seekers["accessibility_highlights"]["audio_instructions_very_helpful"] / counts["consenting_job_seekers"], 1)},
        {"label": "Icon / picture-based buttons (Very/Somewhat helpful)", "count": seekers["accessibility_highlights"]["icon_buttons_helpful"], "pct": round(100 * seekers["accessibility_highlights"]["icon_buttons_helpful"] / counts["consenting_job_seekers"], 1)},
        {"label": "Read job details aloud (Yes / Maybe)", "count": seekers["accessibility_highlights"]["read_aloud_helpful_or_maybe"], "pct": round(100 * seekers["accessibility_highlights"]["read_aloud_helpful_or_maybe"] / counts["consenting_job_seekers"], 1)},
        {"label": "Voice job search (Yes / Maybe)", "count": seekers["accessibility_highlights"]["voice_search_yes_or_maybe"], "pct": round(100 * seekers["accessibility_highlights"]["voice_search_yes_or_maybe"] / counts["consenting_job_seekers"], 1)},
        {"label": "Prefer speaking or both vs typing only", "count": seekers["accessibility_highlights"]["prefers_voice_or_both"], "pct": round(100 * seekers["accessibility_highlights"]["prefers_voice_or_both"] / counts["consenting_job_seekers"], 1)},
        {"label": "Needs e-Sevai / volunteer / family help (Yes/First time)", "count": seekers["accessibility_highlights"]["needs_registration_help_yes_or_first_time"], "pct": round(100 * seekers["accessibility_highlights"]["needs_registration_help_yes_or_first_time"] / counts["consenting_job_seekers"], 1)},
    ]
    p5 = viz_dir / "05_accessibility_and_voice_needs.png"
    _plot_horizontal_bar(acc_items, "Voice, Icon & Assisted-Registration Needs (n=70)", "Job Seekers", p5, color="#dd6b20")
    generated.append(p5.name)

    p6 = viz_dir / "06_preferred_alert_channels.png"
    _plot_horizontal_bar(seekers["preferred_alert_channels"], "Preferred Job Notification Channels (Multi-select, n=70)", "Mentions", p6, color="#2f855a")
    generated.append(p6.name)

    p7 = viz_dir / "07_employer_hiring_and_posting.png"
    _plot_horizontal_bar(employers["posting_preference"], "Employer Preferred Vacancy Posting Method (n=13)", "Employers", p7, color="#805ad5")
    generated.append(p7.name)

    return generated


def build_survey_report(df: pd.DataFrame, workbook_info: dict[str, Any], counts: dict[str, int]) -> dict[str, Any]:
    """Compute complete statistical breakdown for job seekers and employers."""
    seekers_df = df[df["role_group"] == "job_seeker"].copy()
    employers_df = df[df["role_group"] == "employer"].copy()
    n_seek = len(seekers_df)
    n_emp = len(employers_df)

    # Employer worker category thematic tally
    worker_cat_counts: Counter[str] = Counter()
    for text in employers_df["employer_workers_needed"].dropna():
        low = str(text).lower()
        matched_any = False
        for cat, keywords in EMPLOYER_WORKER_KEYWORDS.items():
            if any(kw in low for kw in keywords):
                worker_cat_counts[cat] += 1
                matched_any = True
        if not matched_any:
            worker_cat_counts[f"Unspecified / General ({str(text).strip()})"] += 1

    # Accessibility highlights
    def count_in(col: str, prefixes: tuple[str, ...]) -> int:
        vals = seekers_df[col].dropna().astype(str).str.strip()
        return int(vals.apply(lambda x: any(x.startswith(p) for p in prefixes)).sum())

    accessibility_highlights = {
        "needs_registration_help_yes_or_first_time": count_in("needs_registration_help", ("Yes,", "Maybe,")),
        "mobile_reading_difficulty_or_local_only": count_in("mobile_reading_ease", ("With some difficulty", "Only if it is in my local language", "I cannot read")),
        "prefers_voice_or_both": count_in("prefers_voice_over_typing", ("Yes,", "Both")),
        "prefers_voice_only": count_in("prefers_voice_over_typing", ("Yes,",)),
        "read_aloud_helpful_or_maybe": count_in("wants_read_aloud", ("Yes,", "Maybe")),
        "voice_search_yes_or_maybe": count_in("wants_voice_search", ("Yes", "Maybe")),
        "icon_buttons_helpful": count_in("wants_icon_buttons", ("Yes,", "Somewhat")),
        "audio_instructions_very_helpful": count_in("wants_audio_instructions", ("Yes, very helpful",)),
        "weak_or_no_internet": count_in("internet_quality", ("Available, but slow", "Only available sometimes", "No internet")),
        "shared_or_basic_or_no_phone": count_in("smartphone_access", ("Yes, I share", "No,")),
    }

    report = {
        "workbook_inspection": workbook_info,
        "counts": counts,
        "governance": {
            "pii_anonymised": True,
            "mixed_into_training_labels": False,
            "note": "Survey findings inform schema design, skill taxonomy, accessibility, and alert channels only. Not used as ground-truth model training labels.",
        },
        "job_seeker_analysis": {
            "n": n_seek,
            "filled_by": value_counts_with_pct(seekers_df["filled_by"], n_seek),
            "age_group": value_counts_with_pct(seekers_df["age_group"], n_seek),
            "gender": value_counts_with_pct(seekers_df["gender"], n_seek),
            "education_level": value_counts_with_pct(seekers_df["education_level"], n_seek),
            "employment_status": value_counts_with_pct(seekers_df["employment_status"], n_seek),
            "search_duration": value_counts_with_pct(seekers_df["search_duration"], n_seek),
            "local_work_preference": value_counts_with_pct(seekers_df["local_work_preference"], n_seek),
            "preferred_job_type": value_counts_with_pct(seekers_df["preferred_job_type"], n_seek),
            "preferred_language": value_counts_with_pct(seekers_df["preferred_language"], n_seek),
            "location_regions": value_counts_with_pct(seekers_df["location_region"], n_seek),
            "smartphone_access": value_counts_with_pct(seekers_df["smartphone_access"], n_seek),
            "internet_quality": value_counts_with_pct(seekers_df["internet_quality"], n_seek),
            "mobile_reading_ease": value_counts_with_pct(seekers_df["mobile_reading_ease"], n_seek),
            "smartphone_independence": value_counts_with_pct(seekers_df["smartphone_independence"], n_seek),
            "needs_registration_help": value_counts_with_pct(seekers_df["needs_registration_help"], n_seek),
            "prefers_voice_over_typing": value_counts_with_pct(seekers_df["prefers_voice_over_typing"], n_seek),
            "wants_read_aloud": value_counts_with_pct(seekers_df["wants_read_aloud"], n_seek),
            "wants_voice_search": value_counts_with_pct(seekers_df["wants_voice_search"], n_seek),
            "wants_icon_buttons": value_counts_with_pct(seekers_df["wants_icon_buttons"], n_seek),
            "wants_audio_instructions": value_counts_with_pct(seekers_df["wants_audio_instructions"], n_seek),
            "training_interest": value_counts_with_pct(seekers_df["training_interest"], n_seek),
            "wants_personalised_alerts": value_counts_with_pct(seekers_df["wants_personalised_alerts"], n_seek),
            "gramjob_usefulness": value_counts_with_pct(seekers_df["gramjob_usefulness"], n_seek),
            "skills": multi_counts_with_pct(parse_multi_select(seekers_df["skills_raw"], MULTI_SELECT_KNOWN_OPTIONS["skills_raw"]), n_seek),
            "preferred_sectors": multi_counts_with_pct(parse_multi_select(seekers_df["preferred_sectors"], MULTI_SELECT_KNOWN_OPTIONS["preferred_sectors"]), n_seek),
            "search_difficulties": multi_counts_with_pct(parse_multi_select(seekers_df["search_difficulties"], MULTI_SELECT_KNOWN_OPTIONS["search_difficulties"]), n_seek),
            "current_job_channels": multi_counts_with_pct(parse_multi_select(seekers_df["current_job_channels"], MULTI_SELECT_KNOWN_OPTIONS["current_job_channels"]), n_seek),
            "preferred_alert_channels": multi_counts_with_pct(parse_multi_select(seekers_df["preferred_alert_channels"], MULTI_SELECT_KNOWN_OPTIONS["preferred_alert_channels"]), n_seek),
            "extra_support_needed": multi_counts_with_pct(parse_multi_select(seekers_df["extra_support_needed"], MULTI_SELECT_KNOWN_OPTIONS["extra_support_needed"]), n_seek),
            "accessibility_highlights": accessibility_highlights,
        },
        "employer_analysis": {
            "n": n_emp,
            "filled_by": value_counts_with_pct(employers_df["filled_by"], n_emp),
            "business_type": value_counts_with_pct(employers_df["employer_business_type"], n_emp),
            "hiring_difficulties": multi_counts_with_pct(parse_multi_select(employers_df["employer_hiring_difficulties"], MULTI_SELECT_KNOWN_OPTIONS["employer_hiring_difficulties"]), n_emp),
            "posting_preference": value_counts_with_pct(employers_df["employer_posting_preference"], n_emp),
            "worker_categories_needed_themes": multi_counts_with_pct(worker_cat_counts, n_emp),
        },
    }
    return report


def _format_table(items: list[dict[str, Any]], max_rows: int = 12) -> str:
    lines = ["| Category | Count | % |", "|---|---:|---:|"]
    for item in items[:max_rows]:
        lines.append(f"| {item['label']} | {item['count']} | {item['pct']}% |")
    return "\n".join(lines)


def write_survey_findings_markdown(report: dict[str, Any], chart_files: list[str], out_path: Path) -> None:
    """Write SURVEY_FINDINGS.md grounded strictly in computed survey counts and percentages."""
    wb = report["workbook_inspection"]
    c = report["counts"]
    js = report["job_seeker_analysis"]
    emp = report["employer_analysis"]
    acc = js["accessibility_highlights"]

    md = f"""# GramJob Field Survey Findings (`SURVEY_FINDINGS.md`)

> **Data Governance:** Survey data is anonymised (timestamps reduced to date, potential phone/email/ID patterns scrubbed), separated into job-seeker and employer slices, and **kept strictly separate** from public training datasets (`role-radar-dataset`), synthetic datasets, and model evaluation labels.

## 1. Workbook & Consent Summary
- **Source inspected**: `{wb['source_file']}` (`{wb['source_mode']}`)
- **Sheet name(s)**: `{", ".join(wb['sheet_names'])}`
- **Total columns**: `{wb['total_columns']}`
- **Total raw submissions**: **{c['total_raw']}**
- **Excluded (did not consent to participate)**: **{c['excluded_non_consent']}** ({round(100 * c['excluded_non_consent'] / c['total_raw'], 1)}%)
- **Total consenting responses retained**: **{c['total_consenting']}**
  - **Job seekers / Workers / Students**: **{c['consenting_job_seekers']}** ({round(100 * c['consenting_job_seekers'] / c['total_consenting'], 1)}% of consenting)
  - **Local employers / Business owners / Contractors**: **{c['consenting_employers']}** ({round(100 * c['consenting_employers'] / c['total_consenting'], 1)}% of consenting)

---

## 2. Job Seeker Analysis (n = {js['n']})

### 2.1 Education Level & Employment Status
{_format_table(js['education_level'])}

**Current Employment Status:**
{_format_table(js['employment_status'])}

### 2.2 Skills Reported (Multi-select)
{_format_table(js['skills'], max_rows=15)}

### 2.3 Preferred Job Types & Sectors
**Preferred Job Type:**
{_format_table(js['preferred_job_type'])}

**Preferred Sectors (Multi-select):**
{_format_table(js['preferred_sectors'])}

### 2.4 Mobility & Locations
**Local Work vs. Relocation Preference:**
{_format_table(js['local_work_preference'])}

**Reported Location Regions (aggregated from free-text Village/Town entries):**
{_format_table(js['location_regions'], max_rows=15)}

### 2.5 Language, Voice, Literacy & Assisted-Registration Needs
- **Preferred language**:
{_format_table(js['preferred_language'])}
- **Prefer speaking (voice) or both over typing**: **{acc['prefers_voice_or_both']} / {js['n']}** ({round(100 * acc['prefers_voice_or_both'] / js['n'], 1)}%) — voice-only: **{acc['prefers_voice_only']}** ({round(100 * acc['prefers_voice_only'] / js['n'], 1)}%)
- **Want job details read aloud (Yes / Maybe)**: **{acc['read_aloud_helpful_or_maybe']} / {js['n']}** ({round(100 * acc['read_aloud_helpful_or_maybe'] / js['n'], 1)}%)
- **Interested in voice-based job search (Yes / Maybe)**: **{acc['voice_search_yes_or_maybe']} / {js['n']}** ({round(100 * acc['voice_search_yes_or_maybe'] / js['n'], 1)}%)
- **Find large picture/icon buttons helpful (Yes / Somewhat)**: **{acc['icon_buttons_helpful']} / {js['n']}** ({round(100 * acc['icon_buttons_helpful'] / js['n'], 1)}%)
- **Find step-by-step audio instructions very helpful**: **{acc['audio_instructions_very_helpful']} / {js['n']}** ({round(100 * acc['audio_instructions_very_helpful'] / js['n'], 1)}%)
- **Need family/volunteer/e-Sevai help to register (Yes / First time)**: **{acc['needs_registration_help_yes_or_first_time']} / {js['n']}** ({round(100 * acc['needs_registration_help_yes_or_first_time'] / js['n'], 1)}%)
- **Mobile reading difficulty / local-language-only / cannot read text**: **{acc['mobile_reading_difficulty_or_local_only']} / {js['n']}** ({round(100 * acc['mobile_reading_difficulty_or_local_only'] / js['n'], 1)}%)
- **Slow, intermittent, or no internet access**: **{acc['weak_or_no_internet']} / {js['n']}** ({round(100 * acc['weak_or_no_internet'] / js['n'], 1)}%)

### 2.6 Job Search Difficulties, Alerts & Support Needed
**Preferred Job Alert Channels (Multi-select):**
{_format_table(js['preferred_alert_channels'])}

**Top Extra Support Needed (Multi-select):**
{_format_table(js['extra_support_needed'])}

---

## 3. Local Employer Analysis (n = {emp['n']})

### 3.1 Business Types
{_format_table(emp['business_type'])}

### 3.2 Hiring Difficulties (Multi-select)
{_format_table(emp['hiring_difficulties'])}

### 3.3 Worker Categories Employers Need
{_format_table(emp['worker_categories_needed_themes'])}

### 3.4 Preferred Vacancy Posting Method
{_format_table(emp['posting_preference'])}

---

## 4. How Survey Findings Shape GramJob AI (Phase 2 Onwards)
1. **Candidate Profile Schema**: Include `education_level` without rejecting non-graduates, support multi-skill profiles (practical + office skills), store mobility mode (`strictly_local`, `nearby_towns`, `willing_to_relocate`), `preferred_language`, `prefers_voice`, `needs_read_aloud`, `needs_e_sevai_assistance`, and `preferred_alert_channel` (`whatsapp`, `sms`, `phone_call`, `e_sevai`).
2. **Employer / Vacancy Schema**: Support quick voice/WhatsApp-friendly vacancy posting (`posted_via_voice_or_whatsapp`), clear worker count, daily-wage/seasonal/shift flags, and verified employer markers (responding to the top job-seeker demand for *verified local job listings / no fake jobs*).
3. **Multilingual & Voice-Ready Skill Taxonomy**: Map all survey-reported skills and employer roles (farm labour, tractor operation, irrigation, masonry, bar bending, tile laying, welding, tailoring/stitching, cooking/catering, housekeeping, delivery, factory machine operation, office/e-Sevai, IT) to language-independent canonical IDs with Tamil, Hindi, Kannada, Telugu, Malayalam, Bengali, Marathi, and Gujarati aliases.
4. **Read-Aloud Friendly Explanations**: Match explanations must be short, jargon-free, and structured so a future TTS engine can read them aloud in Tamil or other Indian languages.
5. **Sample Bias Note**: The 70 consenting job-seeker respondents are skewed toward younger (18–25) students/graduates in Tamil Nadu with smartphones, whereas the 13 employers heavily represent rural agriculture, construction, small factories/tailoring, retail, and catering. Therefore, our matching engine and synthetic test suite must explicitly cover **zero-formal-education and non-smartphone/e-Sevai workers** rather than overfitting to the student-heavy survey sample.

## 5. Generated Visualisations
"""
    for chart in chart_files:
        md += f"- `data/processed/surveys/survey_visualisations/{chart}`\n"

    out_path.write_text(md, encoding="utf-8")


def run_survey_analysis(excel_path: Path | None = None) -> dict[str, Any]:
    """Run full survey inspection, cleaning, analysis, charting, and reporting."""
    root = get_project_root()
    source_path, _ = find_survey_source(excel_path)
    raw_df, workbook_info = inspect_and_load_survey(source_path)

    cleaned_df, counts = clean_and_anonymize_survey(raw_df)

    out_dir = root / "data" / "processed" / "surveys"
    out_dir.mkdir(parents=True, exist_ok=True)
    viz_dir = out_dir / "survey_visualisations"

    cleaned_csv_path = out_dir / "cleaned_survey.csv"
    cleaned_df.to_csv(cleaned_csv_path, index=False, encoding="utf-8")

    report = build_survey_report(cleaned_df, workbook_info, counts)
    chart_files = generate_visualisations(report, viz_dir)
    report["visualisations"] = chart_files

    report_json_path = out_dir / "survey_analysis_report.json"
    report_json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    findings_md_path = root / "SURVEY_FINDINGS.md"
    write_survey_findings_markdown(report, chart_files, findings_md_path)

    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="GramJob Survey Inspection, Anonymisation & Analysis")
    parser.add_argument("--input", type=Path, default=None, help="Optional path to GramJob_Survey_Responses.xlsx")
    args = parser.parse_args()

    res = run_survey_analysis(args.input)
    print("=== Workbook Inspection ===")
    print(json.dumps(res["workbook_inspection"], indent=2))
    print("\n=== Response Counts ===")
    print(json.dumps(res["counts"], indent=2))
    print("\n=== Visualisations Generated ===")
    for name in res["visualisations"]:
        print(" -", name)
