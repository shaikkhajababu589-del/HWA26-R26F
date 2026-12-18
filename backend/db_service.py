#!/usr/bin/env python3
"""
WorkConnect Python SQLite Database Engine & Microservice.
Reads configuration from config/app-config.xml, manages SQLite persistence,
exports XML snapshots, and serves internal JSON endpoints for the Node.js gateway.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import secrets
import sqlite3
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "app-config.xml"
PREFS_PATH = BASE_DIR / "data" / "ui_prefs.json"

LOCATIONS: Dict[str, Dict[str, List[str]]] = {
    "Andhra Pradesh": {
        "Visakhapatnam": ["Visakhapatnam", "Vizianagaram", "Anakapalle", "Bheemunipatnam"],
        "Guntur": ["Guntur", "Tenali", "Mangalagiri", "Ponnur"],
        "Krishna": ["Vijayawada", "Machilipatnam", "Gudivada", "Nuzvid"],
        "Chittoor": ["Tirupati", "Chittoor", "Madanapalle", "Punganur"],
    },
    "Telangana": {
        "Hyderabad": ["Hyderabad", "Secunderabad", "Gachibowli", "Madhapur"],
        "Warangal": ["Warangal", "Hanamkonda", "Kazipet"],
        "Karimnagar": ["Karimnagar", "Ramagundam", "Jagtial"],
        "Nizamabad": ["Nizamabad", "Bodhan", "Kamareddy"],
    },
    "Tamil Nadu": {
        "Chennai": ["T Nagar", "Anna Nagar", "Adyar", "Velachery", "Tambaram"],
        "Coimbatore": ["Coimbatore", "Pollachi", "Mettupalayam"],
        "Madurai": ["Madurai", "Melur", "Usilampatti"],
        "Salem": ["Salem", "Attur", "Mettur"],
    },
    "Karnataka": {
        "Bangalore": ["Whitefield", "Koramangala", "Indiranagar", "Electronic City"],
        "Mysore": ["Mysore", "Nanjangud", "Hunsur"],
        "Hubli": ["Hubli", "Dharwad", "Gadag"],
        "Mangalore": ["Mangalore", "Udupi", "Puttur"],
    },
    "Maharashtra": {
        "Mumbai": ["Andheri", "Bandra", "Dadar", "Thane", "Navi Mumbai"],
        "Pune": ["Pune", "Pimpri", "Chinchwad", "Hinjewadi"],
        "Nagpur": ["Nagpur", "Kamptee", "Katol"],
        "Nashik": ["Nashik", "Malegaon", "Sinnar"],
    },
    "Delhi": {
        "New Delhi": ["Karol Bagh", "Connaught Place", "Dwarka", "Rohini", "Saket"],
        "South Delhi": ["Saket", "Hauz Khas", "Greater Kailash"],
        "North Delhi": ["Model Town", "Civil Lines", "Kamla Nagar"],
        "East Delhi": ["Laxmi Nagar", "Mayur Vihar", "Preet Vihar"],
    },
}

JOB_ROLES = [
    "Electrician",
    "Plumber",
    "Carpenter",
    "Painter",
    "Mason",
    "Welder",
    "Driver",
    "Security Guard",
    "Cleaner",
    "Gardener",
    "Cook",
    "Helper",
    "Mechanic",
    "AC Technician",
    "Tailor",
]

WAGE_DATA = {
    "Electrician": {"min": 800, "max": 1500},
    "Plumber": {"min": 700, "max": 1300},
    "Carpenter": {"min": 900, "max": 1600},
    "Painter": {"min": 600, "max": 1100},
    "Mason": {"min": 800, "max": 1400},
    "Welder": {"min": 1000, "max": 1800},
    "Driver": {"min": 500, "max": 1000},
    "Security Guard": {"min": 400, "max": 800},
    "Cleaner": {"min": 300, "max": 600},
    "Gardener": {"min": 400, "max": 700},
    "Cook": {"min": 500, "max": 1200},
    "Helper": {"min": 300, "max": 600},
    "Mechanic": {"min": 700, "max": 1400},
    "AC Technician": {"min": 800, "max": 1600},
    "Tailor": {"min": 500, "max": 1000},
}

CITY_MULTIPLIER = {
    "Chennai": 1.1,
    "Mumbai": 1.3,
    "Bangalore": 1.2,
    "Delhi": 1.2,
    "Hyderabad": 1.1,
    "Pune": 1.15,
}

SKILL_QUESTIONS = {
    "Electrician": [
        {"q": "What is the standard voltage in Indian homes?", "options": ["110V", "220V", "440V", "12V"], "answer": 1},
        {"q": "Which wire is used for earthing?", "options": ["Red", "Black", "Green", "Blue"], "answer": 2},
        {"q": "What does MCB stand for?", "options": ["Main Circuit Breaker", "Miniature Circuit Breaker", "Motor Control Box", "Main Control Board"], "answer": 1},
        {"q": "Which tool is used to test voltage?", "options": ["Hammer", "Multimeter", "Screwdriver", "Pliers"], "answer": 1},
        {"q": "What is the unit of electrical resistance?", "options": ["Volt", "Ampere", "Ohm", "Watt"], "answer": 2},
    ],
    "Plumber": [
        {"q": "Which pipe is commonly used for water supply?", "options": ["PVC", "Copper", "Steel", "All of these"], "answer": 3},
        {"q": "What is a P-trap used for?", "options": ["Increase pressure", "Prevent sewer gas", "Filter water", "Heat water"], "answer": 1},
        {"q": "Which tool is used to cut pipes?", "options": ["Saw", "Pipe cutter", "Hammer", "Drill"], "answer": 1},
        {"q": "What causes a leaky faucet?", "options": ["Worn washer", "Clogged drain", "Low pressure", "Dirty water"], "answer": 0},
        {"q": "What is the standard water pressure in homes?", "options": ["10-20 PSI", "40-60 PSI", "100-120 PSI", "200 PSI"], "answer": 1},
    ],
    "Carpenter": [
        {"q": "Which wood is best for furniture?", "options": ["Pine", "Teak", "Bamboo", "Plywood"], "answer": 1},
        {"q": "What is a dovetail joint used for?", "options": ["Decorative", "Strong corner joint", "Hinge", "Handle"], "answer": 1},
        {"q": "Which tool measures angles?", "options": ["Ruler", "Protractor", "Hammer", "Chisel"], "answer": 1},
        {"q": "What is sanding used for?", "options": ["Cutting", "Smoothing", "Joining", "Painting"], "answer": 1},
        {"q": "Which is a type of wood finish?", "options": ["Varnish", "Cement", "Paint thinner", "Glue"], "answer": 0},
    ],
}


def load_config() -> Dict[str, Any]:
    cfg: Dict[str, Any] = {
        "appName": "WorkConnect",
        "version": "4.0.0",
        "nodeHost": "0.0.0.0",
        "nodePort": 3000,
        "pythonHost": "127.0.0.1",
        "pythonPort": 5051,
        "dbPath": str(BASE_DIR / "backend" / "workconnect.db"),
        "xmlExportPath": str(BASE_DIR / "data" / "workconnect.xml"),
        "otpExpirySeconds": 300,
        "minPasswordLength": 4,
        "theme": {
            "primary": "#f97316",
            "secondary": "#ea580c",
            "background": "#ffffff",
            "surface": "#fffaf5",
        },
    }
    if not CONFIG_PATH.exists():
        return cfg

    try:
        tree = ET.parse(CONFIG_PATH)
        root = tree.getroot()
        def txt(path: str, default: str) -> str:
            el = root.find(path)
            return el.text.strip() if el is not None and el.text else default

        cfg["appName"] = txt("app/name", cfg["appName"])
        cfg["version"] = txt("app/version", cfg["version"])
        cfg["nodeHost"] = txt("server/nodeHost", cfg["nodeHost"])
        cfg["nodePort"] = int(txt("server/nodePort", str(cfg["nodePort"])))
        cfg["pythonHost"] = txt("server/pythonHost", cfg["pythonHost"])
        cfg["pythonPort"] = int(txt("server/pythonPort", str(cfg["pythonPort"])))
        cfg["dbPath"] = str((BASE_DIR / txt("database/path", "backend/workconnect.db")).resolve())
        cfg["xmlExportPath"] = str((BASE_DIR / txt("database/xmlExportPath", "data/workconnect.xml")).resolve())
        cfg["otpExpirySeconds"] = int(txt("security/otpExpirySeconds", "300"))
        cfg["minPasswordLength"] = int(txt("security/minPasswordLength", "4"))
        cfg["theme"] = {
            "primary": txt("app/theme/primary", "#f97316"),
            "secondary": txt("app/theme/secondary", "#ea580c"),
            "background": txt("app/theme/background", "#ffffff"),
            "surface": txt("app/theme/surface", "#fffaf5"),
        }
    except Exception as exc:
        print(f"[db_service] Warning: failed to parse config XML: {exc}", file=sys.stderr)
    return cfg


CONFIG = load_config()


def now_ms() -> int:
    return int(time.time() * 1000)


def normalize_phone(val: str) -> str:
    return re.sub(r"\D", "", val or "")


def hash_password(password: str, salt: Optional[str] = None) -> str:
    s = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), s.encode("utf-8"), 100_000).hex()
    return f"{s}${digest}"


def verify_password(password: str, stored: str) -> bool:
    if not stored or "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return secrets.compare_digest(candidate, expected)


def generate_referral_code(conn: sqlite3.Connection, name: str) -> str:
    prefix = re.sub(r"[^A-Z0-9]", "", (name or "WC").upper())[:3] or "WKC"
    for _ in range(20):
        suffix = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=4))
        code = f"{prefix}{suffix}"
        row = conn.execute("SELECT 1 FROM users WHERE referral_code = ?", (code,)).fetchone()
        if not row:
            return code
    return f"{prefix}{secrets.token_hex(2).upper()}"


def get_conn() -> sqlite3.Connection:
    db_file = Path(CONFIG["dbPath"])
    db_file.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_file), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                mobile TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                profession TEXT NOT NULL CHECK (profession IN ('worker', 'manager')),
                work_type TEXT DEFAULT '',
                experience TEXT DEFAULT '',
                state TEXT DEFAULT '',
                district TEXT DEFAULT '',
                city TEXT DEFAULT '',
                timing TEXT DEFAULT '',
                education TEXT DEFAULT '',
                workers_required INTEGER DEFAULT 0,
                job_roles_json TEXT DEFAULT '[]',
                trust_score INTEGER DEFAULT 0,
                verified INTEGER DEFAULT 0,
                skill_test_passed_json TEXT DEFAULT '[]',
                referral_code TEXT UNIQUE,
                referred_by TEXT DEFAULT '',
                referral_points INTEGER DEFAULT 0,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                role TEXT NOT NULL,
                workers INTEGER NOT NULL,
                city TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT DEFAULT '',
                location TEXT DEFAULT '',
                timing TEXT NOT NULL,
                experience TEXT NOT NULL,
                education TEXT DEFAULT 'Any',
                work_type TEXT NOT NULL,
                manager TEXT NOT NULL,
                manager_email TEXT NOT NULL,
                posted INTEGER NOT NULL,
                status TEXT DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY,
                job_id INTEGER NOT NULL,
                job_title TEXT NOT NULL,
                manager_email TEXT NOT NULL,
                manager_name TEXT NOT NULL,
                worker_email TEXT NOT NULL,
                worker_name TEXT NOT NULL,
                worker_mobile TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                date INTEGER NOT NULL,
                quick INTEGER DEFAULT 0,
                UNIQUE(job_id, worker_email)
            );

            CREATE TABLE IF NOT EXISTS saved_jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                worker_email TEXT NOT NULL,
                date INTEGER NOT NULL,
                UNIQUE(job_id, worker_email)
            );

            CREATE TABLE IF NOT EXISTS offers (
                id INTEGER PRIMARY KEY,
                app_id INTEGER NOT NULL UNIQUE,
                worker_email TEXT NOT NULL,
                worker_name TEXT NOT NULL,
                manager_email TEXT NOT NULL,
                manager_name TEXT NOT NULL,
                job_title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                date INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                from_email TEXT NOT NULL,
                from_name TEXT NOT NULL,
                to_email TEXT NOT NULL,
                to_name TEXT NOT NULL,
                text TEXT NOT NULL,
                date INTEGER NOT NULL,
                read INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY,
                to_email TEXT NOT NULL,
                type TEXT DEFAULT 'info',
                text TEXT NOT NULL,
                app_id INTEGER,
                worker_email TEXT DEFAULT '',
                worker_name TEXT DEFAULT '',
                job_title TEXT DEFAULT '',
                date INTEGER NOT NULL,
                read INTEGER DEFAULT 0,
                actioned INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS otps (
                email TEXT PRIMARY KEY,
                otp TEXT NOT NULL,
                expires_at INTEGER NOT NULL
            );
            """
        )
        conn.commit()


