# GramJob Field Survey Findings (`SURVEY_FINDINGS.md`)

> **Data Governance:** Survey data is anonymised (timestamps reduced to date, potential phone/email/ID patterns scrubbed), separated into job-seeker and employer slices, and **kept strictly separate** from public training datasets (`role-radar-dataset`), synthetic datasets, and model evaluation labels.

## 1. Workbook & Consent Summary
- **Source inspected**: `survey_raw_from_attachment.json` (`attachment_snapshot_json`)
- **Sheet name(s)**: `Form Responses 1`
- **Total columns**: `38`
- **Total raw submissions**: **85**
- **Excluded (did not consent to participate)**: **2** (2.4%)
- **Total consenting responses retained**: **83**
  - **Job seekers / Workers / Students**: **70** (84.3% of consenting)
  - **Local employers / Business owners / Contractors**: **13** (15.7% of consenting)

---

## 2. Job Seeker Analysis (n = 70)

### 2.1 Education Level & Employment Status
| Category | Count | % |
|---|---:|---:|
| College graduate or above | 38 | 54.3% |
| Higher secondary (11th – 12th standard) | 27 | 38.6% |
| ITI / Diploma | 4 | 5.7% |
| Middle or High school (6th – 10th standard) | 1 | 1.4% |

**Current Employment Status:**
| Category | Count | % |
|---|---:|---:|
| Student | 47 | 67.1% |
| Full-time worker (looking for a better job) | 11 | 15.7% |
| Currently unemployed and looking for work | 8 | 11.4% |
| Part-time worker | 2 | 2.9% |
| Self-employed / Homemaker looking for extra income | 1 | 1.4% |
| Daily wage / Seasonal worker | 1 | 1.4% |

### 2.2 Skills Reported (Multi-select)
| Category | Count | % |
|---|---:|---:|
| Computer / Office work | 42 | 60.0% |
| Cooking / Catering / Household work | 23 | 32.9% |
| Electrical / Plumbing / Repair work | 12 | 17.1% |
| Tailoring / Handicrafts / Weaving | 12 | 17.1% |
| Farming / Agriculture | 10 | 14.3% |
| Driving (auto, car, lorry, tractor) | 9 | 12.9% |
| Shop sales / Delivery | 8 | 11.4% |
| Construction / Masonry / Painting | 5 | 7.1% |
| No specific skill yet | 4 | 5.7% |
| Other: It and core engineer | 1 | 1.4% |
| Other: Software developer engineer | 1 | 1.4% |
| Other: Dancing | 1 | 1.4% |
| Other: singing | 1 | 1.4% |
| Other: hosting | 1 | 1.4% |
| Other: Medical field | 1 | 1.4% |

### 2.3 Preferred Job Types & Sectors
**Preferred Job Type:**
| Category | Count | % |
|---|---:|---:|
| Full-time job | 43 | 61.4% |
| Work from home / Village-based self-employment | 12 | 17.1% |
| Part-time job | 10 | 14.3% |
| Daily wage work | 5 | 7.1% |

**Preferred Sectors (Multi-select):**
| Category | Count | % |
|---|---:|---:|
| Office / Computer / e-Sevai related work | 43 | 61.4% |
| Local shops, markets, and delivery | 11 | 15.7% |
| Any available local job | 9 | 12.9% |
| Agriculture and dairy | 8 | 11.4% |
| Manufacturing / Factory work | 8 | 11.4% |
| Domestic help and care work | 6 | 8.6% |
| Construction and skilled trades | 5 | 7.1% |
| Tailoring and small cottage industries | 5 | 7.1% |

### 2.4 Mobility & Locations
**Local Work vs. Relocation Preference:**
| Category | Count | % |
|---|---:|---:|
| Yes, but willing to travel to nearby towns | 35 | 50.0% |
| Yes, strictly near my village | 18 | 25.7% |
| No, willing to relocate to a city | 17 | 24.3% |

**Reported Location Regions (aggregated from free-text Village/Town entries):**
| Category | Count | % |
|---|---:|---:|
| Chennai / Metro Surroundings | 17 | 24.3% |
| Villupuram / Gingee / Melmalaiyanur Region | 8 | 11.4% |
| Southern Tamil Nadu (Madurai/Tirunelveli/Kanyakumari/Sivaganga/Ramnad) | 8 | 11.4% |
| Generic/Placeholder entry | 7 | 10.0% |
| Dharmapuri / Krishnagiri Region | 6 | 8.6% |
| Cauvery Delta (Thanjavur/Tiruvarur/Kumbakonam) | 5 | 7.1% |
| Vellore / Tirupattur Region | 4 | 5.7% |
| Kanchipuram / Chengalpattu Region | 4 | 5.7% |
| Karnataka (Mangalore / Hosadurga) | 2 | 2.9% |
| Other (Oosikalmedu village) | 1 | 1.4% |
| Other (Mullipattu) | 1 | 1.4% |
| Other (SUNDAKAPATTY) | 1 | 1.4% |
| Kallakurichi | 1 | 1.4% |
| Other (Pudhupattinam) | 1 | 1.4% |
| Other (Dusi) | 1 | 1.4% |

### 2.5 Language, Voice, Literacy & Assisted-Registration Needs
- **Preferred language**:
| Category | Count | % |
|---|---:|---:|
| English | 50 | 71.4% |
| Tamil | 19 | 27.1% |
| Kannada | 1 | 1.4% |
- **Prefer speaking (voice) or both over typing**: **56 / 70** (80.0%) — voice-only: **33** (47.1%)
- **Want job details read aloud (Yes / Maybe)**: **60 / 70** (85.7%)
- **Interested in voice-based job search (Yes / Maybe)**: **60 / 70** (85.7%)
- **Find large picture/icon buttons helpful (Yes / Somewhat)**: **62 / 70** (88.6%)
- **Find step-by-step audio instructions very helpful**: **50 / 70** (71.4%)
- **Need family/volunteer/e-Sevai help to register (Yes / First time)**: **38 / 70** (54.3%)
- **Mobile reading difficulty / local-language-only / cannot read text**: **14 / 70** (20.0%)
- **Slow, intermittent, or no internet access**: **20 / 70** (28.6%)

