# Bank Transactions ETL Demo

ETL pipeline that loads bank transaction data into a PostgreSQL data warehouse with a star schema dimensional model.

## Architecture

```
CSV files → Staging → Star Schema (Core) → Daily Summary (Mart)
```

### DWH Layers

| Layer | Tables | Purpose |
|-------|--------|---------|
| **Staging** | `stg_transactions`, `stg_accounts` | Raw data as-is from source |
| **Core** | `dim_account`, `dim_date`, `fact_transaction` | Star schema, cleaned, business logic |
| **Mart** | `mart_daily_summary` | Aggregated view for reporting |

### Star Schema

```
dim_account ←── fact_transaction ──→ dim_date
                      │
              amount, currency,
           transaction_type, category
```

## Stack

- **Python 3.12** — pandas, SQLAlchemy, psycopg2
- **PostgreSQL** — DWH storage
- **Apache Airflow** — orchestration (DAG in `dags/`)

## Quick Start

```bash
# Generate sample data
python data/generate_data.py

# Run full pipeline
python -m etl.pipeline
```

## Pipeline Steps

1. **Extract** — read CSV → load to staging tables
2. **Transform** — clean data, build dimensions (SCD Type 1), build fact table with surrogate keys
3. **Load** — write to core layer (idempotent), build mart via SQL aggregation (UPSERT)
4. **Validate** — data quality checks: row counts, nulls, duplicates, referential integrity

## Data Quality Checks

- Row count validation per layer
- No NULL values in key columns
- No duplicate primary keys
- Referential integrity (fact → dimensions)

## Airflow DAG

`dags/bank_etl_dag.py` — daily schedule, 5 tasks:

```
init_schema → extract → transform → load → validate
```

## Product Analytics Interview Notebook

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/createusernam/etl-demo/blob/master/notebooks/product_analytics_interview_examples.ipynb)

`notebooks/product_analytics_interview_examples.ipynb` contains synthetic,
step-by-step banking examples for:

- two-proportion A/B testing and confidence intervals;
- sample-size estimation and Sample Ratio Mismatch;
- CRM funnel metrics and incremental effect;
- scenario forecasting;
- SQL-segment data-quality waterfalls.

The notebook uses synthetic data only. It demonstrates calculation methods and
does not claim results from any employer.
