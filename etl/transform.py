"""
Transform: clean staging data and build dimensional model.
Demonstrates: pandas groupby, merge, apply, fillna, dedup, date dimension.
"""

import pandas as pd
from etl.config import get_engine, SCHEMA


def read_staging(table_name: str) -> pd.DataFrame:
    """Read data from staging table."""
    engine = get_engine()
    df = pd.read_sql(f"SELECT * FROM {SCHEMA}.{table_name}", engine)
    print(f"Read {len(df)} rows from {SCHEMA}.{table_name}")
    return df


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and deduplicate transactions."""
    initial = len(df)

    # Remove exact duplicates
    df = df.drop_duplicates(subset=["transaction_id"])

    # Fill missing categories
    df["category"] = df["category"].fillna("uncategorized")

    # Fill missing merchant names
    df["merchant_name"] = df["merchant_name"].fillna("unknown")

    # Ensure amount is positive for credits, negative for debits
    df["amount"] = df.apply(
        lambda row: abs(row["amount"]) if row["transaction_type"] == "credit"
        else -abs(row["amount"]),
        axis=1,
    )

    # Standardize currency to uppercase
    df["currency"] = df["currency"].str.upper()

    print(f"Cleaned transactions: {initial} → {len(df)} rows")
    return df


def build_dim_account(df: pd.DataFrame) -> pd.DataFrame:
    """Build account dimension from staging accounts."""
    dim = df[["account_id", "customer_name", "account_type", "open_date", "country_code"]].copy()
    dim = dim.drop_duplicates(subset=["account_id"])
    dim["account_key"] = range(1, len(dim) + 1)
    print(f"Built dim_account: {len(dim)} rows")
    return dim


def build_dim_date(df: pd.DataFrame) -> pd.DataFrame:
    """Generate date dimension from transaction dates."""
    dates = pd.to_datetime(df["transaction_date"]).dt.date.unique()
    dates = sorted(dates)

    records = []
    for d in dates:
        dt = pd.Timestamp(d)
        records.append({
            "date_key": int(dt.strftime("%Y%m%d")),
            "full_date": d,
            "year": dt.year,
            "quarter": dt.quarter,
            "month": dt.month,
            "month_name": dt.strftime("%B"),
            "day_of_week": dt.dayofweek,
            "day_name": dt.strftime("%A"),
            "is_weekend": dt.dayofweek >= 5,
        })

    dim = pd.DataFrame(records)
    print(f"Built dim_date: {len(dim)} rows")
    return dim


def build_fact_transaction(
    tx_df: pd.DataFrame,
    dim_account: pd.DataFrame,
    dim_date: pd.DataFrame,
) -> pd.DataFrame:
    """Build fact table by joining with dimensions (surrogate keys)."""
    # Map account_id → account_key
    account_map = dim_account[["account_id", "account_key"]]
    fact = tx_df.merge(account_map, on="account_id", how="left")

    # Map transaction_date → date_key
    fact["date_key"] = pd.to_datetime(fact["transaction_date"]).dt.strftime("%Y%m%d").astype(int)

    # Select fact columns
    fact = fact[[
        "transaction_id", "account_key", "date_key",
        "amount", "currency", "transaction_type",
        "category", "merchant_name", "country_code",
    ]]

    print(f"Built fact_transaction: {len(fact)} rows")
    return fact


def run():
    # Read staging
    stg_tx = read_staging("stg_transactions")
    stg_acc = read_staging("stg_accounts")

    # Clean
    clean_tx = clean_transactions(stg_tx)

    # Build dimensions
    dim_account = build_dim_account(stg_acc)
    dim_date = build_dim_date(clean_tx)

    # Build fact
    fact_tx = build_fact_transaction(clean_tx, dim_account, dim_date)

    return {
        "dim_account": dim_account,
        "dim_date": dim_date,
        "fact_transaction": fact_tx,
    }


if __name__ == "__main__":
    run()