def next_unique_id(conn: sqlite3.Connection, table: str) -> int:
    row = conn.execute(f"SELECT COALESCE(MAX(id), 0) AS max_id FROM {table}").fetchone()
    return max(now_ms(), int(row["max_id"]) + 1)


def calculate_trust_score(conn: sqlite3.Connection, user_dict: Dict[str, Any]) -> int:
    fields = ["name", "mobile", "email", "workType", "experience", "state", "district", "city", "timing", "education"]
    filled = sum(1 for f in fields if user_dict.get(f))
    score = round((filled / len(fields)) * 40)
    if user_dict.get("mobile") and re.match(r"^[6-9]\d{9}$", str(user_dict["mobile"])):
        score += 15
    if user_dict.get("email") and "@" in str(user_dict["email"]):
        score += 5
    apps_count = conn.execute(
        "SELECT COUNT(*) AS c FROM applications WHERE LOWER(worker_email) = LOWER(?) AND status = 'accepted'",
        (user_dict.get("email", ""),),
    ).fetchone()["c"]
    score += min(apps_count * 10, 30)
    if user_dict.get("skillTestPassed"):
        score += 10
    return min(score, 100)


def calculate_match_score(worker: Dict[str, Any], job: Dict[str, Any]) -> int:
    score = 0
    total_weight = 100

    worker_roles = [r.lower() for r in (worker.get("jobRoles") or [])]
    job_role = (job.get("role") or "").lower()
    if job_role in worker_roles:
        score += 40
    elif any(job_role in r or r in job_role for r in worker_roles):
        score += 20

    w_city = (worker.get("city") or "").lower()
    w_dist = (worker.get("district") or "").lower()
    j_city = (job.get("city") or "").lower()
    j_dist = (job.get("district") or "").lower()
    if w_city and w_city == j_city:
        score += 30
    elif w_dist and w_dist == j_dist:
        score += 20
    elif worker.get("state") and worker.get("state") == job.get("state"):
        score += 10

    exp_levels = {"Fresher": 0, "1-2 Years": 1, "3-5 Years": 2, "5+ Years": 3}
    w_exp = exp_levels.get(worker.get("experience", ""), 0)
    j_exp = exp_levels.get(job.get("experience", ""), 0)
    if w_exp >= j_exp:
        score += 20
    elif w_exp == j_exp - 1:
        score += 10

    if worker.get("workType") and worker.get("workType") == job.get("workType"):
        score += 10

    return min(round((score / total_weight) * 100), 100)


