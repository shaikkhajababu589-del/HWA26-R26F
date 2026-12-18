# WorkConnect

**Connect · Work · Succeed** — A full-stack hiring platform connecting skilled workers and managers, built with **Python (SQLite)**, **Node.js**, **HTML/CSS/JS**, and **Flet (Flutter UI in Python, zero Dart)**.

---

## Architecture

- **Node.js HTTP & API Gateway (`server.js`)**: Serves the HTML/CSS/JS website on port `3000`, enforces static file protection (`403` on `backend/`, `flet_ui/`, `*.db`, `*.py`, `server.js`), auto-spawns the Python database service, and proxies `/api/*` requests.
- **Python SQLite Engine (`backend/db_service.py`)**: Runs on `127.0.0.1:5051` using SQLite (`backend/workconnect.db`), PBKDF2-HMAC-SHA256 password hashing, OTP password reset, AI match scoring, trust scoring, skill test grading, wage estimation, referral rewards, and XML snapshot export (`data/workconnect.xml`).
- **Website Frontend (`index.html`, `worker-dashboard.html`, `manager-dashboard.html`, `style.css`, `app.js`)**: Responsive web UI connected to `/api/*` with 4-second live sync and persistent multilingual support (`EN` / `తెలుగు` / `हिन्दी`).
- **Flutter Mobile/App UI via Python Flet (`flet_app.py`, `flet_ui/`)**: Zero-Dart Material 3 app layout (`430×860` desktop window & `--web` browser mode) featuring `AppBar`, `NavigationDrawer`, bottom `NavigationBar` with live badges, `FloatingActionButton`, and `BottomSheet` modals. Both the website and the Flet app share the same SQLite database (`backend/workconnect.db`) and language preference (`data/ui_prefs.json`).
- **Configuration & Presentation**: XML config in `config/app-config.xml` and project overview slides in `WorkConnect_Presentation.pptx`.

---

## Key Features

1. **AI Match Score (0–100%)**: Ranks jobs for workers using weighted compatibility across job role (40%), location (30%), experience (20%), and work type (10%).
2. **Trust Score & Verified Badge**: Dynamic 0–100 score calculated from profile completeness, valid mobile/email, accepted jobs history, and passed skill tests.
3. **Skill Certification Tests**: Interactive 5-question quizzes for **Electrician**, **Plumber**, and **Carpenter** (4/5 required to earn a Verified badge).
4. **Daily Wage Estimator**: Estimates expected daily wage ranges by job role and city multiplier.
5. **Referral Rewards System**: Unique auto-generated referral code per user (`+50` points to referrer, `+10` points to new user).
6. **Quick Apply, Offers & Direct Messaging**: One-tap Quick Apply on high-match jobs, manager notification bell with Accept/Reject actions, digital job offers, and two-way chat.
7. **Multilingual UI (`EN` · `తెలుగు` · `हिन्दी`)**: Persistent language switcher available on every page across both the website and Flet app.

---

## Project Structure

```text
├── server.js                  # Node.js HTTP & API proxy server (port 3000)
├── package.json               # npm scripts (start, flutter, flutter:web, db:init, db:xml)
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
│   └── db_service.py          # Python SQLite microservice & XML exporter
├── config/
│   └── app-config.xml         # Ports, database paths, theme & security config
├── data/
│   └── workconnect.xml        # Exported XML snapshot
└── WorkConnect_Presentation.pptx
```

---

## Prerequisites

- **Node.js** `>= 18.0.0` (no external `npm install` packages required)
- **Python** `3.11+`
- **Flet & httpx** (for the Python Flutter app UI):
  ```bash
  pip install flet httpx
  ```

---

## Quick Start

1. **Initialize the SQLite database**:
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

4. **Export SQLite data to XML**:
   ```bash
   npm run db:xml
   ```

---

## API Overview

- `GET /api/health` — Node.js & Python SQLite health check
- `GET /api/config`, `GET /api/stats`, `GET|POST /api/prefs`
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/forgot/send-otp`, `POST /api/auth/forgot/reset`
- `GET|PUT /api/users/:email`
- `GET|POST /api/jobs`, `PUT|DELETE /api/jobs/:id`
- `GET /api/dashboard/worker`, `GET /api/dashboard/manager`
- `POST /api/applications`, `PATCH /api/applications/:id`, `POST /api/saved-jobs/toggle`
- `POST /api/offers`, `PATCH /api/offers/:id`
- `GET|POST /api/messages`, `POST /api/messages/mark-read`
- `POST /api/skill-test/submit`, `POST /api/referrals/apply`, `GET|POST /api/wage-estimate`, `POST /api/export-xml`
