"""
Extract: load raw data from CSV into staging tables.
Demonstrates: pandas read_csv, SQLAlchemy to_sql, staging layer concept.
"""

import pandas as pd
from pathlib import Path
from etl.config import get_engine, SCHEMA


def extract_transactions(csv_path: str) -> pd.DataFrame:
    """Read transactions CSV and load into staging."""
    df = pd.read_csv(csv_path, parse_dates=["transaction_date"])
    print(f"Extracted {len(df)} transactions from {csv_path}")
    return df


def extract_accounts(csv_path: str) -> pd.DataFrame:
    """Read accounts CSV and load into staging."""
    df = pd.read_csv(csv_path, parse_dates=["open_date"])
    print(f"Extracted {len(df)} accounts from {csv_path}")
    return df


def load_to_staging(df: pd.DataFrame, table_name: str) -> int:
    """Load DataFrame into staging table (full replace)."""
    engine = get_engine()
    df.to_sql(
        table_name,
        engine,
        schema=SCHEMA,
        if_exists="replace",
        index=False,
        method="multi",
    )
    print(f"Loaded {len(df)} rows into {SCHEMA}.{table_name}")
    return len(df)


def run():
    data_dir = Path(__file__).parent.parent / "data"

    tx_df = extract_transactions(str(data_dir / "transactions.csv"))
    load_to_staging(tx_df, "stg_transactions")

    acc_df = extract_accounts(str(data_dir / "accounts.csv"))
    load_to_staging(acc_df, "stg_accounts")

    return {"transactions": len(tx_df), "accounts": len(acc_df)}


if __name__ == "__main__":
    run()
