-- =============================================================================
-- Skema database: Analisis Lowongan Data Analyst per Industri
-- Target  : MySQL 8.0+ / 8.4
-- Prinsip : star schema sederhana (PRD §3.3), raw data tidak disimpan di sini,
--           duplikat TIDAK dihapus (ditandai lewat dedup_group_id/is_duplicate).
-- Jalankan: mysql -u root -p < sql/schema.sql
--           atau: python load.py --init
-- =============================================================================

CREATE DATABASE IF NOT EXISTS da_industry_analysis
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE da_industry_analysis;

-- Urutan drop dibalik dari dependency FK.
DROP VIEW IF EXISTS v_postings_analysis;
DROP TABLE IF EXISTS bridge_posting_skill;
DROP TABLE IF EXISTS fact_job_posting;
DROP TABLE IF EXISTS dim_skill;
DROP TABLE IF EXISTS dim_location;
DROP TABLE IF EXISTS dim_company;
DROP TABLE IF EXISTS dim_portal;
DROP TABLE IF EXISTS dim_role;
DROP TABLE IF EXISTS dim_industry;
DROP TABLE IF EXISTS dim_work_mode;
DROP TABLE IF EXISTS dim_seniority;
DROP TABLE IF EXISTS raw_scrape_log;
DROP TABLE IF EXISTS load_log;

-- -----------------------------------------------------------------------------
-- DIMENSI
-- -----------------------------------------------------------------------------

CREATE TABLE dim_industry (
  industry_id     TINYINT UNSIGNED NOT NULL,
  industry_name   VARCHAR(100)     NOT NULL,
  industry_group  VARCHAR(60)      NOT NULL,
  is_active       BOOLEAN          NOT NULL DEFAULT TRUE,
  PRIMARY KEY (industry_id),
  UNIQUE KEY uq_industry_name (industry_name)
) ENGINE=InnoDB;

CREATE TABLE dim_role (
  role_id     TINYINT UNSIGNED NOT NULL,
  role_name   VARCHAR(80)      NOT NULL,
  role_family VARCHAR(80)      NOT NULL,
  is_primary  BOOLEAN          NOT NULL DEFAULT FALSE,
  PRIMARY KEY (role_id),
  UNIQUE KEY uq_role_name (role_name)
) ENGINE=InnoDB;

CREATE TABLE dim_portal (
  portal_id   TINYINT UNSIGNED NOT NULL AUTO_INCREMENT,
  portal_name VARCHAR(60)      NOT NULL,
  base_url    VARCHAR(255)     NULL,
  attribution VARCHAR(255)     NULL,
  PRIMARY KEY (portal_id),
  UNIQUE KEY uq_portal_name (portal_name)
) ENGINE=InnoDB;