### 2.6 Job Search Difficulties, Alerts & Support Needed
**Preferred Job Alert Channels (Multi-select):**
| Category | Count | % |
|---|---:|---:|
| WhatsApp message (text or voice note) | 47 | 67.1% |
| SMS text message | 34 | 48.6% |
| Direct phone call | 29 | 41.4% |
| Help / notice through e-Sevai centre or volunteer | 9 | 12.9% |

**Top Extra Support Needed (Multi-select):**
| Category | Count | % |
|---|---:|---:|
| Verified local job listings (no fake jobs) | 50 | 71.4% |
| Help preparing simple job profiles / applications | 24 | 34.3% |
| Short skill-training programs | 14 | 20.0% |
| Guidance on fair wages | 12 | 17.1% |
| Transport information to workplaces | 12 | 17.1% |

---

## 3. Local Employer Analysis (n = 13)

### 3.1 Business Types
| Category | Count | % |
|---|---:|---:|
| Agriculture / Farm | 3 | 23.1% |
| Shop / Retail / Delivery | 3 | 23.1% |
| Small factory / Workshop / Tailoring | 3 | 23.1% |
| Hotel / Catering / Household services | 2 | 15.4% |
| Construction / Contracting | 2 | 15.4% |

### 3.2 Hiring Difficulties (Multi-select)
| Category | Count | % |
|---|---:|---:|
| Finding workers quickly when needed | 10 | 76.9% |
| Finding workers with the right skills | 9 | 69.2% |
| Workers dropping out or irregular attendance | 7 | 53.8% |
| Reaching people outside my personal contacts | 3 | 23.1% |
| No major difficulties | 1 | 7.7% |

### 3.3 Worker Categories Employers Need
| Category | Count | % |
|---|---:|---:|
| Retail / Delivery / Store & Loading helpers | 5 | 38.5% |
| Agriculture / Farm labour & tractor operators | 4 | 30.8% |
| Factory / Workshop / Tailoring / Packaging | 4 | 30.8% |
| Hotel / Catering / Kitchen / Housekeeping | 3 | 23.1% |
| Construction & skilled trades (mason/carpenter/plumber/electrician/welder) | 2 | 15.4% |
| Unspecified / General (Honest man) | 1 | 7.7% |
| Unspecified / General (Yes) | 1 | 7.7% |
| Unspecified / General (Any work) | 1 | 7.7% |

### 3.4 Preferred Vacancy Posting Method
| Category | Count | % |
|---|---:|---:|
| Through a simple voice message in Tamil / local language | 9 | 69.2% |
| Through an easy mobile app form | 3 | 23.1% |
| Through a WhatsApp message or phone call | 1 | 7.7% |

---

## 4. How Survey Findings Shape GramJob AI (Phase 2 Onwards)
1. **Candidate Profile Schema**: Include `education_level` without rejecting non-graduates, support multi-skill profiles (practical + office skills), store mobility mode (`strictly_local`, `nearby_towns`, `willing_to_relocate`), `preferred_language`, `prefers_voice`, `needs_read_aloud`, `needs_e_sevai_assistance`, and `preferred_alert_channel` (`whatsapp`, `sms`, `phone_call`, `e_sevai`).
2. **Employer / Vacancy Schema**: Support quick voice/WhatsApp-friendly vacancy posting (`posted_via_voice_or_whatsapp`), clear worker count, daily-wage/seasonal/shift flags, and verified employer markers (responding to the top job-seeker demand for *verified local job listings / no fake jobs*).
3. **Multilingual & Voice-Ready Skill Taxonomy**: Map all survey-reported skills and employer roles (farm labour, tractor operation, irrigation, masonry, bar bending, tile laying, welding, tailoring/stitching, cooking/catering, housekeeping, delivery, factory machine operation, office/e-Sevai, IT) to language-independent canonical IDs with Tamil, Hindi, Kannada, Telugu, Malayalam, Bengali, Marathi, and Gujarati aliases.
4. **Read-Aloud Friendly Explanations**: Match explanations must be short, jargon-free, and structured so a future TTS engine can read them aloud in Tamil or other Indian languages.
5. **Sample Bias Note**: The 70 consenting job-seeker respondents are skewed toward younger (18–25) students/graduates in Tamil Nadu with smartphones, whereas the 13 employers heavily represent rural agriculture, construction, small factories/tailoring, retail, and catering. Therefore, our matching engine and synthetic test suite must explicitly cover **zero-formal-education and non-smartphone/e-Sevai workers** rather than overfitting to the student-heavy survey sample.

## 5. Generated Visualisations
- `data/processed/surveys/survey_visualisations/01_consent_and_respondent_groups.png`
- `data/processed/surveys/survey_visualisations/02_job_seeker_education_and_status.png`
- `data/processed/surveys/survey_visualisations/03_job_seeker_skills.png`
- `data/processed/surveys/survey_visualisations/04_job_seeker_preferred_sectors.png`
- `data/processed/surveys/survey_visualisations/05_accessibility_and_voice_needs.png`
- `data/processed/surveys/survey_visualisations/06_preferred_alert_channels.png`
- `data/processed/surveys/survey_visualisations/07_employer_hiring_and_posting.png`
