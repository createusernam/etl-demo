"""
Airflow DAG: Bank Transactions ETL Pipeline.

Schedule: daily at 08:00 UTC.
Flow: init_schema → extract → transform → load → validate

This DAG demonstrates:
- PythonOperator for each ETL stage
- Task dependencies (>>)
- Idempotent execution (re-runnable without side effects)
- Data quality validation as a final step
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

# Add project root to path so we can import etl modules
import sys
sys.path.insert(0, "/opt/etl-demo")

default_args = {
    "owner": "natalia",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="bank_transactions_etl",
    default_args=default_args,
    description="ETL pipeline: CSV → staging → star schema → mart (PostgreSQL)",
    schedule="0 8 * * *",  # daily at 08:00
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["etl", "bank", "demo"],
) as dag:

    def task_init_schema():
        from etl.pipeline import init_schema
        init_schema()

    def task_extract():
        from etl.extract import run
        result = run()
        return result

    def task_transform(**kwargs):
        from etl.transform import run
        data = run()
        # Store DataFrames as parquet for XCom-like passing
        # (in production, use XCom or intermediate storage)
        for name, df in data.items():
            path = f"/tmp/etl_demo_{name}.parquet"
            df.to_parquet(path, index=False)
        return list(data.keys())

    def task_load(**kwargs):
        import pandas as pd
        from etl.load import run
        # Read back transformed data
        data = {}
        for name in ["dim_account", "dim_date", "fact_transaction"]:
            data[name] = pd.read_parquet(f"/tmp/etl_demo_{name}.parquet")
        run(data)

    def task_validate():
        from etl.validate import run
        run()

    # Define tasks
    t_init = PythonOperator(task_id="init_schema", python_callable=task_init_schema)
    t_extract = PythonOperator(task_id="extract", python_callable=task_extract)
    t_transform = PythonOperator(task_id="transform", python_callable=task_transform)
    t_load = PythonOperator(task_id="load", python_callable=task_load)
    t_validate = PythonOperator(task_id="validate", python_callable=task_validate)

    # Dependencies
    t_init >> t_extract >> t_transform >> t_load >> t_validate
