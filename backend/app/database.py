import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine


def load_local_settings():
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def create_database_engine():
    load_local_settings()
    url = os.getenv("DATABASE_URL")
    if not url:
        raise ValueError("Set DATABASE_URL in the repository root .env file.")
    return create_engine(url, hide_parameters=True)
