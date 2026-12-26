-- =====================================================================
-- GramJob Oracle Database DDL Schema (Oracle 19c / 21c / 23ai / Free)
-- Execute once in your target schema before setting GRAMJOB_DB_BACKEND=oracle
-- =====================================================================

CREATE TABLE gj_users (
    id              VARCHAR2(64) PRIMARY KEY,
    role            VARCHAR2(20) NOT NULL CHECK (role IN ('jobseeker', 'employer', 'admin')),
    mobile          VARCHAR2(20) NOT NULL,
    password_hash   VARCHAR2(256) NOT NULL,
    full_name       VARCHAR2(200),
    company_name    VARCHAR2(200),
    contact_person  VARCHAR2(200),
    operator_id     VARCHAR2(64),
    village         VARCHAR2(150),
    state_id        VARCHAR2(20),
    district_id     VARCHAR2(40),
    profile_json    CLOB,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_gj_users_mobile_role UNIQUE (mobile, role)
);

CREATE TABLE gj_candidates (
    candidate_id                  VARCHAR2(64) PRIMARY KEY,
    user_id                       VARCHAR2(64),
    education_level               VARCHAR2(40) DEFAULT 'none' NOT NULL,
    practical_skills_json         CLOB DEFAULT '[]',
    professional_skills_json      CLOB DEFAULT '[]',
    transferable_skills_json      CLOB DEFAULT '[]',
    canonical_skills_json         CLOB DEFAULT '[]',
    experience_years              NUMBER(6,2) DEFAULT 0,
    previous_occupation           VARCHAR2(200),
    preferred_categories_json     CLOB DEFAULT '[]',
    preferred_emp_types_json      CLOB DEFAULT '[]',
    expected_salary_monthly_inr   NUMBER(12,2),
    village                       VARCHAR2(150),
    district                      VARCHAR2(150),
    state                         VARCHAR2(150),
    pin_code                      VARCHAR2(12),
    preferred_working_distance_km NUMBER(8,2) DEFAULT 15,
    mobility_mode                 VARCHAR2(30) DEFAULT 'nearby_towns',
    preferred_languages_json      CLOB DEFAULT '["Tamil"]',
    availability                  VARCHAR2(60) DEFAULT 'immediate',
    willing_to_relocate           NUMBER(1) DEFAULT 0 NOT NULL,
    needs_e_sevai_assistance      NUMBER(1) DEFAULT 0 NOT NULL,
    prefers_voice                 NUMBER(1) DEFAULT 0 NOT NULL,
    needs_read_aloud              NUMBER(1) DEFAULT 0 NOT NULL,
    preferred_alert_channel       VARCHAR2(30) DEFAULT 'whatsapp',
    data_origin                   VARCHAR2(60) DEFAULT 'application_user',
    is_synthetic                  NUMBER(1) DEFAULT 0 NOT NULL,
    updated_at                    TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT fk_gj_cand_user FOREIGN KEY (user_id) REFERENCES gj_users(id) ON DELETE SET NULL
);

CREATE TABLE gj_jobs (
    job_id                        VARCHAR2(64) PRIMARY KEY,
    employer_id                   VARCHAR2(64),
    title                         VARCHAR2(250) NOT NULL,
    description                   CLOB DEFAULT '',
    responsibilities              CLOB DEFAULT '',
    category                      VARCHAR2(100) DEFAULT 'Office and administration',
    required_skills_json          CLOB DEFAULT '[]',
    preferred_skills_json         CLOB DEFAULT '[]',
    canonical_skills_json         CLOB DEFAULT '[]',
    minimum_education             VARCHAR2(40) DEFAULT 'none',
    requires_formal_education     NUMBER(1) DEFAULT 0 NOT NULL,
    required_experience_years     NUMBER(6,2) DEFAULT 0,
    employer_name                 VARCHAR2(200) DEFAULT 'Local Employer',
    employer_verified             NUMBER(1) DEFAULT 1 NOT NULL,
    village_or_city               VARCHAR2(150),
    district                      VARCHAR2(150),
    state                         VARCHAR2(150),
    pin_code                      VARCHAR2(12),
    remote_allowed                NUMBER(1) DEFAULT 0 NOT NULL,
    salary_monthly_inr            NUMBER(12,2),
    daily_wage_inr                NUMBER(12,2),
    employment_type               VARCHAR2(40) DEFAULT 'full_time',
    working_hours                 VARCHAR2(120),
    num_vacancies                 NUMBER(6) DEFAULT 1 NOT NULL,
    preferred_languages_json      CLOB DEFAULT '["Tamil","English"]',
    application_deadline          VARCHAR2(30),
    posted_via_voice              NUMBER(1) DEFAULT 0 NOT NULL,
    lat                           NUMBER(10,6),
    lng                           NUMBER(10,6),
    localized_json                CLOB,
    data_origin                   VARCHAR2(60) DEFAULT 'application_employer',
    is_synthetic                  NUMBER(1) DEFAULT 0 NOT NULL,
    created_at                    TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT fk_gj_job_emp FOREIGN KEY (employer_id) REFERENCES gj_users(id) ON DELETE SET NULL
);

CREATE TABLE gj_applications (
    id              VARCHAR2(64) PRIMARY KEY,
    job_id          VARCHAR2(64) NOT NULL,
    candidate_id    VARCHAR2(64) NOT NULL,
    status          VARCHAR2(30) DEFAULT 'submitted' NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT uq_gj_app_job_cand UNIQUE (job_id, candidate_id),
    CONSTRAINT fk_gj_app_job FOREIGN KEY (job_id) REFERENCES gj_jobs(job_id) ON DELETE CASCADE,
    CONSTRAINT fk_gj_app_cand FOREIGN KEY (candidate_id) REFERENCES gj_candidates(candidate_id) ON DELETE CASCADE
);

CREATE TABLE gj_otp_codes (
    id              VARCHAR2(64) PRIMARY KEY,
    mobile          VARCHAR2(20) NOT NULL,
    role            VARCHAR2(20) DEFAULT 'jobseeker' NOT NULL,
    otp_hash        VARCHAR2(256) NOT NULL,
    expires_at      NUMBER(16) NOT NULL,
    attempts        NUMBER(4) DEFAULT 0 NOT NULL,
    used            NUMBER(1) DEFAULT 0 NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL
);

CREATE INDEX idx_gj_jobs_state_cat ON gj_jobs (state, category);
CREATE INDEX idx_gj_cand_state ON gj_candidates (state);
CREATE INDEX idx_gj_otp_mobile ON gj_otp_codes (mobile, role);
