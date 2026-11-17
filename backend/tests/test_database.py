
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.models import Base


# ==================================================
# LOAD BACKEND ENVIRONMENT
# ==================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

load_dotenv(ENV_FILE)


# ==================================================
# READ DATABASE CONFIGURATION
# ==================================================

TEST_DB_NAME = os.getenv("TEST_DB_NAME")
PRODUCTION_DB_NAME = os.getenv("DB_NAME")

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


# ==================================================
# VALIDATE TEST DATABASE CONFIGURATION
# ==================================================

if not TEST_DB_NAME:
    raise RuntimeError("TEST_DB_NAME is missing from backend/.env")

if TEST_DB_NAME != "nexus_ai_test":
    raise RuntimeError("Unexpected test database name.")

if TEST_DB_NAME == PRODUCTION_DB_NAME:
    raise RuntimeError(
        "Safety check failed: test database cannot be production database."
    )

required_settings = {
    "DB_HOST": DB_HOST,
    "DB_PORT": DB_PORT,
    "DB_USER": DB_USER,
    "DB_PASSWORD": DB_PASSWORD,
}

missing_settings = [
    name for name, value in required_settings.items()
    if not value
]

if missing_settings:
    raise RuntimeError(
        "Missing database settings: " + ", ".join(missing_settings)
    )


# ==================================================
# BUILD TEST DATABASE URL
# ==================================================

TEST_DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=TEST_DB_NAME,
)


# ==================================================
# CREATE ISOLATED TEST ENGINE
# ==================================================

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
)


# ==================================================
# CREATE TEST SESSION FACTORY
# ==================================================

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


# ==================================================
# TEST DATABASE CONNECTION CHECK
# ==================================================

def verify_test_database_connection():
    """Verify connection to the isolated test database."""

    with test_engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

    if database_name != TEST_DB_NAME:
        raise RuntimeError(
            "Connected to an unexpected database."
        )

    return database_name
