# WorkConnect

**Connect · Work · Succeed** — A full-stack hiring platform connecting skilled workers and managers, built with **Python + Supabase (Postgres)**, **Node.js**, **HTML/CSS/JS**, and **Flet (Flutter UI in Python, zero Dart)**.

---

## Architecture

- **Node.js HTTP & API Gateway (`server.js`)**: Serves the HTML/CSS/JS website on port `3000`, enforces static file protection (`403` on `backend/`, `flet_ui/`, `supabase/`, `config/`, `data/`, `.env*`, `*.db`, `*.py`, `*.sql`, `server.js`, `package.json`), auto-spawns the Python database service, and proxies `/api/*` requests.
- **Python Supabase Engine (`backend/db_service.py`)**: Runs on `127.0.0.1:5051` using only Python stdlib (`urllib.request`) to talk to **Supabase Postgres** via the PostgREST Data API (`SUPABASE_URL` + server-side `SUPABASE_SECRET_KEY`). Handles PBKDF2-HMAC-SHA256 password hashing, OTP password reset, AI match scoring, trust scoring, skill test grading, wage estimation, atomic referral rewards (Postgres RPC `public.apply_referral`), and XML snapshot export (`data/workconnect.xml`).
- **Supabase Postgres Schema (`supabase/migrations/`)**: 8 tables in `public` (`users`, `jobs`, `applications`, `saved_jobs`, `offers`, `messages`, `notifications`, `otps`) with RLS enabled, `anon`/`authenticated` access revoked, `service_role` granted for backend-only access, normalized email/phone indexes, and foreign-key cascades.
- **Website Frontend (`index.html`, `worker-dashboard.html`, `manager-dashboard.html`, `style.css`, `app.js`)**: Responsive web UI connected to `/api/*` with 4-second live sync and persistent multilingual support (`EN` / `తెలుగు` / `हिन्दी`).
- **Flutter Mobile/App UI via Python Flet (`flet_app.py`, `flet_ui/`)**: Zero-Dart Material 3 app layout (`430×860` desktop window & `--web` browser mode) featuring `AppBar`, `NavigationDrawer`, bottom `NavigationBar` with live badges, `FloatingActionButton`, and `BottomSheet` modals. Both the website and the Flet app share the same Supabase database and language preference (`data/ui_prefs.json`).
- **Configuration & Presentation**: XML config in `config/app-config.xml` and project overview slides in `WorkConnect_Presentation.pptx`.

---

## Key Features

1. **AI Match Score (0–100%)**: Ranks jobs for workers using weighted compatibility across job role (40%), location (30%), experience (20%), and work type (10%).
2. **Trust Score & Verified Badge**: Dynamic 0–100 score calculated from profile completeness, valid mobile/email, accepted jobs history, and passed skill tests.
3. **Skill Certification Tests**: Interactive 5-question quizzes for **Electrician**, **Plumber**, and **Carpenter** (4/5 required to earn a Verified badge).
4. **Daily Wage Estimator**: Estimates expected daily wage ranges by job role and city multiplier.
5. **Referral Rewards System**: Unique auto-generated referral code per user (`+50` points to referrer, `+10` points to new user), applied atomically via Postgres RPC.
6. **Quick Apply, Offers & Direct Messaging**: One-tap Quick Apply on high-match jobs, manager notification bell with Accept/Reject actions, digital job offers, and two-way chat.
7. **Multilingual UI (`EN` · `తెలుగు` · `हिन्दी`)**: Persistent language switcher available on every page across both the website and Flet app.

---

## Project Structure

```text
├── server.js                  # Node.js HTTP & API proxy server (port 3000)
├── package.json               # npm scripts (start, flutter, flutter:web, db:init, db:xml)
├── .env.example               # Template for server-side Supabase env vars
├── index.html                 # Website landing & auth modals
├── worker-dashboard.html      # Website Worker portal
├── manager-dashboard.html     # Website Manager portal
├── style.css                  # Website styles & themes
├── app.js                     # Website API client, i18n & live sync
├── flet_app.py                # Flet (Python Flutter) entrypoint (zero Dart)
├── flet_ui/
│   ├── api_client.py          # Shared backend HTTP client + auto server bootstrap
│   ├── components.py          # Reusable Material 3 app layout widgets
│   ├── i18n.py                # EN / TE / HI translations & prefs persistence
│   ├── worker_portal.py       # Flet Worker dashboard (10 sections)
│   └── manager_portal.py      # Flet Manager dashboard (9 sections)
├── backend/
│   └── db_service.py          # Python Supabase PostgREST microservice & XML exporter
├── supabase/
│   └── migrations/            # Versioned Postgres schema, indexes, RLS & RPC SQL
├── config/
│   └── app-config.xml         # Ports, Supabase URL/schema, theme & security config
├── data/
│   └── workconnect.xml        # Exported XML snapshot
└── WorkConnect_Presentation.pptx
```

---

## Prerequisites

- **Node.js** `>= 18.0.0` (no external `npm install` packages required)
- **Python** `3.11+` (no extra DB packages required — `backend/db_service.py` uses Python stdlib only)
- **Supabase Project** (already configured in `config/app-config.xml` for `eqhogfketawhmqpogdlx`)
- **Flet & httpx** (for the Python Flutter app UI):
  ```bash
  pip install flet httpx
  ```

---

## Supabase Setup

1. Copy `.env.example` to `.env` in the repository root:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Open your Supabase Dashboard → **Project Settings** → **API Keys** → copy your server-side **Secret key** (`sb_secret_...`).
3. Set `SUPABASE_SECRET_KEY` in `.env` (never commit `.env` or expose secret keys to frontend code). Legacy `SUPABASE_SERVICE_ROLE_KEY` is also supported as a fallback.
4. Migrations in `supabase/migrations/` are already applied to project `eqhogfketawhmqpogdlx`. If deploying to a fresh Supabase project, run those SQL files in order in the SQL Editor or via Supabase CLI (`supabase db push`).

---

## Quick Start

1. **Verify the Supabase connection and schema**:
   ```bash
   npm run db:init
   ```

2. **Start the Website + Node.js/Python Backend**:
   ```bash
   npm start
   ```
   Open `http://localhost:3000` in your browser.

3. **Launch the Flet Flutter App** (in a second terminal, or standalone—it auto-starts the backend if needed):
   ```bash
   npm run flutter
   ```
   Or run the Flet Flutter UI in a web browser:
   ```bash
   npm run flutter:web
   ```

4. **Export Supabase data to XML**:
   ```bash
   npm run db:xml
   ```

---

## API Overview

- `GET /api/health` — Node.js & Python Supabase health check
- `GET /api/config`, `GET /api/stats`, `GET|POST /api/prefs`
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/forgot/send-otp`, `POST /api/auth/forgot/reset`
- `GET|PUT /api/users/:email`
- `GET|POST /api/jobs`, `PUT|DELETE /api/jobs/:id`
- `GET /api/dashboard/worker`, `GET /api/dashboard/manager`
- `POST /api/applications`, `PATCH /api/applications/:id`, `POST /api/saved-jobs/toggle`
- `POST /api/offers`, `PATCH /api/offers/:id`
- `GET|POST /api/messages`, `POST /api/messages/mark-read`
- `POST /api/skill-test/submit`, `POST /api/referrals/apply`, `GET|POST /api/wage-estimate`, `POST /api/export-xml`
