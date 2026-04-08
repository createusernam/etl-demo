-- DWH Layer Architecture Demo
-- staging → core → mart

CREATE SCHEMA IF NOT EXISTS etl_demo;

-- ============================================================
-- STAGING LAYER: raw data as-is from source
-- ============================================================

DROP TABLE IF EXISTS etl_demo.stg_transactions CASCADE;
CREATE TABLE etl_demo.stg_transactions (
    transaction_id      VARCHAR(36) PRIMARY KEY,
    account_id          VARCHAR(20) NOT NULL,
    transaction_date    TIMESTAMP NOT NULL,
    amount              NUMERIC(15,2) NOT NULL,
    currency            VARCHAR(3) NOT NULL,
    transaction_type    VARCHAR(20) NOT NULL,  -- credit / debit
    category            VARCHAR(50),
    merchant_name       VARCHAR(100),
    country_code        VARCHAR(3),
    loaded_at           TIMESTAMP DEFAULT NOW()
);

DROP TABLE IF EXISTS etl_demo.stg_accounts CASCADE;
CREATE TABLE etl_demo.stg_accounts (
    account_id          VARCHAR(20) PRIMARY KEY,
    customer_name       VARCHAR(100) NOT NULL,
    account_type        VARCHAR(20) NOT NULL,  -- checking / savings / business
    open_date           DATE NOT NULL,
    country_code        VARCHAR(3) NOT NULL,
    loaded_at           TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- CORE LAYER: cleaned, deduplicated, business logic applied
-- Dimensional model (star schema)
-- ============================================================

-- Dimension: Account (SCD Type 1 for simplicity)
DROP TABLE IF EXISTS etl_demo.dim_account CASCADE;
CREATE TABLE etl_demo.dim_account (
    account_key         SERIAL PRIMARY KEY,         -- surrogate key
    account_id          VARCHAR(20) UNIQUE NOT NULL, -- natural key
    customer_name       VARCHAR(100) NOT NULL,
    account_type        VARCHAR(20) NOT NULL,
    open_date           DATE NOT NULL,
    country_code        VARCHAR(3) NOT NULL,
    updated_at          TIMESTAMP DEFAULT NOW()
);

-- Dimension: Date
DROP TABLE IF EXISTS etl_demo.dim_date CASCADE;
CREATE TABLE etl_demo.dim_date (
    date_key            INTEGER PRIMARY KEY,  -- YYYYMMDD
    full_date           DATE NOT NULL,
    year                SMALLINT NOT NULL,
    quarter             SMALLINT NOT NULL,
    month               SMALLINT NOT NULL,
    month_name          VARCHAR(10) NOT NULL,
    day_of_week         SMALLINT NOT NULL,
    day_name            VARCHAR(10) NOT NULL,
    is_weekend          BOOLEAN NOT NULL
);

-- Fact: Transactions
DROP TABLE IF EXISTS etl_demo.fact_transaction CASCADE;
CREATE TABLE etl_demo.fact_transaction (
    transaction_id      VARCHAR(36) PRIMARY KEY,
    account_key         INTEGER REFERENCES etl_demo.dim_account(account_key),
    date_key            INTEGER REFERENCES etl_demo.dim_date(date_key),
    amount              NUMERIC(15,2) NOT NULL,
    currency            VARCHAR(3) NOT NULL,
    transaction_type    VARCHAR(20) NOT NULL,
    category            VARCHAR(50),
    merchant_name       VARCHAR(100),
    country_code        VARCHAR(3)
);

-- Index for common queries
CREATE INDEX IF NOT EXISTS idx_fact_tx_account ON etl_demo.fact_transaction(account_key);
CREATE INDEX IF NOT EXISTS idx_fact_tx_date ON etl_demo.fact_transaction(date_key);

-- ============================================================
-- MART LAYER: business-ready aggregates
-- ============================================================

DROP TABLE IF EXISTS etl_demo.mart_daily_summary CASCADE;
CREATE TABLE etl_demo.mart_daily_summary (
    date_key            INTEGER NOT NULL,
    account_key         INTEGER NOT NULL,
    total_credits       NUMERIC(15,2) DEFAULT 0,
    total_debits        NUMERIC(15,2) DEFAULT 0,
    net_amount          NUMERIC(15,2) DEFAULT 0,
    transaction_count   INTEGER DEFAULT 0,
    top_category        VARCHAR(50),
    PRIMARY KEY (date_key, account_key)
);
