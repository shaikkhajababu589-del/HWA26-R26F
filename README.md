# WorkConnect

A fast local hiring platform connecting daily-wage and skilled workers with employers/managers. Includes instant nearby job alerts (≤ 5 km), skill-based worker ranking with a 30-case benchmark, Telugu/Hindi/English support with voice output (text-to-speech), mobile-first 360px layout, replayable 5-step onboarding, masked calling, OTP/QR site attendance, payment tracking, and role-based access control (Worker, Employer/Manager, Admin).

---

## Features

- **Instant Nearby Hiring:** Employers post jobs with role, wage, site location/GPS, optional 60s voice note, and a **Notify Workers Within 5 km** toggle.
- **Skill-Based Ranking & Min-Wage Check:** Ranks workers using skill match, distance, rating, and reliability (shows/no-shows), displays the top 3 ranking reasons, flags offers below minimum wage, and includes a 30-case benchmark.
- **Voice & Accessibility:** Full **English, Telugu, and Hindi** UI with language switcher, multilingual text-to-speech (TTS) alerts, voice registration/search in Telugu, village/pincode fallback when GPS is off, 360px mobile layout, and a replayable 5-step onboarding tour.
- **Safe Contact, Attendance & Payments:** Masked calling bridge, in-app chat, site attendance via 6-digit OTP or QR code, and digital payment receipts marked Paid with amount and date.
- **Security & Admin Portal:** Role-based access (`worker`, `employer`/`manager`, `admin`), HMAC-SHA256 Bearer tokens, per-IP rate limiting (HTTP `429`), OTP verification, ratings, misuse reports, and audit logs.

---

## Project Structure

```text
Workconnect1/
├── index.html                 # Landing page & authentication (EN/TE/HI)
├── worker-dashboard.html      # Worker portal
├── manager-dashboard.html     # Employer / Manager portal
├── admin-dashboard.html       # Admin security, reports & audit portal
├── app.js                     # Frontend client, i18n, TTS, onboarding tour
├── style.css                  # Responsive styles (including 360px mobile & a11y)
├── server.js                  # Node.js HTTP server & /api proxy
├── package.json               # Scripts & dependencies
├── backend/
│   ├── db_service.py          # Python Supabase REST microservice
│   ├── ranking_engine.py      # Worker ranking, min-wage check & 30-case benchmark
│   ├── geo_voice.py           # Offline village/pincode lookup & voice helpers
│   └── qr_svg.py              # Pure-Python QR code SVG generator
├── flet_ui/                   # Optional Python Flet mobile UI
├── supabase/
│   └── migrations/            # Postgres schema & RLS SQL migrations
├── config/
│   └── app-config.xml         # App ports and metadata
└── .env                       # Local secrets (DO NOT commit to Git)
```

---

## Prerequisites

- **Node.js** `>= 18.0.0` (includes `npm`)
- **Python** `3.9+`
- A **Supabase** project (URL + service role key for the Python backend)

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/shaikkhajababu589-del/HWA26-R26F.git
cd HWA26-R26F
```

### 2. Install Node.js dependencies

```bash
npm install
```

### 3. Configure environment variables

Create a `.env` file in the project root (never commit this file to Git):

```env
SUPABASE_URL=https://YOUR_PROJECT_ID.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
WC_TOKEN_SECRET=your_random_secret_string
```

### 4. Apply Supabase database migrations

Run the SQL files in `supabase/migrations/` in order using the **Supabase Dashboard → SQL Editor** (or Supabase CLI):

1. `supabase/migrations/20261219212435_phase2_instant_hire.sql`
2. `supabase/migrations/20261219221500_phase2_3_ranking_voice_rbac.sql`

---

## Running the Project Locally

Start both the Node.js server (port `3000`) and the Python Supabase microservice (port `5051`) with one command:

```bash
npm start
```

Then open in your browser:

- **Website:** `http://localhost:3000`
- **Health Check:** `http://localhost:3000/api/health`

Hard refresh with **`Ctrl + Shift + R`** after updating frontend files.

### Running the Flutter App (Python Flet — Mobile UI)

The Flutter UI is powered by **Python Flet** (zero Dart) with a mobile-sized layout (`430×860`, minimum `360×640`) and automatically connects to the backend (`api.ensure_server_running()`).

1. **Install Flet (first time only):**
   ```bash
   pip install flet
   ```

2. **Start the backend server (recommended, in Terminal 1):**
   ```bash
   npm start
   ```

3. **Run the Flutter app (in Terminal 2):**
   - **Desktop / Mobile-frame window:**
     ```bash
     npm run flutter
     ```
     *(or directly: `python flet_app.py`)*
   - **Web browser mode (default port `8550`):**
     ```bash
     npm run flutter:web
     ```
     *(or directly with a custom port: `python flet_app.py --web --port 8550`)*

### Optional Commands

| Command | Description |
| :--- | :--- |
| `npm start` | Start Node.js server + Python backend |
| `npm run flutter` | Launch the Python Flet (Flutter) mobile-frame app |
| `npm run flutter:web` | Launch the Python Flet (Flutter) app in browser mode (`:8550`) |
| `npm run db:serve` | Run the Python Supabase microservice standalone |
| `npm run db:init` | Initialize database service |
| `npm run db:xml` | Export XML snapshot |

---

## Troubleshooting

### `Error: listen EADDRINUSE: address already in use 0.0.0.0:3000`

An older server process is still using port `3000` or `5051`. Stop it and restart:

**Windows PowerShell:**
```powershell
Get-NetTCPConnection -LocalPort 3000,5051 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
npm start
```

### `ENOENT: could not read package.json`

Make sure your terminal is inside the project directory before running `npm start`:

```powershell
cd "C:\path\to\Workconnect1"
npm start
```

### `Python Supabase service did not respond to /health within 5s`

Run the Python service directly to view any missing env var or startup error:

```bash
python backend/db_service.py --serve
```

---

## Demo Quick Checklist

1. **Languages:** Use the **EN / తె / हि** switcher on Landing, Worker, Manager, and Admin screens.
2. **Voice Output (TTS):** Keep **Voice On** enabled, trigger an alert, or tap **Listen** on a job card to hear speech in the selected language.
3. **Mobile Layout:** Open browser DevTools → set width to **360px** → confirm no horizontal scrolling.
4. **Onboarding Tour:** Click **Guide** in the topbar to replay the 5-step tour (or clear `localStorage.removeItem('wc_onboarding_done')` and reload).
5. **Accessibility:** Run Chrome DevTools → **Lighthouse → Accessibility (Mobile)** to check the score.

---

## Deployment Note

- **Frontend (HTML/CSS/JS):** Can be hosted on **Vercel** or GitHub Pages.
- **Backend (`server.js` + `backend/db_service.py`):** Requires a Node/Python host such as **Render**, **Railway**, or **Fly.io** (static hosts do not run the Python subprocess).
- **Database:** Hosted on **Supabase** (Postgres + RLS).
