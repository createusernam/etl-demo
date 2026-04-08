"""
Validate: data quality checks after each pipeline stage.
Demonstrates: SQL-based validation, completeness, referential integrity.
"""

from sqlalchemy import text
from etl.config import get_engine, SCHEMA


class ValidationError(Exception):
    pass


def check_row_count(table: str, min_rows: int = 1) -> bool:
    """Check that table has at least min_rows rows."""
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {SCHEMA}.{table}"))
        count = result.scalar()
        ok = count >= min_rows
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {table}: {count} rows (min: {min_rows})")
        return ok


def check_no_nulls(table: str, column: str) -> bool:
    """Check that column has no NULL values."""
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(
            text(f"SELECT COUNT(*) FROM {SCHEMA}.{table} WHERE {column} IS NULL")
        )
        null_count = result.scalar()
        ok = null_count == 0
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {table}.{column}: {null_count} nulls")
        return ok


def check_no_duplicates(table: str, column: str) -> bool:
    """Check that column has no duplicate values."""
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(f"""
            SELECT COUNT(*) - COUNT(DISTINCT {column})
            FROM {SCHEMA}.{table}
        """))
        dup_count = result.scalar()
        ok = dup_count == 0
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {table}.{column}: {dup_count} duplicates")
        return ok


def check_referential_integrity(
    child_table: str, child_col: str,
    parent_table: str, parent_col: str,
) -> bool:
    """Check that all child keys exist in parent table."""
    engine = get_engine()
    with engine.connect() as conn:
        result = conn.execute(text(f"""
            SELECT COUNT(*)
            FROM {SCHEMA}.{child_table} c
            LEFT JOIN {SCHEMA}.{parent_table} p ON c.{child_col} = p.{parent_col}
            WHERE p.{parent_col} IS NULL
        """))
        orphans = result.scalar()
        ok = orphans == 0
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {child_table}.{child_col} → {parent_table}.{parent_col}: {orphans} orphans")
        return ok


def run() -> dict:
    """Run all validation checks. Returns summary."""
    print("\n=== Data Quality Validation ===\n")
    results = {}

    # Staging checks (duplicates expected in raw data — warning only)
    print("Staging layer:")
    results["stg_tx_rows"] = check_row_count("stg_transactions", 100)
    stg_dup = check_no_duplicates("stg_transactions", "transaction_id")
    if not stg_dup:
        print("    ↳ Note: duplicates in staging are expected (raw data). Transform handles dedup.")
    results["stg_acc_rows"] = check_row_count("stg_accounts", 5)

    # Core checks
    print("\nCore layer:")
    results["dim_acc_rows"] = check_row_count("dim_account", 5)
    results["dim_acc_no_dup"] = check_no_duplicates("dim_account", "account_id")
    results["dim_date_rows"] = check_row_count("dim_date", 1)
    results["fact_rows"] = check_row_count("fact_transaction", 100)
    results["fact_no_null_key"] = check_no_nulls("fact_transaction", "account_key")
    results["fact_ref_account"] = check_referential_integrity(
        "fact_transaction", "account_key", "dim_account", "account_key"
    )
    results["fact_ref_date"] = check_referential_integrity(
        "fact_transaction", "date_key", "dim_date", "date_key"
    )

    # Mart checks
    print("\nMart layer:")
    results["mart_rows"] = check_row_count("mart_daily_summary", 1)

    # Summary
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    print(f"\n=== Results: {passed}/{total} checks passed ===\n")

    if passed < total:
        failed = [k for k, v in results.items() if not v]
        raise ValidationError(f"Failed checks: {failed}")

    return results


if __name__ == "__main__":
    run()
