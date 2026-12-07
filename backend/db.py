import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.getenv("SURVEY_DB_PATH", Path(__file__).parent / "survey.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    submitted_at  TEXT    NOT NULL,          -- date only for anonymous, full UTC timestamp for named
    anonymous     INTEGER NOT NULL CHECK (anonymous IN (0, 1)),
    name          TEXT,
    email         TEXT,
    q1_experience INTEGER NOT NULL CHECK (q1_experience BETWEEN 1 AND 5),
    q2_talks      INTEGER NOT NULL CHECK (q2_talks BETWEEN 1 AND 5),
    q3_return     INTEGER NOT NULL CHECK (q3_return BETWEEN 1 AND 5),
    q4_venue      INTEGER NOT NULL CHECK (q4_venue BETWEEN 1 AND 5),
    q5_sponsors   INTEGER NOT NULL CHECK (q5_sponsors IN (0, 1)),
    q6_comments   TEXT,
    CHECK (anonymous = 1 OR (name IS NOT NULL AND email IS NOT NULL)),
    CHECK (anonymous = 0 OR (name IS NULL AND email IS NULL))
);
"""


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn:
        conn.executescript(SCHEMA)


@contextmanager
def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