def row_to_user(conn: sqlite3.Connection, row: sqlite3.Row) -> Dict[str, Any]:
    user = {
        "id": row["id"],
        "name": row["name"],
        "mobile": row["mobile"],
        "email": row["email"],
        "profession": row["profession"],
        "workType": row["work_type"] or "",
        "experience": row["experience"] or "",
        "state": row["state"] or "",
        "district": row["district"] or "",
        "city": row["city"] or "",
        "timing": row["timing"] or "",
        "education": row["education"] or "",
        "workersRequired": row["workers_required"] or 0,
        "jobRoles": json.loads(row["job_roles_json"] or "[]"),
        "verified": bool(row["verified"]),
        "skillTestPassed": json.loads(row["skill_test_passed_json"] or "[]"),
        "referralCode": row["referral_code"] or "",
        "referredBy": row["referred_by"] or "",
        "referralPoints": row["referral_points"] or 0,
        "createdAt": row["created_at"],
    }
    user["trustScore"] = calculate_trust_score(conn, user)
    return user


def row_to_job(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "role": row["role"],
        "workers": row["workers"],
        "city": row["city"],
        "district": row["district"],
        "state": row["state"] or "",
        "location": row["location"] or row["city"],
        "timing": row["timing"],
        "experience": row["experience"],
        "education": row["education"] or "Any",
        "workType": row["work_type"],
        "manager": row["manager"],
        "managerEmail": row["manager_email"],
        "posted": row["posted"],
        "status": row["status"],
    }


def row_to_application(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "jobId": row["job_id"],
        "jobTitle": row["job_title"],
        "managerEmail": row["manager_email"],
        "managerName": row["manager_name"],
        "workerEmail": row["worker_email"],
        "workerName": row["worker_name"],
        "workerMobile": row["worker_mobile"] or "",
        "status": row["status"],
        "date": row["date"],
        "quick": bool(row["quick"]),
    }


def row_to_offer(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "appId": row["app_id"],
        "workerEmail": row["worker_email"],
        "workerName": row["worker_name"],
        "managerEmail": row["manager_email"],
        "managerName": row["manager_name"],
        "jobTitle": row["job_title"],
        "status": row["status"],
        "date": row["date"],
    }


def row_to_message(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "from": row["from_email"],
        "fromName": row["from_name"],
        "to": row["to_email"],
        "toName": row["to_name"],
        "text": row["text"],
        "date": row["date"],
        "read": bool(row["read"]),
    }


def row_to_notification(row: sqlite3.Row) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "to": row["to_email"],
        "type": row["type"],
        "text": row["text"],
        "appId": row["app_id"],
        "workerEmail": row["worker_email"] or "",
        "workerName": row["worker_name"] or "",
        "jobTitle": row["job_title"] or "",
        "date": row["date"],
        "read": bool(row["read"]),
        "actioned": bool(row["actioned"]),
    }


def find_user_by_email(conn: sqlite3.Connection, email: str) -> Optional[sqlite3.Row]:
    return conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),)).fetchone()


def find_user_by_identifier(conn: sqlite3.Connection, identifier: str) -> Optional[sqlite3.Row]:
    ident = (identifier or "").strip()
    row = find_user_by_email(conn, ident)
    if row:
        return row
    digits = normalize_phone(ident)
    if not digits:
        return None
    for candidate in conn.execute("SELECT * FROM users").fetchall():
        if normalize_phone(candidate["mobile"]) == digits:
            return candidate
    return None


def export_xml() -> str:
    init_db()
    xml_path = Path(CONFIG["xmlExportPath"])
    xml_path.parent.mkdir(parents=True, exist_ok=True)

    root = ET.Element("workconnectExport", version=CONFIG["version"], exportedAt=str(now_ms()))
    with get_conn() as conn:
        tables = [
            ("users", "user", "SELECT id, name, mobile, email, profession, work_type, experience, state, district, city, timing, education, workers_required, job_roles_json, verified, skill_test_passed_json, referral_code, referred_by, referral_points, created_at FROM users"),
            ("jobs", "job", "SELECT * FROM jobs"),
            ("applications", "application", "SELECT * FROM applications"),
            ("savedJobs", "savedJob", "SELECT * FROM saved_jobs"),
            ("offers", "offer", "SELECT * FROM offers"),
            ("messages", "message", "SELECT * FROM messages"),
            ("notifications", "notification", "SELECT * FROM notifications"),
        ]
        for group_tag, item_tag, query in tables:
            group_el = ET.SubElement(root, group_tag)
            for row in conn.execute(query).fetchall():
                item_el = ET.SubElement(group_el, item_tag)
                for key in row.keys():
                    child = ET.SubElement(item_el, key)
                    child.text = "" if row[key] is None else str(row[key])

    ET.indent(root, space="  ")
    tree = ET.ElementTree(root)
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    return str(xml_path)


# -------------------- SERVICE OPERATIONS --------------------


def op_stats() -> Dict[str, Any]:
    with get_conn() as conn:
        workers = conn.execute("SELECT COUNT(*) AS c FROM users WHERE profession = 'worker'").fetchone()["c"]
        managers = conn.execute("SELECT COUNT(*) AS c FROM users WHERE profession = 'manager'").fetchone()["c"]
        jobs = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"]
    return {"workers": workers, "managers": managers, "jobs": jobs}


