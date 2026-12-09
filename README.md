# Routes to Roots – Event Feedback Survey

A feedback survey for the Routes to Roots program.

- **Frontend:** Next.js (React, TypeScript), in `frontend/`
- **Backend:** Python FastAPI, in `backend/`. It uses SQLite on your own PC and PostgreSQL on Render (whenever `DATABASE_URL` is set).

## How the survey works

1. **Welcome screen.** The respondent chooses **Stay anonymous** or **Share my name and email**.
2. **Your details** (named only): name and email, validated in the browser and again on the server.
3. **Questionnaire:**
   - Q1–Q4 are rated 1–5 (1 = lowest, 5 = highest). Each question has its own wording for the scale:
     - Q1 experience and Q4 venue: Poor · Fair · Good · Very good · Excellent
     - Q2 talks: Not useful · Slightly useful · Useful · Very useful · Extremely useful
     - Q3 would you return: Definitely not · Unlikely · Maybe · Likely · Definitely
   - Q5 is Yes/No.
   - Q6 is an optional comment box.
   - Required questions must be answered before the survey can be submitted.
4. **Thank-you screen.**

**Admin page (`/admin`):**
- Response counts (total, anonymous, named) and the % who have heard of the sponsors.
- Average rating per question, with the 1–5 breakdown.
- A table of every response.
- **Download CSV** (opens correctly in Excel).

### Privacy
- Anonymous responses store **no name, no email, no IP address and no browser details**, and only the date (not the time) is kept.
- If a client sends identity fields with an anonymous response, the server discards them, and the database rejects them as well.
- Named responses store the name, email and full UTC timestamp.

## Running locally

You need Python 3.11+ and Node 20+.

**1. Backend** (http://127.0.0.1:8000):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
copy .env.example .env      # sets the admin username and password
.\.venv\Scripts\python -m uvicorn main:app --reload --port 8000
```

The admin username and password come from `ADMIN_USERNAME` and `ADMIN_PASSWORD` in `backend/.env` (`admin` / `admin123` by default). The server refuses to start if either is missing, and you must restart the backend after changing them.

**2. Frontend** (http://localhost:3001), in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

The port is 3001 because Docker is using 3000 on this machine. To change it, edit the `dev` and `start` scripts in `frontend/package.json`.

- Survey: http://localhost:3001
- Admin: http://localhost:3001/admin. Sign in with the username and password from `backend/.env`. You stay signed in for 8 hours or until you close the tab, sign out, or restart the backend.

The browser only ever talks to the Next.js server. Next forwards `/api/*` to FastAPI (see `frontend/next.config.mjs`). If the backend runs somewhere other than `http://127.0.0.1:8000`, set the `API_URL` environment variable for the frontend.

## Opening it on a phone (same Wi-Fi)

1. Start the backend and frontend as above. The frontend listens on the network, not just this PC.
2. Find this PC's Wi-Fi address: run `ipconfig` and look for **IPv4 Address** under the Wi-Fi adapter, for example `192.168.1.46`.
3. On a phone connected to the **same Wi-Fi**, open `http://<that address>:3001`, for example `http://192.168.1.46:3001`.

**If the phone can't connect:**
- Check the phone is on the same Wi-Fi and not using mobile data.
- If Windows asks whether to allow Node.js through the firewall, click **Allow**.
- Some public or guest Wi-Fi networks block devices from talking to each other. For those, you'll need to host the site online.

This is for testing only. For the real event, put the site online with HTTPS (see "Before going live").

## Changing the questions

Edit `backend/questions.py`.
- **Wording or scale labels:** the change shows up on the site after restarting the backend (or redeploying on Render).
- **Adding or removing a question:** also update the column in `backend/db.py`, the field in `backend/schemas.py`, `CSV_COLUMNS` in `backend/main.py`, and the admin table in `frontend/app/admin/page.tsx`.

## Resetting data

Stop the backend and delete `backend/survey.db`. It is recreated empty on the next start.

## API

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/questions` | — | Question list and rating labels |
| POST | `/api/responses` | — | Submit a response |
| POST | `/api/admin/login` | — | Username + password → session token |
| POST | `/api/admin/logout` | Session token | End the session |
| GET | `/api/admin/summary` | Session token | Counts, averages, all responses |
| GET | `/api/admin/export.csv` | Session token | CSV export |

Interactive API docs: http://127.0.0.1:8000/docs

## Hosting on Render

The site runs as **one Render web service** plus a **Render Postgres database**, both on the free plan. Render builds the `Dockerfile`:
- The Next.js pages are built into plain files.
- FastAPI serves those pages and the `/api` endpoints from the same address.
- `render.yaml` describes both the service and the database, so Render sets them up together.

### First deploy
1. Sign in at [render.com](https://render.com) with GitHub, and give Render access to the `r2r-survey` repository.
2. Choose **New → Blueprint** and pick this repository. Render reads `render.yaml`.
3. When Render asks for **`ADMIN_PASSWORD`**, type a strong password. It's stored only in Render, never in GitHub. The username is `admin`.
4. Click **Apply**. The first build takes a few minutes. Your site is then live at `https://r2r-survey.onrender.com`, or a similar address that Render shows you.

After that, every push to `main` redeploys automatically.

### Free plan limits
- **Sleeping:** the site sleeps after 15 minutes with no visitors. The next visitor waits about a minute while it wakes up. Open the link yourself shortly before you share it.
- **Database expiry:** Render deletes the free database **30 days after it's created**, along with all responses. There's a 14-day grace period to upgrade to a paid plan. **Download the CSV from `/admin` before then.** Render emails you as the date approaches.
- **Sign-ins:** admin sign-ins are kept in memory, so you'll need to sign in again after the site wakes up or redeploys.

### Changing the admin password
In Render: open the **r2r-survey** service, go to **Environment**, edit `ADMIN_PASSWORD`, and save. Render restarts the service with the new password.

## Before going live

- Serve the site over **HTTPS**. The admin password and named emails must not travel in plain text.
- **Change the password from `admin123`** to a strong one in `backend/.env` on the server, and never commit that file. `admin123` is one of the first passwords anyone guessing would try.
- Consider limiting failed login attempts, for example at the reverse proxy.
- Consider rate limiting `POST /api/responses`, for example at the reverse proxy, to block spam submissions.
- Add a short privacy notice saying who sees named responses and how long they are kept.
