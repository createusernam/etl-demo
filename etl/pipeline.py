"""
Full ETL pipeline: extract → transform → load → validate.
Entry point for both standalone and Airflow execution.
"""

from pathlib import Path
from sqlalchemy import text
from etl.config import get_engine, SCHEMA
from etl import extract, transform, load, validate


def init_schema():
    """Create schema and tables from SQL file."""
    engine = get_engine()
    sql_path = Path(__file__).parent.parent / "sql" / "create_tables.sql"
    sql = sql_path.read_text()

    with engine.begin() as conn:
        for statement in sql.split(";"):
            stmt = statement.strip()
            if stmt:
                conn.execute(text(stmt))
    print(f"Schema {SCHEMA} initialized")


def run_pipeline():
    """Run full ETL pipeline."""
    print("=" * 50)
    print("ETL Pipeline: Bank Transactions Demo")
    print("=" * 50)

    # Step 0: Init schema
    print("\n--- Step 0: Initialize schema ---")
    init_schema()

    # Step 1: Extract (CSV → staging)
    print("\n--- Step 1: Extract ---")
    extract.run()

    # Step 2: Transform (staging → dimensional model)
    print("\n--- Step 2: Transform ---")
    transformed = transform.run()

    # Step 3: Load (dimensional model → core + mart)
    print("\n--- Step 3: Load ---")
    load.run(transformed)

    # Step 4: Validate (data quality checks)
    print("\n--- Step 4: Validate ---")
    validate.run()

    print("\n" + "=" * 50)
    print("Pipeline completed successfully!")
    print("=" * 50)


if __name__ == "__main__":
    run_pipeline()
