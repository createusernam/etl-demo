"""
Load: write transformed data into core and mart layers.
Demonstrates: SQLAlchemy bulk insert, UPSERT pattern, mart aggregation.
"""

import pandas as pd
from sqlalchemy import text
from etl.config import get_engine, SCHEMA


def load_dimension(df: pd.DataFrame, table_name: str) -> int:
    """Load dimension table (truncate + insert to respect FK constraints)."""
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE TABLE {SCHEMA}.{table_name} CASCADE"))
    df.to_sql(
        table_name,
        engine,
        schema=SCHEMA,
        if_exists="append",
        index=False,
        method="multi",
    )
    print(f"Loaded {len(df)} rows into {SCHEMA}.{table_name}")
    return len(df)


def load_fact(df: pd.DataFrame) -> int:
    """Load fact table (append mode, idempotent via transaction_id PK)."""
    engine = get_engine()

    # Delete existing rows for idempotency (re-runnable pipeline)
    with engine.begin() as conn:
        date_keys = df["date_key"].unique().tolist()
        if date_keys:
            conn.execute(
                text(f"DELETE FROM {SCHEMA}.fact_transaction WHERE date_key = ANY(:keys)"),
                {"keys": date_keys},
            )

    df.to_sql(
        "fact_transaction",
        engine,
        schema=SCHEMA,
        if_exists="append",
        index=False,
        method="multi",
    )
    print(f"Loaded {len(df)} rows into {SCHEMA}.fact_transaction")
    return len(df)


def build_mart() -> int:
    """Build daily summary mart using SQL aggregation.
    Demonstrates: window functions, GROUP BY, CASE WHEN.
    """
    engine = get_engine()

    mart_sql = f"""
    INSERT INTO {SCHEMA}.mart_daily_summary
        (date_key, account_key, total_credits, total_debits,
         net_amount, transaction_count, top_category)
    SELECT
        f.date_key,
        f.account_key,
        SUM(CASE WHEN f.transaction_type = 'credit' THEN f.amount ELSE 0 END) AS total_credits,
        SUM(CASE WHEN f.transaction_type = 'debit' THEN ABS(f.amount) ELSE 0 END) AS total_debits,
        SUM(f.amount) AS net_amount,
        COUNT(*) AS transaction_count,
        -- Top category by transaction count (window function)
        (
            SELECT category FROM (
                SELECT
                    category,
                    ROW_NUMBER() OVER (
                        PARTITION BY f2.date_key, f2.account_key
                        ORDER BY COUNT(*) DESC
                    ) AS rn
                FROM {SCHEMA}.fact_transaction f2
                WHERE f2.date_key = f.date_key AND f2.account_key = f.account_key
                GROUP BY f2.date_key, f2.account_key, category
            ) ranked WHERE rn = 1
        ) AS top_category
    FROM {SCHEMA}.fact_transaction f
    GROUP BY f.date_key, f.account_key
    ON CONFLICT (date_key, account_key) DO UPDATE SET
        total_credits = EXCLUDED.total_credits,
        total_debits = EXCLUDED.total_debits,
        net_amount = EXCLUDED.net_amount,
        transaction_count = EXCLUDED.transaction_count,
        top_category = EXCLUDED.top_category;
    """

    with engine.begin() as conn:
        result = conn.execute(text(mart_sql))
        row_count = result.rowcount
        print(f"Built mart_daily_summary: {row_count} rows upserted")
        return row_count


def run(transformed_data: dict) -> dict:
    load_dimension(transformed_data["dim_account"], "dim_account")
    load_dimension(transformed_data["dim_date"], "dim_date")
    fact_count = load_fact(transformed_data["fact_transaction"])
    mart_count = build_mart()
    return {"fact_rows": fact_count, "mart_rows": mart_count}


if __name__ == "__main__":
    from etl.transform import run as transform_run
    data = transform_run()
    run(data)
