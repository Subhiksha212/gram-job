"""Skill and job-title normalizer mapping multilingual text into canonical GramJob IDs."""

from __future__ import annotations

from functools import lru_cache
import re
from typing import Iterable

from src.skills.taxonomy import (
    EMPLOYMENT_CATEGORIES,
    ROLE_RADAR_FAMILY_TO_CATEGORY,
    SKILL_TAXONOMY,
    SkillEntry,
)

# Pre-index aliases sorted longest-first with precompiled word-boundary regexes for ASCII aliases
def _compile_alias_pattern(alias: str) -> re.Pattern[str] | None:
    if alias.isascii() and alias.replace(" ", "").isalnum():
        return re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])")
    return None


_ALIAS_INDEX: list[tuple[str, re.Pattern[str] | None, SkillEntry]] = [
    (alias.lower(), _compile_alias_pattern(alias.lower()), entry)
    for alias, entry in sorted(
        [(a, e) for e in SKILL_TAXONOMY for a in e.aliases],
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
]
_SKILL_BY_ID: dict[str, SkillEntry] = {entry.skill_id: entry for entry in SKILL_TAXONOMY}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def _matches_alias(text: str, alias: str, pattern: re.Pattern[str] | None) -> bool:
    """Match precompiled boundary regex for ASCII aliases or substring for Unicode aliases."""
    if pattern is not None:
        return bool(pattern.search(text))
    return alias in text


@lru_cache(maxsize=8192)
def _normalize_skill_text_cached(raw_text: str) -> tuple[str, ...]:
    cleaned = _clean_text(raw_text)
    if not cleaned or cleaned in {"no specific skill yet", "none", "nil", "n/a"}:
        return ()

    matched_ids: list[str] = []
    seen: set[str] = set()
    for alias, pattern, entry in _ALIAS_INDEX:
        if entry.skill_id in seen:
            continue
        if _matches_alias(cleaned, alias, pattern):
            matched_ids.append(entry.skill_id)
            seen.add(entry.skill_id)
    return tuple(matched_ids)


def normalize_skill_text(raw_text: str) -> list[str]:
    """Extract canonical skill IDs from a single free-text skill or description string."""
    if not raw_text or not isinstance(raw_text, str):
        return []
    return list(_normalize_skill_text_cached(raw_text))


def normalize_skills_list(raw_skills: Iterable[str] | str | None) -> list[str]:
    """Normalize either a comma-separated string or a list of skill strings into unique canonical IDs."""
    if raw_skills is None:
        return []
    if isinstance(raw_skills, str):
        items = [raw_skills]
    else:
        items = [str(s) for s in raw_skills if s is not None]

    ordered: list[str] = []
    seen: set[str] = set()
    for item in items:
        for sid in normalize_skill_text(item):
            if sid not in seen:
                ordered.append(sid)
                seen.add(sid)
    return ordered


def get_skill_display_names(skill_ids: Iterable[str]) -> list[str]:
    """Return human-readable names for canonical skill IDs."""
    return [_SKILL_BY_ID[sid].canonical_name for sid in skill_ids if sid in _SKILL_BY_ID]


def infer_categories_from_skills(skill_ids: Iterable[str]) -> list[str]:
    """Infer ordered unique GramJob employment categories from canonical skill IDs."""
    categories: list[str] = []
    seen: set[str] = set()
    for sid in skill_ids:
        entry = _SKILL_BY_ID.get(sid)
        if entry and entry.category not in seen:
            categories.append(entry.category)
            seen.add(entry.category)
    return categories


def map_role_radar_to_category(
    role_family_hint: str | None,
    industry: str | None = None,
    title: str | None = None,
) -> str:
    """Map Role Radar metadata into GramJob's 12 categories, prioritizing title & role family over employer industry."""
    title_low = (title or "").strip().lower()

    # 1. Explicit job title / role responsibilities take highest priority
    if any(k in title_low for k in ("software", "frontend", "front-end", "backend", "back-end", "fullstack", "full-stack", "devops", "sre", "data scientist", "data engineer", "ml engineer", "android", "ios", "flutter", "programmer", "web developer", "mobile developer")):
        return "IT and software"
    if any(k in title_low for k in ("nurse", "ward assistant", "patient care", "pharmac", "doctor", "lab technician", "medical", "healthcare")):
        return "Healthcare and support services"
    if any(k in title_low for k in ("tailor", "stitcher", "weaver", "embroidery", "handicraft")):
        return "Tailoring and handicrafts"
    if any(k in title_low for k in ("mason", "brickwork", "carpenter", "plumber", "electrician", "painter", "construction")):
        return "Construction and daily-wage work"
    if any(k in title_low for k in ("farm", "agriculture", "tractor", "harvest", "irrigation", "dairy")):
        return "Agriculture and farming"
    if any(k in title_low for k in ("cook", "chef", "catering", "waiter", "kitchen", "hotel")):
        return "Hotel and catering"
    if any(k in title_low for k in ("housekeeping", "domestic", "maid", "elder care", "childcare")):
        return "Household and domestic work"
    if any(k in title_low for k in ("driver", "delivery", "courier", "rider")):
        return "Driving and delivery"
    if any(k in title_low for k in ("cnc", "machinist", "machine operator", "welder", "fitter", "packer", "packaging", "assembler")):
        return "Factory and manufacturing"
    if any(k in title_low for k in ("cashier", "shop sales", "retail", "store helper", "sales executive", "account executive")):
        return "Retail and sales"

    # 2. Role Radar `role_family_hint` overrides company industry (e.g. SWE working at an auto factory)
    if role_family_hint:
        mapped = ROLE_RADAR_FAMILY_TO_CATEGORY.get(role_family_hint.strip().lower())
        if mapped in EMPLOYMENT_CATEGORIES:
            return mapped

    # 3. Fallback to employer industry only when title & role family did not identify the role
    ind_low = (industry or "").strip().lower()
    if any(k in ind_low for k in ("hospital", "health care", "medical", "clinic", "pharma")):
        return "Healthcare and support services"
    if any(k in ind_low for k in ("retail", "supermarket", "e-commerce", "consumer goods")):
        return "Retail and sales"
    if any(k in ind_low for k in ("manufacturing", "automotive", "machinery", "industrial", "textile")):
        return "Factory and manufacturing"
    if any(k in ind_low for k in ("hospitality", "hotel", "restaurant", "food")):
        return "Hotel and catering"
    if any(k in ind_low for k in ("logistics", "transportation", "delivery", "supply chain")):
        return "Driving and delivery"
    if any(k in ind_low for k in ("construction", "civil", "real estate")):
        return "Construction and daily-wage work"
    if any(k in ind_low for k in ("agriculture", "farming", "dairy")):
        return "Agriculture and farming"
    if any(k in ind_low for k in ("government", "public administration")):
        return "Government employment"

    return "Office and administration"
