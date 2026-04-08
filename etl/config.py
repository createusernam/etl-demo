import os
from sqlalchemy import create_engine

DB_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://user:password@localhost:5432/dbname",
)
SCHEMA = "etl_demo"

def get_engine():
    return create_engine(DB_URL)