def op_register(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    profession = (payload.get("profession") or "").strip().lower()
    if profession not in ("worker", "manager"):
        return 400, {"error": "Invalid profession"}

    name = (payload.get("name") or "").strip()
    mobile = (payload.get("mobile") or "").strip()
    email = (payload.get("email") or "").strip()
    password = payload.get("password") or ""
    state = (payload.get("state") or "").strip()
    district = (payload.get("district") or "").strip()
    city = (payload.get("city") or "").strip()
    work_type = (payload.get("workType") or "").strip()
    experience = (payload.get("experience") or "").strip()
    timing = (payload.get("timing") or "").strip()
    education = (payload.get("education") or "").strip()
    job_role = (payload.get("jobRole") or "").strip()
    job_roles = payload.get("jobRoles") or ([job_role] if job_role else [])

    if profession == "worker":
        if not all([name, mobile, email, password, work_type, experience, state, district, timing]) or not job_roles:
            return 400, {"error": "Please fill all required fields"}
    else:
        if not all([name, mobile, email, password, state, district, city]):
            return 400, {"error": "Please fill all required fields"}

    if len(password) < CONFIG["minPasswordLength"]:
        return 400, {"error": f"Password must be at least {CONFIG['minPasswordLength']} characters"}

    with get_conn() as conn:
        if find_user_by_email(conn, email):
            return 409, {"error": "Email already registered"}
        digits = normalize_phone(mobile)
        for existing in conn.execute("SELECT mobile FROM users").fetchall():
            if digits and normalize_phone(existing["mobile"]) == digits:
                return 409, {"error": "Phone number already registered"}

        ref_code = generate_referral_code(conn, name)
        pw_hash = hash_password(password)
        cur = conn.execute(
            """
            INSERT INTO users (
                name, mobile, email, password_hash, profession, work_type, experience,
                state, district, city, timing, education, workers_required, job_roles_json,
                trust_score, verified, skill_test_passed_json, referral_code, referred_by,
                referral_points, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, '[]', ?, '', 0, ?)
            """,
            (
                name,
                mobile,
                email,
                pw_hash,
                profession,
                work_type,
                experience,
                state,
                district,
                city,
                timing,
                education,
                int(payload.get("workersRequired") or 0),
                json.dumps(job_roles),
                ref_code,
                now_ms(),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
        return 201, {"user": row_to_user(conn, row), "message": "Account created! Please login to continue."}


def op_login(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    identifier = (payload.get("identifier") or payload.get("email") or "").strip()
    password = payload.get("password") or ""
    if not identifier or not password:
        return 400, {"error": "Enter email/phone and password"}

    with get_conn() as conn:
        row = find_user_by_identifier(conn, identifier)
        if not row or not verify_password(password, row["password_hash"]):
            return 401, {"error": "Invalid email/phone or password"}
        return 200, {"user": row_to_user(conn, row)}


def op_send_otp(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = (payload.get("email") or "").strip()
    if not email:
        return 400, {"error": "Enter your email"}

    with get_conn() as conn:
        user = find_user_by_email(conn, email)
        if not user:
            return 404, {"error": "Invalid email"}
        otp = str(random.randint(100000, 999999))
        expires_at = now_ms() + CONFIG["otpExpirySeconds"] * 1000
        conn.execute(
            "INSERT INTO otps (email, otp, expires_at) VALUES (?, ?, ?) ON CONFLICT(email) DO UPDATE SET otp=excluded.otp, expires_at=excluded.expires_at",
            (user["email"].lower(), otp, expires_at),
        )
        conn.commit()
        return 200, {
            "email": user["email"],
            "demoOtp": otp,
            "expiresInSeconds": CONFIG["otpExpirySeconds"],
            "message": f"OTP sent to {user['email']}",
        }


def op_reset_password(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = (payload.get("email") or "").strip()
    otp = (payload.get("otp") or "").strip()
    new_password = payload.get("newPassword") or ""
    if not email or not otp or not new_password:
        return 400, {"error": "Enter OTP and new password"}
    if len(new_password) < CONFIG["minPasswordLength"]:
        return 400, {"error": f"Password must be at least {CONFIG['minPasswordLength']} characters"}

    with get_conn() as conn:
        row = conn.execute("SELECT * FROM otps WHERE email = ?", (email.lower(),)).fetchone()
        if not row:
            return 400, {"error": "Please request an OTP first"}
        if now_ms() > row["expires_at"]:
            return 400, {"error": "OTP expired. Click Resend OTP."}
        if otp != row["otp"]:
            return 400, {"error": "Invalid OTP"}
        user = find_user_by_email(conn, email)
        if not user:
            return 404, {"error": "Invalid email"}
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user["id"]))
        conn.execute("DELETE FROM otps WHERE email = ?", (email.lower(),))
        conn.commit()
        return 200, {"message": "Password reset successful!"}


def op_get_user(email: str) -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        row = find_user_by_email(conn, email)
        if not row:
            return 404, {"error": "User not found"}
        return 200, {"user": row_to_user(conn, row)}


def op_update_user(email: str, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        row = find_user_by_email(conn, email)
        if not row:
            return 404, {"error": "User not found"}

        profession = payload.get("profession", row["profession"])
        if profession not in ("worker", "manager"):
            return 400, {"error": "Invalid profession"}

        job_roles = payload.get("jobRoles")
        if job_roles is None:
            job_roles_json = row["job_roles_json"]
        else:
            job_roles_json = json.dumps(job_roles)

        conn.execute(
            """
            UPDATE users SET
                name = ?, mobile = ?, profession = ?, work_type = ?, experience = ?,
                state = ?, district = ?, city = ?, timing = ?, education = ?, job_roles_json = ?
            WHERE id = ?
            """,
            (
                payload.get("name", row["name"]),
                payload.get("mobile", row["mobile"]),
                profession,
                payload.get("workType", row["work_type"]),
                payload.get("experience", row["experience"]),
                payload.get("state", row["state"]),
                payload.get("district", row["district"]),
                payload.get("city", row["city"]),
                payload.get("timing", row["timing"]),
                payload.get("education", row["education"]),
                job_roles_json,
                row["id"],
            ),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone()
        return 200, {"user": row_to_user(conn, updated), "message": "Profile updated!"}


def op_list_jobs(params: Dict[str, List[str]]) -> Tuple[int, Dict[str, Any]]:
    q = (params.get("q", [""])[0] or "").strip().lower()
    manager_email = (params.get("managerEmail", [""])[0] or "").strip().lower()
    worker_email = (params.get("workerEmail", [""])[0] or "").strip().lower()
    include_inactive = params.get("includeInactive", ["false"])[0].lower() == "true"

    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY posted DESC").fetchall()
        jobs = [row_to_job(r) for r in rows]

        if manager_email:
            jobs = [j for j in jobs if j["managerEmail"].lower() == manager_email]
        elif not include_inactive:
            jobs = [j for j in jobs if j["status"] == "active"]

        if q:
            jobs = [
                j for j in jobs
                if q in j["title"].lower()
                or q in j["role"].lower()
                or q in j["city"].lower()
                or q in j["district"].lower()
                or q in j["state"].lower()
                or q in j["manager"].lower()
            ]

        if worker_email:
            w_row = find_user_by_email(conn, worker_email)
            if w_row:
                w = row_to_user(conn, w_row)
                for j in jobs:
                    j["matchScore"] = calculate_match_score(w, j)
                jobs.sort(key=lambda j: (j.get("matchScore", 0), j["posted"]), reverse=True)

        return 200, {"jobs": jobs}


def op_create_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    title = (payload.get("title") or "").strip()
    role = (payload.get("role") or "").strip()
    workers = int(payload.get("workers") or 0)
    city = (payload.get("city") or "").strip()
    district = (payload.get("district") or "").strip()
    timing = (payload.get("timing") or "").strip()
    experience = (payload.get("experience") or "").strip()
    education = (payload.get("education") or "Any").strip() or "Any"
    work_type = (payload.get("workType") or "Full Time").strip()
    manager_email = (payload.get("managerEmail") or "").strip()

    if not all([title, role, workers, city, district, timing, experience, manager_email]):
        return 400, {"error": "Fill all required fields"}

    with get_conn() as conn:
        mgr_row = find_user_by_email(conn, manager_email)
        manager_name = payload.get("manager") or (mgr_row["name"] if mgr_row else "Manager")
        state = payload.get("state") or (mgr_row["state"] if mgr_row else "")
        job_id = next_unique_id(conn, "jobs")
        posted = now_ms()
        conn.execute(
            """
            INSERT INTO jobs (id, title, role, workers, city, district, state, location, timing, experience, education, work_type, manager, manager_email, posted, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
            """,
            (job_id, title, role, workers, city, district, state, city, timing, experience, education, work_type, manager_name, manager_email, posted),
        )

        # Notify all workers about newly posted job
        worker_rows = conn.execute("SELECT email FROM users WHERE profession = 'worker'").fetchall()
        nid = next_unique_id(conn, "notifications")
        for idx, wr in enumerate(worker_rows):
            conn.execute(
                """
                INSERT INTO notifications (id, to_email, type, text, date, read, actioned)
                VALUES (?, ?, 'job_posted', ?, ?, 0, 0)
                """,
                (nid + idx, wr["email"], f'New job posted by {manager_name}: "{title}" ({role} · {city})', posted),
            )
        conn.commit()
        created = row_to_job(conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone())
        return 201, {"job": created, "message": "Job posted successfully!"}


def op_update_job(job_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            return 404, {"error": "Job not found"}
        title = (payload.get("title") if payload.get("title") is not None else row["title"]).strip()
        if not title:
            return 400, {"error": "Job title cannot be empty"}
        conn.execute(
            """
            UPDATE jobs SET title=?, role=?, workers=?, city=?, district=?, timing=?, experience=?, education=?, work_type=?, status=?
            WHERE id = ?
            """,
            (
                title,
                payload.get("role", row["role"]),
                int(payload.get("workers", row["workers"])),
                payload.get("city", row["city"]),
                payload.get("district", row["district"]),
                payload.get("timing", row["timing"]),
                payload.get("experience", row["experience"]),
                payload.get("education", row["education"]),
                payload.get("workType", row["work_type"]),
                payload.get("status", row["status"]),
                job_id,
            ),
        )
        conn.commit()
        updated = row_to_job(conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone())
        return 200, {"job": updated, "message": "Job updated"}


def op_delete_job(job_id: int) -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        conn.execute("DELETE FROM saved_jobs WHERE job_id = ?", (job_id,))
        conn.commit()
        if cur.rowcount == 0:
            return 404, {"error": "Job not found"}
        return 200, {"message": "Job deleted"}


def op_apply_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    job_id = int(payload.get("jobId") or 0)
    worker_email = (payload.get("workerEmail") or "").strip()
    quick = bool(payload.get("quick", False))
    if not job_id or not worker_email:
        return 400, {"error": "jobId and workerEmail are required"}

    with get_conn() as conn:
        job_row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not job_row:
            return 404, {"error": "Job not found"}
        worker_row = find_user_by_email(conn, worker_email)
        if not worker_row:
            return 404, {"error": "Worker not found"}

        existing = conn.execute(
            "SELECT 1 FROM applications WHERE job_id = ? AND LOWER(worker_email) = LOWER(?)",
            (job_id, worker_row["email"]),
        ).fetchone()
        if existing:
            return 409, {"error": "Already applied" if quick else "You have already applied for this job"}

        app_id = next_unique_id(conn, "applications")
        ts = now_ms()
        conn.execute(
            """
            INSERT INTO applications (id, job_id, job_title, manager_email, manager_name, worker_email, worker_name, worker_mobile, status, date, quick)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                app_id,
                job_id,
                job_row["title"],
                job_row["manager_email"],
                job_row["manager"],
                worker_row["email"],
                worker_row["name"],
                worker_row["mobile"],
                ts,
                1 if quick else 0,
            ),
        )
        nid = next_unique_id(conn, "notifications")
        suffix = " (Quick Apply)" if quick else ""
        conn.execute(
            """
            INSERT INTO notifications (id, to_email, type, text, app_id, worker_email, worker_name, job_title, date, read, actioned)
            VALUES (?, ?, 'application', ?, ?, ?, ?, ?, ?, 0, 0)
            """,
            (
                nid,
                job_row["manager_email"],
                f'{worker_row["name"]} applied for "{job_row["title"]}"{suffix}',
                app_id,
                worker_row["email"],
                worker_row["name"],
                job_row["title"],
                ts,
            ),
        )
        conn.commit()
        created = row_to_application(conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone())
        msg = f'Quick applied for "{job_row["title"]}"!' if quick else f'Successfully applied for "{job_row["title"]}"!'
        return 201, {"application": created, "message": msg}


def op_respond_application(app_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    status = (payload.get("status") or "").strip().lower()
    if status not in ("accepted", "rejected"):
        return 400, {"error": "Invalid status"}

    with get_conn() as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
        if not app_row:
            return 404, {"error": "Application not found"}
        conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
        conn.execute("UPDATE notifications SET actioned = 1 WHERE app_id = ?", (app_id,))
        nid = next_unique_id(conn, "notifications")
        conn.execute(
            """
            INSERT INTO notifications (id, to_email, type, text, app_id, date, read, actioned)
            VALUES (?, ?, 'application_status', ?, ?, ?, 0, 1)
            """,
            (nid, app_row["worker_email"], f'Your application for "{app_row["job_title"]}" was {status}', app_id, now_ms()),
        )
        conn.commit()
        updated = row_to_application(conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone())
        return 200, {"application": updated, "message": f"Application {status}"}


def op_toggle_saved_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    job_id = int(payload.get("jobId") or 0)
    worker_email = (payload.get("workerEmail") or "").strip()
    if not job_id or not worker_email:
        return 400, {"error": "jobId and workerEmail required"}

    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM saved_jobs WHERE job_id = ? AND LOWER(worker_email) = LOWER(?)",
            (job_id, worker_email),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM saved_jobs WHERE id = ?", (existing["id"],))
            conn.commit()
            return 200, {"saved": False, "message": "Removed from saved"}
        conn.execute(
            "INSERT INTO saved_jobs (job_id, worker_email, date) VALUES (?, ?, ?)",
            (job_id, worker_email, now_ms()),
        )
        conn.commit()
        return 200, {"saved": True, "message": "Job saved"}


def op_create_offer(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    app_id = int(payload.get("appId") or 0)
    if not app_id:
        return 400, {"error": "appId required"}

    with get_conn() as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
        if not app_row:
            return 404, {"error": "Application not found"}
        if conn.execute("SELECT 1 FROM offers WHERE app_id = ?", (app_id,)).fetchone():
            return 409, {"error": "Offer already sent"}

        oid = next_unique_id(conn, "offers")
        ts = now_ms()
        conn.execute(
            """
            INSERT INTO offers (id, app_id, worker_email, worker_name, manager_email, manager_name, job_title, status, date)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (oid, app_id, app_row["worker_email"], app_row["worker_name"], app_row["manager_email"], app_row["manager_name"], app_row["job_title"], ts),
        )
        nid = next_unique_id(conn, "notifications")
        conn.execute(
            "INSERT INTO notifications (id, to_email, type, text, date, read, actioned) VALUES (?, ?, 'offer', ?, ?, 0, 0)",
            (nid, app_row["worker_email"], f'New job offer: {app_row["job_title"]}', ts),
        )
        conn.commit()
        offer = row_to_offer(conn.execute("SELECT * FROM offers WHERE id = ?", (oid,)).fetchone())
        return 201, {"offer": offer, "message": "Job offer sent!"}


def op_respond_offer(offer_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    status = (payload.get("status") or "").strip().lower()
    if status not in ("accepted", "rejected"):
        return 400, {"error": "Invalid status"}
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
        if not row:
            return 404, {"error": "Offer not found"}
        conn.execute("UPDATE offers SET status = ? WHERE id = ?", (status, offer_id))
        conn.commit()
        offer = row_to_offer(conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone())
        return 200, {"offer": offer, "message": f"Offer {status}"}


def op_send_message(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    from_email = (payload.get("from") or "").strip()
    to_email = (payload.get("to") or "").strip()
    text = (payload.get("text") or "").strip()
    if not from_email or not to_email or not text:
        return 400, {"error": "from, to, and text are required"}

    with get_conn() as conn:
        from_user = find_user_by_email(conn, from_email)
        to_user = find_user_by_email(conn, to_email)
        from_name = payload.get("fromName") or (from_user["name"] if from_user else from_email)
        to_name = payload.get("toName") or (to_user["name"] if to_user else to_email)
        mid = next_unique_id(conn, "messages")
        ts = now_ms()
        conn.execute(
            """
            INSERT INTO messages (id, from_email, from_name, to_email, to_name, text, date, read)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (mid, from_email, from_name, to_email, to_name, text, ts),
        )
        conn.commit()
        msg = row_to_message(conn.execute("SELECT * FROM messages WHERE id = ?", (mid,)).fetchone())
        return 201, {"messageItem": msg}


def op_mark_messages_read(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = (payload.get("email") or "").strip()
    other_email = (payload.get("otherEmail") or "").strip()
    if not email or not other_email:
        return 400, {"error": "email and otherEmail required"}
    with get_conn() as conn:
        conn.execute(
            "UPDATE messages SET read = 1 WHERE LOWER(from_email) = LOWER(?) AND LOWER(to_email) = LOWER(?)",
            (other_email, email),
        )
        conn.commit()
        return 200, {"ok": True}


def op_submit_skill_test(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = (payload.get("email") or "").strip()
    role = (payload.get("role") or "Electrician").strip()
    answers = payload.get("answers") or []
    questions = SKILL_QUESTIONS.get(role, SKILL_QUESTIONS["Electrician"])
    correct = 0
    for idx, q in enumerate(questions):
        if idx < len(answers) and answers[idx] is not None:
            try:
                if int(answers[idx]) == q["answer"]:
                    correct += 1
            except (ValueError, TypeError):
                pass

    passed = correct >= 4
    with get_conn() as conn:
        row = find_user_by_email(conn, email)
        if not row:
            return 404, {"error": "User not found"}
        if passed:
            passed_list = json.loads(row["skill_test_passed_json"] or "[]")
            if role not in passed_list:
                passed_list.append(role)
            conn.execute(
                "UPDATE users SET skill_test_passed_json = ?, verified = 1 WHERE id = ?",
                (json.dumps(passed_list), row["id"]),
            )
            conn.commit()
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (row["id"],)).fetchone()
        return 200, {
            "passed": passed,
            "score": correct,
            "total": len(questions),
            "user": row_to_user(conn, updated),
            "message": f"Passed! You are now a Verified {role}!" if passed else f"You got {correct}/5. Need 4/5 to pass. Try again!",
        }


def op_apply_referral(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = (payload.get("email") or "").strip()
    code = (payload.get("code") or "").strip().upper()
    if not email or not code:
        return 400, {"error": "Enter a referral code"}

    with get_conn() as conn:
        user = find_user_by_email(conn, email)
        if not user:
            return 404, {"error": "User not found"}
        if user["referred_by"]:
            return 400, {"error": "Already used a referral code"}
        referrer = conn.execute(
            "SELECT * FROM users WHERE UPPER(referral_code) = ? AND LOWER(email) != LOWER(?)",
            (code, email),
        ).fetchone()
        if not referrer:
            return 404, {"error": "Invalid referral code"}

        conn.execute(
            "UPDATE users SET referred_by = ?, referral_points = referral_points + 10 WHERE id = ?",
            (code, user["id"]),
        )
        conn.execute(
            "UPDATE users SET referral_points = referral_points + 50 WHERE id = ?",
            (referrer["id"],),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        return 200, {"user": row_to_user(conn, updated), "message": "Referral applied! You got 10 points"}


def op_wage_estimate(role: str, city: str) -> Tuple[int, Dict[str, Any]]:
    base = WAGE_DATA.get(role, {"min": 500, "max": 1000})
    mult = CITY_MULTIPLIER.get(city, 1.0)
    return 200, {
        "role": role,
        "city": city,
        "min": round(base["min"] * mult),
        "max": round(base["max"] * mult),
    }


def op_worker_dashboard(email: str, query: str = "") -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        user_row = find_user_by_email(conn, email)
        if not user_row:
            return 404, {"error": "User not found"}
        user = row_to_user(conn, user_row)

        all_jobs = [row_to_job(r) for r in conn.execute("SELECT * FROM jobs WHERE status = 'active' ORDER BY posted DESC").fetchall()]
        for j in all_jobs:
            j["matchScore"] = calculate_match_score(user, j)
        all_jobs.sort(key=lambda j: (j["matchScore"], j["posted"]), reverse=True)

        q = query.strip().lower()
        filtered_jobs = all_jobs
        if q:
            filtered_jobs = [
                j for j in all_jobs
                if q in j["title"].lower()
                or q in j["role"].lower()
                or q in j["city"].lower()
                or q in j["district"].lower()
                or q in j["state"].lower()
                or q in j["manager"].lower()
            ]

        apps = [
            row_to_application(r)
            for r in conn.execute(
                "SELECT * FROM applications WHERE LOWER(worker_email) = LOWER(?) ORDER BY date DESC",
                (user["email"],),
            ).fetchall()
        ]
        saved_ids = [
            r["job_id"]
            for r in conn.execute(
                "SELECT job_id FROM saved_jobs WHERE LOWER(worker_email) = LOWER(?) ORDER BY date DESC",
                (user["email"],),
            ).fetchall()
        ]
        saved_jobs = [j for j in all_jobs if j["id"] in saved_ids]
        offers = [
            row_to_offer(r)
            for r in conn.execute(
                "SELECT * FROM offers WHERE LOWER(worker_email) = LOWER(?) ORDER BY date DESC",
                (user["email"],),
            ).fetchall()
        ]
        messages = [
            row_to_message(r)
            for r in conn.execute(
                "SELECT * FROM messages WHERE LOWER(from_email) = LOWER(?) OR LOWER(to_email) = LOWER(?) ORDER BY date ASC",
                (user["email"], user["email"]),
            ).fetchall()
        ]
        notifications = [
            row_to_notification(r)
            for r in conn.execute(
                "SELECT * FROM notifications WHERE LOWER(to_email) = LOWER(?) ORDER BY date DESC LIMIT 20",
                (user["email"],),
            ).fetchall()
        ]
        applied_ids = {a["jobId"] for a in apps}
        smart_matches = [j for j in all_jobs if j["id"] not in applied_ids and j["matchScore"] >= 70][:3]

        stats = {
            "available": len(all_jobs),
            "applied": len(apps),
            "pending": sum(1 for a in apps if a["status"] == "pending"),
            "accepted": sum(1 for a in apps if a["status"] == "accepted"),
            "rejected": sum(1 for a in apps if a["status"] == "rejected"),
            "saved": len(saved_jobs),
        }
        return 200, {
            "user": user,
            "stats": stats,
            "jobs": filtered_jobs,
            "smartMatches": smart_matches,
            "applications": apps,
            "savedJobIds": saved_ids,
            "savedJobs": saved_jobs,
            "offers": offers,
            "messages": messages,
            "notifications": notifications,
        }


def op_manager_dashboard(email: str) -> Tuple[int, Dict[str, Any]]:
    with get_conn() as conn:
        user_row = find_user_by_email(conn, email)
        if not user_row:
            return 404, {"error": "User not found"}
        user = row_to_user(conn, user_row)

        jobs = [
            row_to_job(r)
            for r in conn.execute(
                "SELECT * FROM jobs WHERE LOWER(manager_email) = LOWER(?) ORDER BY posted DESC",
                (user["email"],),
            ).fetchall()
        ]
        app_rows = conn.execute(
            "SELECT * FROM applications WHERE LOWER(manager_email) = LOWER(?) ORDER BY date DESC",
            (user["email"],),
        ).fetchall()
        applications = []
        for r in app_rows:
            app_d = row_to_application(r)
            w_row = find_user_by_email(conn, app_d["workerEmail"])
            if w_row:
                w = row_to_user(conn, w_row)
                app_d["workerProfile"] = w
                app_d["workerTrustScore"] = w["trustScore"]
            else:
                app_d["workerTrustScore"] = 0
            applications.append(app_d)

        offers = [
            row_to_offer(r)
            for r in conn.execute(
                "SELECT * FROM offers WHERE LOWER(manager_email) = LOWER(?) ORDER BY date DESC",
                (user["email"],),
            ).fetchall()
        ]
        messages = [
            row_to_message(r)
            for r in conn.execute(
                "SELECT * FROM messages WHERE LOWER(from_email) = LOWER(?) OR LOWER(to_email) = LOWER(?) ORDER BY date ASC",
                (user["email"], user["email"]),
            ).fetchall()
        ]
        notifications = [
            row_to_notification(r)
            for r in conn.execute(
                "SELECT * FROM notifications WHERE LOWER(to_email) = LOWER(?) ORDER BY date DESC LIMIT 25",
                (user["email"],),
            ).fetchall()
        ]

        stats = {
            "activeJobs": sum(1 for j in jobs if j["status"] == "active"),
            "applications": len(applications),
            "pending": sum(1 for a in applications if a["status"] == "pending"),
            "accepted": sum(1 for a in applications if a["status"] == "accepted"),
            "rejected": sum(1 for a in applications if a["status"] == "rejected"),
        }
        return 200, {
            "user": user,
            "stats": stats,
            "jobs": jobs,
            "applications": applications,
            "offers": offers,
            "messages": messages,
            "notifications": notifications,
        }


# -------------------- HTTP SERVER --------------------


class RequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep stdout clean; Node.js logs requests

    def _send_json(self, status: int, data: Dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        try:
            if path == "/health":
                self._send_json(200, {"status": "ok", "engine": "sqlite3", "dbPath": CONFIG["dbPath"]})
                return

            if path == "/api/config":
                self._send_json(200, {
                    "appName": CONFIG["appName"],
                    "version": CONFIG["version"],
                    "theme": CONFIG["theme"],
                    "locations": LOCATIONS,
                    "jobRoles": JOB_ROLES,
                    "wageData": WAGE_DATA,
                    "cityMultiplier": CITY_MULTIPLIER,
                    "skillQuestions": SKILL_QUESTIONS,
                })
                return

            if path == "/api/stats":
                self._send_json(200, op_stats())
                return

            if path == "/api/prefs":
                lang = "en"
                try:
                    if PREFS_PATH.exists():
                        lang = json.loads(PREFS_PATH.read_text(encoding="utf-8")).get("lang", "en")
                except Exception:
                    pass
                if lang not in ("en", "te", "hi"):
                    lang = "en"
                self._send_json(200, {"lang": lang})
                return

            if path == "/api/jobs":
                code, res = op_list_jobs(params)
                self._send_json(code, res)
                return

            if path.startswith("/api/users/"):
                email = urllib.parse.unquote(path[len("/api/users/"):])
                code, res = op_get_user(email)
                self._send_json(code, res)
                return

            if path == "/api/dashboard/worker":
                email = params.get("email", [""])[0]
                q = params.get("q", [""])[0]
                code, res = op_worker_dashboard(email, q)
                self._send_json(code, res)
                return

            if path == "/api/dashboard/manager":
                email = params.get("email", [""])[0]
                code, res = op_manager_dashboard(email)
                self._send_json(code, res)
                return

            if path == "/api/applications":
                worker_email = params.get("workerEmail", [""])[0]
                manager_email = params.get("managerEmail", [""])[0]
                with get_conn() as conn:
                    if worker_email:
                        rows = conn.execute("SELECT * FROM applications WHERE LOWER(worker_email)=LOWER(?) ORDER BY date DESC", (worker_email,)).fetchall()
                    elif manager_email:
                        rows = conn.execute("SELECT * FROM applications WHERE LOWER(manager_email)=LOWER(?) ORDER BY date DESC", (manager_email,)).fetchall()
                    else:
                        rows = conn.execute("SELECT * FROM applications ORDER BY date DESC").fetchall()
                    self._send_json(200, {"applications": [row_to_application(r) for r in rows]})
                return

            if path == "/api/saved-jobs":
                worker_email = params.get("workerEmail", [""])[0]
                with get_conn() as conn:
                    rows = conn.execute(
                        "SELECT j.* FROM jobs j INNER JOIN saved_jobs s ON s.job_id = j.id WHERE LOWER(s.worker_email)=LOWER(?) ORDER BY s.date DESC",
                        (worker_email,),
                    ).fetchall()
                    self._send_json(200, {"savedJobs": [row_to_job(r) for r in rows]})
                return

            if path == "/api/offers":
                worker_email = params.get("workerEmail", [""])[0]
                manager_email = params.get("managerEmail", [""])[0]
                with get_conn() as conn:
                    if worker_email:
                        rows = conn.execute("SELECT * FROM offers WHERE LOWER(worker_email)=LOWER(?) ORDER BY date DESC", (worker_email,)).fetchall()
                    elif manager_email:
                        rows = conn.execute("SELECT * FROM offers WHERE LOWER(manager_email)=LOWER(?) ORDER BY date DESC", (manager_email,)).fetchall()
                    else:
                        rows = conn.execute("SELECT * FROM offers ORDER BY date DESC").fetchall()
                    self._send_json(200, {"offers": [row_to_offer(r) for r in rows]})
                return

            if path == "/api/messages":
                email = params.get("email", [""])[0]
                other = params.get("otherEmail", [""])[0]
                with get_conn() as conn:
                    if email and other:
                        rows = conn.execute(
                            "SELECT * FROM messages WHERE (LOWER(from_email)=LOWER(?) AND LOWER(to_email)=LOWER(?)) OR (LOWER(from_email)=LOWER(?) AND LOWER(to_email)=LOWER(?)) ORDER BY date ASC",
                            (email, other, other, email),
                        ).fetchall()
                    elif email:
                        rows = conn.execute(
                            "SELECT * FROM messages WHERE LOWER(from_email)=LOWER(?) OR LOWER(to_email)=LOWER(?) ORDER BY date ASC",
                            (email, email),
                        ).fetchall()
                    else:
                        rows = []
                    self._send_json(200, {"messages": [row_to_message(r) for r in rows]})
                return

            if path == "/api/notifications":
                email = params.get("email", [""])[0]
                with get_conn() as conn:
                    rows = conn.execute(
                        "SELECT * FROM notifications WHERE LOWER(to_email)=LOWER(?) ORDER BY date DESC LIMIT 30",
                        (email,),
                    ).fetchall()
                    self._send_json(200, {"notifications": [row_to_notification(r) for r in rows]})
                return

            if path == "/api/wage-estimate":
                role = params.get("role", ["Electrician"])[0]
                city = params.get("city", [""])[0]
                code, res = op_wage_estimate(role, city)
                self._send_json(code, res)
                return

            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json()

            if path == "/api/auth/register":
                code, res = op_register(body)
                self._send_json(code, res)
                return
            if path == "/api/auth/login":
                code, res = op_login(body)
                self._send_json(code, res)
                return
            if path == "/api/auth/forgot/send-otp":
                code, res = op_send_otp(body)
                self._send_json(code, res)
                return
            if path == "/api/auth/forgot/reset":
                code, res = op_reset_password(body)
                self._send_json(code, res)
                return
            if path == "/api/jobs":
                code, res = op_create_job(body)
                self._send_json(code, res)
                return
            if path == "/api/applications":
                code, res = op_apply_job(body)
                self._send_json(code, res)
                return
            if path == "/api/saved-jobs/toggle":
                code, res = op_toggle_saved_job(body)
                self._send_json(code, res)
                return
            if path == "/api/offers":
                code, res = op_create_offer(body)
                self._send_json(code, res)
                return
            if path == "/api/messages":
                code, res = op_send_message(body)
                self._send_json(code, res)
                return
            if path == "/api/messages/mark-read":
                code, res = op_mark_messages_read(body)
                self._send_json(code, res)
                return
            if path == "/api/skill-test/submit":
                code, res = op_submit_skill_test(body)
                self._send_json(code, res)
                return
            if path == "/api/referrals/apply":
                code, res = op_apply_referral(body)
                self._send_json(code, res)
                return
            if path == "/api/wage-estimate":
                code, res = op_wage_estimate(body.get("role", "Electrician"), body.get("city", ""))
                self._send_json(code, res)
                return
            if path == "/api/export-xml":
                out_path = export_xml()
                self._send_json(200, {"xmlPath": out_path, "message": "XML exported successfully"})
                return
            if path == "/api/prefs":
                lang = str(body.get("lang", "en")).strip().lower()
                if lang not in ("en", "te", "hi"):
                    self._send_json(400, {"error": "Unsupported language"})
                    return
                PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
                PREFS_PATH.write_text(json.dumps({"lang": lang}), encoding="utf-8")
                self._send_json(200, {"lang": lang})
                return

            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json()
            if path.startswith("/api/users/"):
                email = urllib.parse.unquote(path[len("/api/users/"):])
                code, res = op_update_user(email, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/jobs/"):
                job_id = int(path[len("/api/jobs/"):])
                code, res = op_update_job(job_id, body)
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_PATCH(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json()
            if path.startswith("/api/applications/"):
                app_id = int(path[len("/api/applications/"):])
                code, res = op_respond_application(app_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/offers/"):
                offer_id = int(path[len("/api/offers/"):])
                code, res = op_respond_offer(offer_id, body)
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path.startswith("/api/jobs/"):
                job_id = int(path[len("/api/jobs/"):])
                code, res = op_delete_job(job_id)
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


def serve() -> None:
    init_db()
    host = CONFIG["pythonHost"]
    port = CONFIG["pythonPort"]
    server = ThreadingHTTPServer((host, port), RequestHandler)
    print(f"[db_service] SQLite service listening on http://{host}:{port} (db: {CONFIG['dbPath']})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="WorkConnect Python SQLite Service")
    parser.add_argument("--init", action="store_true", help="Initialize SQLite database tables")
    parser.add_argument("--export-xml", action="store_true", help="Export SQLite data to XML")
    parser.add_argument("--serve", action="store_true", help="Start HTTP SQLite service")
    args = parser.parse_args()

    if args.init:
        init_db()
        print(f"[db_service] Initialized SQLite database at {CONFIG['dbPath']}")
    if args.export_xml:
        out = export_xml()
        print(f"[db_service] Exported XML snapshot to {out}")
    if args.serve or (not args.init and not args.export_xml):
        serve()


if __name__ == "__main__":
    main()