CREATE TABLE dim_company (
  company_id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  company_name            VARCHAR(255) NOT NULL,
  company_name_normalized VARCHAR(255) NOT NULL,
  industry_id             TINYINT UNSIGNED NULL,
  industry_raw            VARCHAR(150) NULL,
  industry_source         ENUM('portal','dictionary','rule','ml','manual','unknown')
                          NOT NULL DEFAULT 'unknown',
  industry_confidence     DECIMAL(3,2) NULL,
  company_size            VARCHAR(50) NULL,
  PRIMARY KEY (company_id),
  UNIQUE KEY uq_company_normalized (company_name_normalized),
  KEY ix_company_industry (industry_id),
  CONSTRAINT fk_company_industry
    FOREIGN KEY (industry_id) REFERENCES dim_industry (industry_id)
    ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE dim_location (
  location_id   INT UNSIGNED NOT NULL AUTO_INCREMENT,
  location_key  VARCHAR(255) NOT NULL,
  city          VARCHAR(120) NULL,
  country       VARCHAR(80)  NULL,
  country_code  CHAR(2)      NULL,
  continent     VARCHAR(30)  NULL,
  region_group  VARCHAR(30)  NULL,  -- Indonesia / SEA / APAC / Global / Unknown
  PRIMARY KEY (location_id),
  UNIQUE KEY uq_location_key (location_key),
  KEY ix_location_country (country),
  KEY ix_location_continent (continent)
) ENGINE=InnoDB;

CREATE TABLE dim_work_mode (
  work_mode_id   TINYINT UNSIGNED NOT NULL,
  work_mode_name VARCHAR(20)      NOT NULL,
  PRIMARY KEY (work_mode_id),
  UNIQUE KEY uq_work_mode_name (work_mode_name)
) ENGINE=InnoDB;

CREATE TABLE dim_seniority (
  seniority_id   TINYINT UNSIGNED NOT NULL,
  seniority_name VARCHAR(20)      NOT NULL,
  PRIMARY KEY (seniority_id),
  UNIQUE KEY uq_seniority_name (seniority_name)
) ENGINE=InnoDB;

CREATE TABLE dim_skill (
  skill_id       SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  skill_name     VARCHAR(80)  NOT NULL,
  skill_category VARCHAR(40)  NOT NULL,  -- programming / BI tool / database / cloud / soft skill
  aliases        TEXT NULL,
  PRIMARY KEY (skill_id),
  UNIQUE KEY uq_skill_name (skill_name)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- FAKTA
-- -----------------------------------------------------------------------------

CREATE TABLE fact_job_posting (
  posting_id        BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  record_id         CHAR(16)        NOT NULL,
  source            VARCHAR(40)     NOT NULL,

  role_id           TINYINT UNSIGNED NOT NULL,
  portal_id         TINYINT UNSIGNED NOT NULL,
  company_id        INT UNSIGNED     NOT NULL,
  location_id       INT UNSIGNED     NOT NULL,
  work_mode_id      TINYINT UNSIGNED NOT NULL,
  seniority_id      TINYINT UNSIGNED NOT NULL,

  job_title_raw     VARCHAR(300)    NOT NULL,
  job_url           VARCHAR(700)    NULL,
  external_job_id   VARCHAR(120)    NOT NULL,
  location_raw      VARCHAR(255)    NULL,

  posted_date       DATE            NULL,
  scraped_at        DATETIME        NOT NULL,

  salary_min        DECIMAL(14,2)   NULL,
  salary_max        DECIMAL(14,2)   NULL,
  salary_currency   CHAR(3)         NULL,
  salary_period     VARCHAR(20)     NULL,
  salary_usd_est    DECIMAL(14,2)   NULL,

  description_text  MEDIUMTEXT      NULL,
  description_chars INT UNSIGNED    NULL,
  portal_category_raw VARCHAR(150)  NULL,
  portal_level_raw  VARCHAR(80)     NULL,
  portal_tags       JSON            NULL,

  dedup_key         VARCHAR(255)    NULL,
  dedup_group_id    INT UNSIGNED    NULL,
  is_duplicate      BOOLEAN         NOT NULL DEFAULT FALSE,

  PRIMARY KEY (posting_id),
  UNIQUE KEY uq_portal_external (portal_id, external_job_id),
  UNIQUE KEY uq_record_id (record_id),
  KEY ix_fact_role (role_id),
  KEY ix_fact_company (company_id),
  KEY ix_fact_location (location_id),
  KEY ix_fact_posted (posted_date),
  KEY ix_fact_dedup (dedup_key),
  KEY ix_fact_duplicate (is_duplicate),

  CONSTRAINT fk_fact_role      FOREIGN KEY (role_id)      REFERENCES dim_role (role_id),
  CONSTRAINT fk_fact_portal    FOREIGN KEY (portal_id)    REFERENCES dim_portal (portal_id),
  CONSTRAINT fk_fact_company   FOREIGN KEY (company_id)   REFERENCES dim_company (company_id),
  CONSTRAINT fk_fact_location  FOREIGN KEY (location_id)  REFERENCES dim_location (location_id),
  CONSTRAINT fk_fact_work_mode FOREIGN KEY (work_mode_id) REFERENCES dim_work_mode (work_mode_id),
  CONSTRAINT fk_fact_seniority FOREIGN KEY (seniority_id) REFERENCES dim_seniority (seniority_id)
) ENGINE=InnoDB;

CREATE TABLE bridge_posting_skill (
  posting_id BIGINT UNSIGNED  NOT NULL,
  skill_id   SMALLINT UNSIGNED NOT NULL,
  PRIMARY KEY (posting_id, skill_id),
  KEY ix_bridge_skill (skill_id),
  CONSTRAINT fk_bridge_posting
    FOREIGN KEY (posting_id) REFERENCES fact_job_posting (posting_id)
    ON DELETE CASCADE,
  CONSTRAINT fk_bridge_skill
    FOREIGN KEY (skill_id) REFERENCES dim_skill (skill_id)
    ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- TABEL PROSES / AUDIT
-- -----------------------------------------------------------------------------

CREATE TABLE raw_scrape_log (
  log_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  source       VARCHAR(40)  NOT NULL,
  run_id       VARCHAR(40)  NOT NULL,
  pages        INT UNSIGNED NOT NULL DEFAULT 0,
  fetched      INT UNSIGNED NOT NULL DEFAULT 0,
  kept         INT UNSIGNED NOT NULL DEFAULT 0,
  rejected     INT UNSIGNED NOT NULL DEFAULT 0,
  started_at   DATETIME NULL,
  finished_at  DATETIME NULL,
  status       ENUM('success','partial','failed') NOT NULL DEFAULT 'success',
  notes        TEXT NULL,
  PRIMARY KEY (log_id),
  UNIQUE KEY uq_scrape_run (source, run_id)
) ENGINE=InnoDB;

CREATE TABLE load_log (
  load_id       BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  source        VARCHAR(40) NOT NULL,
  run_id        VARCHAR(40) NOT NULL,
  rows_read     INT UNSIGNED NOT NULL DEFAULT 0,
  rows_inserted INT UNSIGNED NOT NULL DEFAULT 0,
  rows_updated  INT UNSIGNED NOT NULL DEFAULT 0,
  loaded_at     DATETIME NOT NULL,
  PRIMARY KEY (load_id),
  UNIQUE KEY uq_load_run (source, run_id)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- SEED
-- -----------------------------------------------------------------------------

INSERT INTO dim_industry (industry_id, industry_name, industry_group, is_active) VALUES
  (1,  'Technology',                        'Technology',            TRUE),
  (2,  'Finance & Banking',                 'Financial Services',    TRUE),
  (3,  'E-commerce & Retail',               'Consumer',              TRUE),
  (4,  'FMCG & F&B',                        'Consumer',              TRUE),
  (5,  'Healthcare & Pharma',               'Health',                TRUE),
  (6,  'Telecommunications',                'Infrastructure',        TRUE),
  (7,  'Consulting & Professional Services','Professional Services', TRUE),
  (8,  'Manufacturing & Industrial',        'Industrial',            TRUE),
  (9,  'Logistics & Transportation',        'Industrial',            TRUE),
  (10, 'Education',                         'Public & Social',       TRUE),
  (11, 'Government & Public Sector',        'Public & Social',       TRUE),
  (12, 'Energy & Mining',                   'Industrial',            TRUE),
  (13, 'Media & Entertainment',             'Media',                 TRUE),
  (14, 'Other / Unknown',                   'Other',                 TRUE);

INSERT INTO dim_role (role_id, role_name, role_family, is_primary) VALUES
  (1, 'Data Analyst',                 'Data Analyst',                 TRUE),
  (2, 'Data Engineer',                'Data Engineer',                FALSE),
  (3, 'Data Scientist',               'Data Scientist',               FALSE),
  (4, 'Business Intelligence Analyst','Business Intelligence Analyst',FALSE),
  (5, 'Business Analyst',             'Business Analyst',             FALSE),
  (6, 'Analytics Engineer',           'Analytics Engineer',           FALSE);

INSERT INTO dim_work_mode (work_mode_id, work_mode_name) VALUES
  (1, 'Unknown'),
  (2, 'Remote'),
  (3, 'Hybrid'),
  (4, 'Onsite');

INSERT INTO dim_seniority (seniority_id, seniority_name) VALUES
  (1, 'Unknown'),
  (2, 'Intern'),
  (3, 'Junior'),
  (4, 'Mid'),
  (5, 'Senior');

INSERT INTO dim_portal (portal_name, base_url, attribution) VALUES
  ('arbeitnow', 'https://www.arbeitnow.com', 'Data lowongan dari Arbeitnow (https://www.arbeitnow.com)'),
  ('remoteok',  'https://remoteok.com',      'Data lowongan dari Remote OK (https://remoteok.com)'),
  ('jobicy',    'https://jobicy.com',        'Data lowongan dari Jobicy (https://jobicy.com)'),
  ('himalayas', 'https://himalayas.app',     'Data lowongan dari Himalayas (https://himalayas.app)');

-- -----------------------------------------------------------------------------
-- VIEW ANALISIS
-- Semua analisis utama memakai baris is_duplicate = FALSE (PRD §4.2).
-- -----------------------------------------------------------------------------

CREATE VIEW v_postings_analysis AS
SELECT
  f.posting_id,
  f.record_id,
  f.source,
  p.portal_name,
  r.role_name,
  r.role_family,
  r.is_primary,
  c.company_name,
  c.industry_id,
  COALESCE(i.industry_name, 'Other / Unknown') AS industry_name,
  COALESCE(i.industry_group, 'Other') AS industry_group,
  l.city,
  l.country,
  l.continent,
  l.region_group,
  wm.work_mode_name,
  s.seniority_name,
  f.job_title_raw,
  f.job_url,
  f.posted_date,
  f.scraped_at,
  f.salary_min,
  f.salary_max,
  f.salary_currency,
  f.salary_period,
  f.salary_usd_est,
  f.description_chars,
  f.dedup_group_id
FROM fact_job_posting f
JOIN dim_portal      p  ON p.portal_id    = f.portal_id
JOIN dim_role        r  ON r.role_id      = f.role_id
JOIN dim_company     c  ON c.company_id   = f.company_id
LEFT JOIN dim_industry i ON i.industry_id  = c.industry_id
JOIN dim_location    l  ON l.location_id  = f.location_id
JOIN dim_work_mode   wm ON wm.work_mode_id = f.work_mode_id
JOIN dim_seniority   s  ON s.seniority_id = f.seniority_id
WHERE f.is_duplicate = FALSE;
