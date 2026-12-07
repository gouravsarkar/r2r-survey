import csv
import io
import os
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import StreamingResponse

load_dotenv()

from db import connect, init_db  # noqa: E402  (needs env loaded first)
from questions import QUESTIONS, RATING_IDS, RATING_LABELS  # noqa: E402
from schemas import LoginIn, SubmissionIn  # noqa: E402

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
SESSION_SECONDS = 8 * 60 * 60

# token -> expiry (unix time). In memory, so restarting the backend signs everyone out.
_sessions: dict[str, float] = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        raise RuntimeError("Set ADMIN_USERNAME and ADMIN_PASSWORD in backend/.env")
    init_db()
    yield


app = FastAPI(title="Routes to Roots Survey API", lifespan=lifespan)


def _bearer(authorization: str) -> str:
    scheme, _, token = authorization.partition(" ")
    return token if scheme.lower() == "bearer" else ""


def require_admin(authorization: str = Header(default="")) -> None:
    token = _bearer(authorization)
    expires = _sessions.get(token)
    if not token or expires is None or expires < time.time():
        _sessions.pop(token, None)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please sign in again")


@app.post("/api/admin/login")
def admin_login(payload: LoginIn):
    # Compare both fields every time so the response time doesn't reveal which one was wrong.
    user_ok = secrets.compare_digest(payload.username.encode(), ADMIN_USERNAME.encode())
    pass_ok = secrets.compare_digest(payload.password.encode(), ADMIN_PASSWORD.encode())
    if not (user_ok and pass_ok):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect username or password")

    now = time.time()
    for t, exp in list(_sessions.items()):  # drop expired sessions
        if exp < now:
            del _sessions[t]
    token = secrets.token_urlsafe(32)
    _sessions[token] = now + SESSION_SECONDS
    return {"token": token, "expires_in": SESSION_SECONDS}


@app.post("/api/admin/logout", status_code=status.HTTP_204_NO_CONTENT)
def admin_logout(authorization: str = Header(default="")):
    _sessions.pop(_bearer(authorization), None)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/questions")
def get_questions():
    return {"questions": QUESTIONS, "rating_labels": RATING_LABELS}


@app.post("/api/responses", status_code=status.HTTP_201_CREATED)
def submit_response(payload: SubmissionIn):
    now = datetime.now(timezone.utc)
    # Anonymous responses keep only the date so the time can't be matched to a person.
    submitted_at = now.date().isoformat() if payload.anonymous else now.isoformat(timespec="seconds")
    a = payload.answers
    comments = (a.q6_comments or "").strip() or None

    with connect() as conn:
        conn.execute(
            """INSERT INTO responses
               (submitted_at, anonymous, name, email,
                q1_experience, q2_talks, q3_return, q4_venue, q5_sponsors, q6_comments)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                submitted_at,
                int(payload.anonymous),
                payload.name,
                str(payload.email) if payload.email else None,
                a.q1_experience,
                a.q2_talks,
                a.q3_return,
                a.q4_venue,
                1 if a.q5_sponsors == "yes" else 0,
                comments,
            ),
        )
    return {"ok": True}


@app.get("/api/admin/summary", dependencies=[Depends(require_admin)])
def admin_summary():
    with connect() as conn:
        totals = conn.execute(
            "SELECT COUNT(*) AS total, COALESCE(SUM(anonymous), 0) AS anon, "
            "COALESCE(SUM(q5_sponsors), 0) AS sponsors_yes FROM responses"
        ).fetchone()

        ratings = []
        for q in QUESTIONS:
            if q["type"] != "rating":
                continue
            col = q["id"]  # column names come from our own fixed list, never user input
            avg = conn.execute(f"SELECT AVG({col}) FROM responses").fetchone()[0]
            dist = {i: 0 for i in range(1, 6)}
            for row in conn.execute(f"SELECT {col} AS v, COUNT(*) AS n FROM responses GROUP BY {col}"):
                dist[row["v"]] = row["n"]
            ratings.append(
                {
                    "id": col,
                    "text": q["text"],
                    "average": round(avg, 2) if avg is not None else None,
                    "distribution": dist,
                }
            )

        responses = [
            dict(r)
            for r in conn.execute("SELECT * FROM responses ORDER BY id DESC")
        ]

    total = totals["total"]
    return {
        "total": total,
        "anonymous": totals["anon"],
        "named": total - totals["anon"],
        "sponsors": {"yes": totals["sponsors_yes"], "no": total - totals["sponsors_yes"]},
        "ratings": ratings,
        "responses": responses,
    }


CSV_COLUMNS = [
    "id", "submitted_at", "anonymous", "name", "email",
    *RATING_IDS, "q5_sponsors", "q6_comments",
]


def _csv_safe(value):
    """Stop spreadsheet apps from running a comment like '=HYPERLINK(...)' as a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


@app.get("/api/admin/export.csv", dependencies=[Depends(require_admin)])
def export_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    with connect() as conn:
        for r in conn.execute(f"SELECT {', '.join(CSV_COLUMNS)} FROM responses ORDER BY id"):
            row = dict(r)
            row["anonymous"] = "yes" if row["anonymous"] else "no"
            row["q5_sponsors"] = "yes" if row["q5_sponsors"] else "no"
            writer.writerow([_csv_safe(row[c]) for c in CSV_COLUMNS])

    filename = f"r2r-survey-{datetime.now().strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        iter(["﻿" + buf.getvalue()]),  # BOM so Excel opens UTF-8 correctly
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
