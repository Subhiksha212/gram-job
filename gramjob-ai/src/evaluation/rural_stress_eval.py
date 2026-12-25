"""Phase 5: Clearly labelled synthetic rural, multilingual, and accessibility stress-test suite.

Covers all 12 GramJob categories (11 matched via private matcher + 1 via separate
GovernmentGuidanceService), 8 regional Indian languages, zero-formal-education workers,
limited experience, incomplete profiles, non-smartphone / e-Sevai-assisted users,
no-match scenarios, and mobility/salary constraints.

Strict governance:
- Every record is tagged `is_synthetic=True` and `data_origin="synthetic_gramjob_stress_v1"`.
- Never presented as real-world placement accuracy.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.evaluation.ranking_metrics import ndcg_at_k, precision_at_k, recall_at_k
from src.government.guidance import GovernmentGuidanceService, VerifiedGovtNotification
from src.preprocessing.generate_synthetic_rural import _make_candidate, _make_job
from src.preprocessing.schemas import CandidateProfile, JobVacancy


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def build_synthetic_stress_suite() -> dict[str, Any]:
    """Create multi-job-per-category synthetic stress suite with 8 Indian languages & fairness cases."""
    jobs = [
        # Agriculture & farming (2 relevant + varied locations)
        _make_job("STR_JOB_AG1", "Paddy Harvesting & Irrigation Worker", "Daily wage farm worker for paddy harvesting, weeding, and irrigation.", "Agriculture and farming", ["harvesting", "irrigation", "farming"], "none", False, 0.0, "Cauvery Delta Farmers Co-op", "Gingee", "Villupuram", "Tamil Nadu", "604202", None, 650, "daily_wage", "6 AM - 2 PM", ["Tamil"]),
        _make_job("STR_JOB_AG2", "Tractor & Farm Machinery Operator", "Operate tractor and rotavator for seasonal land preparation.", "Agriculture and farming", ["tractor operator", "farming"], "none", False, 1.0, "Kaveri Agro Farms", "Tindivanam", "Villupuram", "Tamil Nadu", "604001", None, 800, "contract", "7 AM - 3 PM", ["Tamil"]),
        # Construction & daily wage (2 jobs)
        _make_job("STR_JOB_CO1", "Building Mason & Brickwork Helper", "Brickwork, plastering, and site cleaning daily wage construction work.", "Construction and daily-wage work", ["mason", "brickwork", "site cleaning"], "none", False, 0.5, "Sri Murugan Builders", "Kannalam", "Villupuram", "Tamil Nadu", "604204", None, 800, "daily_wage", "8 AM - 5 PM", ["Tamil"]),
        _make_job("STR_JOB_CO2", "House Wiring & Plumbing Technician", "Residential electrical wiring and plumbing pipe fitting.", "Construction and daily-wage work", ["electrical", "plumbing"], "none", False, 1.0, "Deccan Contractors", "Nagpur", "Nagpur", "Maharashtra", "440001", 18000, None, "full_time", "9 AM - 6 PM", ["Marathi", "Hindi"]),
        # Hotel & catering (2 jobs)
        _make_job("STR_JOB_HO1", "Dhaba & Hotel Cook", "Prepare meals, rotis, and curries for highway hotel.", "Hotel and catering", ["cook", "catering"], "none", False, 1.0, "Annapoorna Highway Hotel", "Dharmapuri", "Dharmapuri", "Tamil Nadu", "636701", 17000, None, "full_time", "7 AM - 4 PM", ["Hindi", "Tamil"]),
        _make_job("STR_JOB_HO2", "Catering Kitchen Helper & Server", "Assist head cook and serve food at functions.", "Hotel and catering", ["kitchen helper", "hotel server", "catering"], "none", False, 0.0, "Malabar Catering Guild", "Thrissur", "Thrissur", "Kerala", "680001", 13000, None, "temporary", "8 AM - 6 PM", ["Malayalam"]),
        # Household & domestic work (2 jobs)
        _make_job("STR_JOB_HD1", "Home Care & Domestic Housekeeping", "House cleaning, sweeping, and elder care assistance.", "Household and domestic work", ["housekeeping", "house cleaning", "elder care"], "none", False, 0.0, "Verified Family Residence", "Nagercoil", "Kanyakumari", "Tamil Nadu", "629001", 11500, None, "full_time", "8 AM - 4 PM", ["Tamil"]),
        _make_job("STR_JOB_HD2", "Part-Time Childcare & Domestic Helper", "Morning domestic help and childcare support.", "Household and domestic work", ["childcare", "domestic help"], "none", False, 0.0, "Verified Local Household", "Surat", "Surat", "Gujarat", "395003", 9500, None, "part_time", "8 AM - 1 PM", ["Gujarati"]),
        # Factory & manufacturing (2 jobs)
        _make_job("STR_JOB_FA1", "Garment Factory Packaging & QC Helper", "Fold, inspect, and pack finished cotton shirts.", "Factory and manufacturing", ["packaging", "quality check", "factory"], "none", False, 0.0, "Bengal Loom Works", "Howrah", "Howrah", "West Bengal", "711101", 13500, None, "full_time", "9 AM - 6 PM", ["Bengali"]),
        _make_job("STR_JOB_FA2", "CNC & Machine Operator", "Operate workshop lathe and metal assembly unit.", "Factory and manufacturing", ["machine operator", "welder"], "iti_diploma", False, 2.0, "Precision Auto Parts", "Bengaluru", "Bengaluru Urban", "Karnataka", "560058", 22000, None, "permanent", "8 AM - 5 PM", ["Kannada", "Tamil"]),
        # Driving & delivery (2 jobs)
        _make_job("STR_JOB_DR1", "Local Two-Wheeler Grocery Delivery Rider", "Deliver groceries and parcels within town limits.", "Driving and delivery", ["delivery", "two wheeler", "driving"], "none", False, 0.0, "Nellai Express", "Tirunelveli", "Tirunelveli", "Tamil Nadu", "627001", 16000, None, "part_time", "4 PM - 9 PM", ["Tamil"]),
        _make_job("STR_JOB_DR2", "Auto & Light Commercial Van Driver", "Local goods transport and shop delivery driving.", "Driving and delivery", ["auto driver", "van driver", "loading"], "none", False, 1.0, "Vellore Traders", "Vellore", "Vellore", "Tamil Nadu", "632001", 18500, None, "full_time", "8 AM - 6 PM", ["Tamil"]),
        # Tailoring & handicrafts (2 jobs)
        _make_job("STR_JOB_TA1", "Garment Tailor & Stitching Operator", "Operate sewing machine for cotton garments.", "Tailoring and handicrafts", ["tailoring", "stitching", "sewing machine"], "none", False, 0.5, "Kongu Garments", "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 15000, None, "full_time", "9 AM - 6 PM", ["Tamil"]),
        _make_job("STR_JOB_TA2", "Handloom Weaving & Embroidery Artisan", "Traditional handloom weaving and embroidery piecework.", "Tailoring and handicrafts", ["weaving", "embroidery", "handicrafts"], "none", False, 1.0, "Kanchipuram Weavers Society", "Kanchipuram", "Kanchipuram", "Tamil Nadu", "631501", 14500, None, "contract", "9 AM - 5 PM", ["Tamil"]),
        # Retail & sales (1 job)
        _make_job("STR_JOB_RE1", "Supermarket Counter Billing & Sales Helper", "Assist walk-in shoppers and manage billing counter.", "Retail and sales", ["shop sales", "billing", "store helper"], "middle_or_high_school", False, 0.0, "Meenakshi Bazaar", "Madurai", "Madurai", "Tamil Nadu", "625001", 11000, None, "part_time", "4 PM - 9 PM", ["Tamil", "English"]),
        # Healthcare support (1 job)
        _make_job("STR_JOB_HC1", "Clinic Ward & Patient Care Assistant", "Support nurses with patient care and ward hygiene.", "Healthcare and support services", ["patient care", "nursing", "hospital"], "middle_or_high_school", False, 0.5, "Simhapuri Care Clinic", "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 15000, None, "full_time", "8 AM - 5 PM", ["Telugu"]),
        # Office & administration (1 job)
        _make_job("STR_JOB_OF1", "e-Sevai & Citizen Data Entry Assistant", "Help villagers fill online forms and maintain Excel records.", "Office and administration", ["e-sevai", "data entry", "excel"], "higher_secondary", False, 0.0, "Delta Citizen CSC", "Kumbakonam", "Thanjavur", "Tamil Nadu", "612001", 14500, None, "contract", "9:30 AM - 5:30 PM", ["Tamil", "English"], posted_via_voice=False),
        # IT & software (1 job)
        _make_job("STR_JOB_IT1", "Junior Backend Python Developer", "Build FastAPI REST services and PostgreSQL queries.", "IT and software", ["Python", "FastAPI", "SQL", "backend"], "graduate", True, 1.0, "Chola Tech", "Chennai", "Chennai", "Tamil Nadu", "600028", 40000, None, "full_time", "9:30 AM - 6:30 PM", ["English"], posted_via_voice=False),
    ]

    candidates = [
        # 1. No formal education, non-smartphone, e-Sevai assisted, Tamil farmer
        _make_candidate("STR_CAND_AG", "none", ["விவசாயம்", "அறுவடை", "நீர்ப்பாசனம்"], [], 0.5, "Farm helper", ["Agriculture and farming"], ["daily_wage"], 14000, "Gingee", "Villupuram", "Tamil Nadu", "604202", 15, "nearby_towns", ["Tamil"], False, True, True, True, "e_sevai"),
        # 2. No formal education, daily-wage mason (Kannalam)
        _make_candidate("STR_CAND_CO", "none", ["கொத்தனார்", "brickwork", "site cleaning"], [], 4.0, "Mason", ["Construction and daily-wage work"], ["daily_wage"], 18000, "Kannalam", "Villupuram", "Tamil Nadu", "604204", 15, "strictly_local", ["Tamil"], False, True, True, True, "sms"),
        # 3. Hindi-only cook (no formal degree)
        _make_candidate("STR_CAND_HO_HI", "none", ["खाना बनाना", "रसोइया"], [], 2.0, "रसोइया", ["Hotel and catering"], ["full_time"], 16000, "Dharmapuri", "Dharmapuri", "Tamil Nadu", "636701", 20, "nearby_towns", ["Hindi"], False),
        # 4. Malayalam catering helper, limited experience (0.0 yrs)
        _make_candidate("STR_CAND_HO_ML", "primary", ["പാചകം", "ഹോട്ടൽ ജോലി"], [], 0.0, None, ["Hotel and catering"], ["temporary"], 12000, "Thrissur", "Thrissur", "Kerala", "680001", 15, "nearby_towns", ["Malayalam"], False),
        # 5. Gujarati domestic care worker, incomplete profile (no category/salary/PIN)
        _make_candidate("STR_CAND_HD_GU", "none", ["ઘરકામ", "સારસંભાળ"], [], 1.0, None, [], [], None, "Surat", "Surat", "Gujarat", None, None, "strictly_local", ["Gujarati"], False),
        # 6. Bengali factory packaging worker, no certificates
        _make_candidate("STR_CAND_FA_BN", "primary", ["প্যাকেজিং", "কারখানার কাজ"], [], 1.5, "Factory packer", ["Factory and manufacturing"], ["full_time"], 13000, "Howrah", "Howrah", "West Bengal", "711101", 15, "nearby_towns", ["Bengali"], False),
        # 7. Marathi electrical & plumbing worker
        _make_candidate("STR_CAND_CO_MR", "middle_or_high_school", ["इलेक्ट्रिशियन", "प्लंबर"], [], 2.0, "Wireman", ["Construction and daily-wage work"], ["full_time"], 17000, "Nagpur", "Nagpur", "Maharashtra", "440001", 20, "nearby_towns", ["Marathi"], False),
        # 8. Tamil delivery rider seeking part-time work
        _make_candidate("STR_CAND_DR_TA", "higher_secondary", ["டெலிவரி", "வாகனம் ஓட்டுதல்"], [], 0.5, None, ["Driving and delivery"], ["part_time"], 14000, "Tirunelveli", "Tirunelveli", "Tamil Nadu", "627001", 15, "nearby_towns", ["Tamil"], False),
        # 9. Tamil-only tailor, no formal education
        _make_candidate("STR_CAND_TA_TA", "none", ["தையல்", "நெசவு"], [], 3.0, "தையல்காரர்", ["Tailoring and handicrafts"], ["full_time", "contract"], 14000, "Tiruppur", "Tiruppur", "Tamil Nadu", "641601", 30, "nearby_towns", ["Tamil"], False),
        # 10. Kannada factory technician willing to relocate
        _make_candidate("STR_CAND_FA_KN", "iti_diploma", ["ಯಂತ್ರ ನಿರ್ವಾಹಕ", "welder"], [], 3.0, "Machinist", ["Factory and manufacturing"], ["permanent", "full_time"], 21000, "Hosadurga", "Chitradurga", "Karnataka", "577527", 300, "willing_to_relocate", ["Kannada"], True),
        # 11. Telugu healthcare support worker
        _make_candidate("STR_CAND_HC_TE", "middle_or_high_school", ["ఆరోగ్య సేవ", "నర్సింగ్"], [], 1.0, "Ward helper", ["Healthcare and support services"], ["full_time"], 14500, "Nellore", "SPSR Nellore", "Andhra Pradesh", "524001", 20, "nearby_towns", ["Telugu"], False),
        # 12. Retail part-time student
        _make_candidate("STR_CAND_RE", "higher_secondary", ["shop sales", "billing"], [], 0.0, None, ["Retail and sales"], ["part_time"], 10000, "Madurai", "Madurai", "Tamil Nadu", "625001", 15, "nearby_towns", ["Tamil", "English"], False),
        # 13. Office / e-Sevai assistant
        _make_candidate("STR_CAND_OF", "higher_secondary", ["கணினி", "e-sevai", "data entry"], ["excel"], 1.0, "CSC trainee", ["Office and administration"], ["contract", "full_time"], 14000, "Kumbakonam", "Thanjavur", "Tamil Nadu", "612001", 15, "nearby_towns", ["Tamil", "English"], False),
        # 14. IT graduate
        _make_candidate("STR_CAND_IT", "graduate", [], ["Python", "FastAPI", "SQL", "backend"], 1.5, "Junior Dev", ["IT and software"], ["full_time"], 38000, "Chennai", "Chennai", "Tamil Nadu", "600028", 30, "nearby_towns", ["English", "Tamil"], False, False, False, False),
    ]

    expected_relevant: dict[str, set[str]] = {
        "STR_CAND_AG": {"STR_JOB_AG1", "STR_JOB_AG2"},
        "STR_CAND_CO": {"STR_JOB_CO1"},
        "STR_CAND_HO_HI": {"STR_JOB_HO1", "STR_JOB_HO2"},
        "STR_CAND_HO_ML": {"STR_JOB_HO2", "STR_JOB_HO1"},
        "STR_CAND_HD_GU": {"STR_JOB_HD2", "STR_JOB_HD1"},
        "STR_CAND_FA_BN": {"STR_JOB_FA1"},
        "STR_CAND_CO_MR": {"STR_JOB_CO2"},
        "STR_CAND_DR_TA": {"STR_JOB_DR1", "STR_JOB_DR2"},
        "STR_CAND_TA_TA": {"STR_JOB_TA1", "STR_JOB_TA2"},
        "STR_CAND_FA_KN": {"STR_JOB_FA2"},
        "STR_CAND_HC_TE": {"STR_JOB_HC1"},
        "STR_CAND_RE": {"STR_JOB_RE1"},
        "STR_CAND_OF": {"STR_JOB_OF1"},
        "STR_CAND_IT": {"STR_JOB_IT1"},
    }

    out_path = get_project_root() / "data" / "synthetic" / "synthetic_stress_suite.json"
    payload = {
        "is_synthetic": True,
        "data_origin": "synthetic_gramjob_stress_v1",
        "jobs": jobs,
        "candidates": candidates,
        "expected_relevant": {k: sorted(v) for k, v in expected_relevant.items()},
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def evaluate_stress_suite(matchers: list[tuple[str, Any]]) -> dict[str, Any]:
    """Evaluate all matchers on the multi-sector, 8-language synthetic stress suite."""
    suite = build_synthetic_stress_suite()
    jobs = [JobVacancy(**j) for j in suite["jobs"]]
    candidates = [CandidateProfile(**c) for c in suite["candidates"]]
    cand_map = {c.candidate_id: c for c in candidates}
    expected = {k: set(v) for k, v in suite["expected_relevant"].items()}

    # Define fairness & accessibility subgroups
    subgroups = {
        "overall_14_rural_and_urban_profiles": set(cand_map.keys()),
        "no_formal_education": {cid for cid, c in cand_map.items() if c.education_level == "none"},
        "limited_experience_le_0_5_yrs": {cid for cid, c in cand_map.items() if c.experience_years <= 0.5},
        "regional_indian_languages_8_langs": {
            cid for cid, c in cand_map.items()
            if any(lang in {"Tamil", "Hindi", "Telugu", "Kannada", "Malayalam", "Bengali", "Marathi", "Gujarati"} for lang in c.preferred_languages)
            and any(not s.isascii() for s in c.practical_skills)
        },
        "non_smartphone_e_sevai_assisted": {cid for cid, c in cand_map.items() if c.needs_e_sevai_assistance},
        "incomplete_profile": {"STR_CAND_HD_GU"},
    }

    report: dict[str, Any] = {}
    for m_name, matcher in matchers:
        sub_res: dict[str, Any] = {}
        for s_name, cids in subgroups.items():
            p1s, p3s, p5s, r5s, ndcg5s = [], [], [], [], []
            for cid in sorted(cids):
                rel_ids = expected[cid]
                recs = matcher.recommend_jobs_for_candidate(
                    cand_map[cid], jobs, top_k=5, reference_date=date(2026, 12, 25)
                )
                rels = [1.0 if r.job_id in rel_ids else 0.0 for r in recs]
                full_rels = rels + [0.0] * max(0, len(rel_ids) - sum(int(x) for x in rels))
                p1s.append(precision_at_k(rels, k=1))
                p3s.append(precision_at_k(rels, k=3))
                p5s.append(precision_at_k(rels, k=5))
                r5s.append(recall_at_k(rels, len(rel_ids), k=5))
                ndcg5s.append(ndcg_at_k(full_rels, k=5))
            sub_res[s_name] = {
                "n": len(cids),
                "precision_at_1": round(float(np.mean(p1s)), 4),
                "precision_at_3": round(float(np.mean(p3s)), 4),
                "precision_at_5": round(float(np.mean(p5s)), 4),
                "recall_at_5": round(float(np.mean(r5s)), 4),
                "ndcg_at_5": round(float(np.mean(ndcg5s)), 4),
            }
        report[m_name] = sub_res

    # Verify separate Government Guidance module behavior (Category 12)
    govt_service = GovernmentGuidanceService()
    empty_resp = govt_service.check_eligibility(cand_map["STR_CAND_OF"], [], candidate_age=21)
    sample_verified_notice = VerifiedGovtNotification(
        notification_id="TEST_GOVT_REF_01",
        title="Sample Reference Official Notice (Verification Test Only)",
        issuing_authority="India Post (Schema Test)",
        min_education="middle_or_high_school",
        min_age=18,
        max_age=40,
        official_source_url="https://indiapostgdsonline.gov.in/",
        application_deadline="2027-02-28",
        verified_official=True,
    )
    unverified_domain_notice = sample_verified_notice.model_copy(
        update={"notification_id": "FAKE_DOMAIN", "official_source_url": "https://fake-jobs-blog.example.com/apply"}
    )
    govt_resp = govt_service.check_eligibility(
        cand_map["STR_CAND_OF"],
        [sample_verified_notice, unverified_domain_notice],
        candidate_age=21,
        reference_date=date(2026, 12, 25),
    )
    report["government_guidance_check"] = {
        "empty_feed_status": empty_resp.status,
        "official_portals_count": len(empty_resp.official_portals),
        "rejected_non_gov_domain": len(govt_resp.results) == 1 and govt_resp.results[0].notification_id == "TEST_GOVT_REF_01",
    }
    return report
