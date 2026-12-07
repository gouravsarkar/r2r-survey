import csv
import io
import os
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select

load_dotenv()

from db import engine, init_db, responses  # noqa: E402  (needs env loaded first)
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
        raise RuntimeError(
            "Set ADMIN_USERNAME and ADMIN_PASSWORD (in backend/.env locally, or in Render's Environment settings)"
        )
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

    with engine.begin() as conn:
        conn.execute(
            responses.insert().values(
                submitted_at=submitted_at,
                anonymous=int(payload.anonymous),
                name=payload.name,
                email=str(payload.email) if payload.email else None,
                q1_experience=a.q1_experience,
                q2_talks=a.q2_talks,
                q3_return=a.q3_return,
                q4_venue=a.q4_venue,
                q5_sponsors=1 if a.q5_sponsors == "yes" else 0,
                q6_comments=comments,
            )
        )
    return {"ok": True}


@app.get("/api/admin/summary", dependencies=[Depends(require_admin)])
def admin_summary():
    t = responses.c
    with engine.connect() as conn:
        total, anon, sponsors_yes = conn.execute(
            select(
                func.count(),
                func.coalesce(func.sum(t.anonymous), 0),
                func.coalesce(func.sum(t.q5_sponsors), 0),
            ).select_from(responses)
        ).one()
        # Postgres returns SUM as a Decimal; make everything plain ints for JSON.
        total, anon, sponsors_yes = int(total), int(anon), int(sponsors_yes)

        ratings = []
        for q in QUESTIONS:
            if q["type"] != "rating":
                continue
            col = t[q["id"]]
            avg = conn.execute(select(func.avg(col))).scalar()
            dist = {i: 0 for i in range(1, 6)}
            for value, n in conn.execute(select(col, func.count()).group_by(col)):
                dist[int(value)] = int(n)
            ratings.append(
                {
                    "id": q["id"],
                    "text": q["text"],
                    "average": round(float(avg), 2) if avg is not None else None,
                    "distribution": dist,
                }
            )

        rows = [dict(r._mapping) for r in conn.execute(select(responses).order_by(t.id.desc()))]

    return {
        "total": total,
        "anonymous": anon,
        "named": total - anon,
        "sponsors": {"yes": sponsors_yes, "no": total - sponsors_yes},
        "ratings": ratings,
        "responses": rows,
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
    cols = [responses.c[c] for c in CSV_COLUMNS]
    with engine.connect() as conn:
        for r in conn.execute(select(*cols).order_by(responses.c.id)):
            row = dict(r._mapping)
            row["anonymous"] = "yes" if row["anonymous"] else "no"
            row["q5_sponsors"] = "yes" if row["q5_sponsors"] else "no"
            writer.writerow([_csv_safe(row[c]) for c in CSV_COLUMNS])

    filename = f"r2r-survey-{datetime.now().strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        iter(["﻿" + buf.getvalue()]),  # BOM so Excel opens UTF-8 correctly
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---- Website pages ----------------------------------------------------------
# In production the Next.js pages are built to plain files (frontend/out) and served
# from here, so the whole site is one Render service. Mounted last so /api/* wins.
# Locally you normally use `npm run dev` instead, and this folder won't exist.
STATIC_DIR = Path(os.getenv("STATIC_DIR", Path(__file__).resolve().parent.parent / "frontend" / "out"))
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="site")
