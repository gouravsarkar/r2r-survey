"""Database access.

- On Render (or anywhere DATABASE_URL is set) this uses PostgreSQL.
- Locally, with no DATABASE_URL, it uses a SQLite file (backend/survey.db).

SQLAlchemy Core keeps the queries identical for both.
"""

import os
from pathlib import Path

from sqlalchemy import (
    CheckConstraint,
    Column,
    Integer,
    MetaData,
    SmallInteger,
    String,
    Table,
    Text,
    create_engine,
)


def _database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        path = Path(os.getenv("SURVEY_DB_PATH", Path(__file__).parent / "survey.db"))
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{path.as_posix()}"
    # Render gives "postgres://" or "postgresql://"; tell SQLAlchemy to use the psycopg 3 driver.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


DATABASE_URL = _database_url()
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    # Render's free Postgres can drop idle connections; check each one before use.
    pool_pre_ping=True,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
)

metadata = MetaData()

responses = Table(
    "responses",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    # Date only for anonymous responses, full UTC timestamp for named ones.
    Column("submitted_at", String(40), nullable=False),
    Column("anonymous", SmallInteger, nullable=False),
    Column("name", String(120)),
    Column("email", String(320)),
    Column("q1_experience", SmallInteger, nullable=False),
    Column("q2_talks", SmallInteger, nullable=False),
    Column("q3_return", SmallInteger, nullable=False),
    Column("q4_venue", SmallInteger, nullable=False),
    Column("q5_sponsors", SmallInteger, nullable=False),
    Column("q6_comments", Text),
    CheckConstraint("anonymous IN (0, 1)", name="ck_anonymous_bool"),
    CheckConstraint("q1_experience BETWEEN 1 AND 5", name="ck_q1_range"),
    CheckConstraint("q2_talks BETWEEN 1 AND 5", name="ck_q2_range"),
    CheckConstraint("q3_return BETWEEN 1 AND 5", name="ck_q3_range"),
    CheckConstraint("q4_venue BETWEEN 1 AND 5", name="ck_q4_range"),
    CheckConstraint("q5_sponsors IN (0, 1)", name="ck_q5_bool"),
    # Named responses must have identity; anonymous ones must not.
    CheckConstraint(
        "anonymous = 1 OR (name IS NOT NULL AND email IS NOT NULL)", name="ck_named_has_identity"
    ),
    CheckConstraint("anonymous = 0 OR (name IS NULL AND email IS NULL)", name="ck_anon_no_identity"),
)


def init_db() -> None:
    metadata.create_all(engine)  # creates the table only if it doesn't exist yet
