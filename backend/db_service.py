#!/usr/bin/env python3
"""
WorkConnect Python Supabase Database Engine & Microservice.
Reads configuration from config/app-config.xml and .env, persists data to
Supabase Postgres via the PostgREST Data API using only Python stdlib,
exports XML snapshots, and serves internal JSON endpoints for the Node.js gateway.
"""

from __future__ import annotations

import argparse
import base64
import collections
import datetime
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    from backend.qr_svg import qr_svg
    from backend.ranking_engine import (
        check_minimum_wage,
        evaluate_ranking_benchmark,
        rank_workers_for_job,
    )
    from backend.geo_voice import (
        build_telugu_job_alert,
        lookup_pincode_or_village,
        parse_voice_query,
    )
except ImportError:
    from qr_svg import qr_svg
    from ranking_engine import (
        check_minimum_wage,
        evaluate_ranking_benchmark,
        rank_workers_for_job,
    )
    from geo_voice import (
        build_telugu_job_alert,
        lookup_pincode_or_village,
        parse_voice_query,
    )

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

# Approximate city/district center coordinates (lat, lng) used as fallback
# when a user or job does not supply exact GPS coordinates.
CITY_COORDS: Dict[str, Tuple[float, float]] = {
    # Andhra Pradesh
    "visakhapatnam": (17.6868, 83.2185),
    "vizianagaram": (18.1067, 83.3956),
    "anakapalle": (17.6913, 83.0039),
    "bheemunipatnam": (17.8902, 83.4525),
    "guntur": (16.3067, 80.4365),
    "tenali": (16.2437, 80.6400),
    "mangalagiri": (16.4307, 80.5681),
    "ponnur": (16.0667, 80.5667),
    "krishna": (16.5062, 80.6480),
    "vijayawada": (16.5062, 80.6480),
    "machilipatnam": (16.1875, 81.1389),
    "gudivada": (16.4345, 80.9939),
    "nuzvid": (16.7880, 80.8465),
    "chittoor": (13.2172, 79.1003),
    "tirupati": (13.6288, 79.4192),
    "madanapalle": (13.5503, 78.5029),
    "punganur": (13.3667, 78.5833),
    # Telangana
    "hyderabad": (17.3850, 78.4867),
    "secunderabad": (17.4399, 78.4983),
    "gachibowli": (17.4401, 78.3489),
    "madhapur": (17.4483, 78.3915),
    "warangal": (17.9689, 79.5941),
    "hanamkonda": (18.0091, 79.5603),
    "kazipet": (17.9774, 79.5074),
    "karimnagar": (18.4386, 79.1288),
    "ramagundam": (18.7557, 79.4744),
    "jagtial": (18.7909, 78.9120),
    "nizamabad": (18.6725, 78.0941),
    "bodhan": (18.6626, 77.9016),
    "kamareddy": (18.3167, 78.3500),
    # Tamil Nadu
    "chennai": (13.0827, 80.2707),
    "t nagar": (13.0418, 80.2341),
    "anna nagar": (13.0850, 80.2101),
    "adyar": (13.0012, 80.2565),
    "velachery": (12.9815, 80.2180),
    "tambaram": (12.9249, 80.1000),
    "coimbatore": (11.0168, 76.9558),
    "pollachi": (10.6609, 77.0048),
    "mettupalayam": (11.2990, 76.9350),
    "madurai": (9.9252, 78.1198),
    "melur": (10.0323, 78.3389),
    "usilampatti": (9.9670, 77.7885),
    "salem": (11.6643, 78.1460),
    "attur": (11.5983, 78.6003),
    "mettur": (11.7863, 77.8008),
    # Karnataka
    "bangalore": (12.9716, 77.5946),
    "whitefield": (12.9698, 77.7500),
    "koramangala": (12.9352, 77.6245),
    "indiranagar": (12.9784, 77.6408),
    "electronic city": (12.8399, 77.6770),
    "mysore": (12.2958, 76.6394),
    "nanjangud": (12.1198, 76.6820),
    "hunsur": (12.3039, 76.2901),
    "hubli": (15.3647, 75.1240),
    "dharwad": (15.4589, 75.0078),
    "gadag": (15.4319, 75.6355),
    "mangalore": (12.9141, 74.8560),
    "udupi": (13.3409, 74.7421),
    "puttur": (12.7599, 75.2030),
    # Maharashtra
    "mumbai": (19.0760, 72.8777),
    "andheri": (19.1136, 72.8697),
    "bandra": (19.0596, 72.8295),
    "dadar": (19.0178, 72.8478),
    "thane": (19.2183, 72.9781),
    "navi mumbai": (19.0330, 73.0297),
    "pune": (18.5204, 73.8567),
    "pimpri": (18.6298, 73.7997),
    "chinchwad": (18.6279, 73.8009),
    "hinjewadi": (18.5913, 73.7389),
    "nagpur": (21.1458, 79.0882),
    "kamptee": (21.2248, 79.1984),
    "katol": (21.2737, 78.5877),
    "nashik": (19.9975, 73.7898),
    "malegaon": (20.5579, 74.5089),
    "sinnar": (19.8454, 73.9987),
    # Delhi
    "delhi": (28.6139, 77.2090),
    "new delhi": (28.6139, 77.2090),
    "karol bagh": (28.6514, 77.1907),
    "connaught place": (28.6315, 77.2167),
    "dwarka": (28.5921, 77.0460),
    "rohini": (28.7495, 77.0565),
    "saket": (28.5245, 77.2066),
    "south delhi": (28.5245, 77.2066),
    "hauz khas": (28.5494, 77.2001),
    "greater kailash": (28.5482, 77.2422),
    "north delhi": (28.7041, 77.1025),
    "model town": (28.7159, 77.1912),
    "civil lines": (28.6814, 77.2227),
    "kamla nagar": (28.6808, 77.2044),
    "east delhi": (28.6279, 77.2940),
    "laxmi nagar": (28.6304, 77.2773),
    "mayur vihar": (28.6091, 77.2959),
    "preet vihar": (28.6410, 77.2950),
}

DEFAULT_NOTIFY_RADIUS_KM = 5.0
ATTENDANCE_OTP_TTL_MS = 24 * 60 * 60 * 1000
MAX_ATTENDANCE_ATTEMPTS = 5
VALID_WAGE_UNITS = {"day", "hour", "job"}
VALID_PAYMENT_METHODS = {"upi", "cash", "bank_transfer"}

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

REFERRAL_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
USER_PUBLIC_COLUMNS = (
    "id,name,mobile,email,profession,work_type,experience,state,district,city,"
    "timing,education,workers_required,job_roles,trust_score,verified,"
    "skill_test_passed,referral_code,referred_by,referral_points,"
    "latitude,longitude,location_updated_at,created_at"
)
USER_EXTENDED_COLUMNS = (
    f"{USER_PUBLIC_COLUMNS},village,pincode,otp_verified,otp_verified_at,"
    "avg_rating,rating_count,shows_count,no_shows_count"
)
USER_AUTH_COLUMNS = f"{USER_PUBLIC_COLUMNS},password_hash"
VALID_PROFESSIONS = {"worker", "manager", "employer", "admin"}
VALID_REPORT_CATEGORIES = {"fraud", "harassment", "underpayment", "no_show", "fake_job", "other"}
VALID_REPORT_STATUSES = {"open", "reviewing", "resolved", "dismissed"}
MAX_VOICE_NOTE_SECONDS = 60
MAX_VOICE_NOTE_BYTES = 1_500_000  # ~1.5 MB base64 cap (~60s compressed audio)
TOKEN_TTL_SECONDS = 24 * 60 * 60
_RUNTIME_SECRET = secrets.token_hex(32)


def get_auth_secret() -> bytes:
    env_secret = (os.environ.get("AUTH_SECRET") or os.environ.get("SESSION_SECRET") or "").strip()
    return (env_secret or _RUNTIME_SECRET).encode("utf-8")


def canonical_role(profession: str) -> str:
    p = (profession or "").strip().lower()
    if p in ("manager", "employer"):
        return "employer"
    if p == "admin":
        return "admin"
    return "worker"


def create_session_token(email: str, profession: str) -> str:
    payload = {
        "email": normalize_email(email),
        "role": canonical_role(profession),
        "profession": (profession or "worker").strip().lower(),
        "exp": int(time.time()) + TOKEN_TTL_SECONDS,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")
    sig = hmac.new(get_auth_secret(), b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode("ascii")
    return f"{b64}.{sig_b64}"


def verify_session_token(token: str) -> Optional[Dict[str, Any]]:
    if not token or "." not in token:
        return None
    parts = token.strip().split(".", 1)
    if len(parts) != 2:
        return None
    b64, sig_b64 = parts
    expected = hmac.new(get_auth_secret(), b64.encode("ascii"), hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected).rstrip(b"=").decode("ascii")
    if not hmac.compare_digest(sig_b64, expected_b64):
        return None
    try:
        padded = b64 + "=" * (-len(b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


class SlidingWindowRateLimiter:
    """Thread-safe in-memory per-IP rate limiter."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: Dict[Tuple[str, str], collections.deque[float]] = {}

    def allow(self, client_ip: str, bucket: str, limit: int, window_sec: float = 60.0) -> Tuple[bool, int]:
        now = time.monotonic()
        key = (client_ip or "unknown", bucket)
        with self._lock:
            dq = self._hits.setdefault(key, collections.deque())
            cutoff = now - window_sec
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(math.ceil(window_sec - (now - dq[0]))))
                return False, retry_after
            dq.append(now)
            return True, 0


RATE_LIMITER = SlidingWindowRateLimiter()
RATE_LIMIT_RULES: List[Tuple[str, int, float]] = [
    ("auth", 20, 60.0),      # Login / register / OTP endpoints
    ("write", 45, 60.0),     # Mutations (jobs, apply, payments, ratings, reports)
    ("voice", 30, 60.0),     # Voice parse / voice note / IVR alerts
    ("read", 120, 60.0),     # General reads
]


def _classify_rate_bucket(method: str, path: str) -> Tuple[str, int, float]:
    if path.startswith("/api/auth/"):
        return RATE_LIMIT_RULES[0]
    if path.startswith("/api/voice/") or path.endswith("/voice-note") or path.endswith("/ivr-alert"):
        return RATE_LIMIT_RULES[2]
    if method in ("POST", "PUT", "PATCH", "DELETE"):
        return RATE_LIMIT_RULES[1]
    return RATE_LIMIT_RULES[3]


def log_audit(
    action: str,
    actor_email: str = "",
    actor_role: str = "",
    target_type: str = "",
    target_id: str = "",
    status: str = "ok",
    ip_address: str = "",
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Append an entry to public.audit_logs without leaking secrets or crashing requests."""
    safe_meta: Dict[str, Any] = {}
    if isinstance(metadata, dict):
        for k, v in metadata.items():
            lk = str(k).lower()
            if any(s in lk for s in ("password", "secret", "token", "otp", "key", "hash")):
                continue
            safe_meta[str(k)] = v
    try:
        DB.insert(
            "audit_logs",
            {
                "actor_email": normalize_email(actor_email),
                "actor_role": str(actor_role or "")[:24],
                "action": str(action)[:80],
                "target_type": str(target_type)[:40],
                "target_id": str(target_id)[:60],
                "status": status if status in ("ok", "denied", "error") else "ok",
                "ip_address": str(ip_address or "")[:64],
                "metadata": safe_meta,
                "created_at": now_ms(),
            },
            select="id",
        )
    except Exception:
        # Never crash core flows if audit table migration hasn't been applied yet
        pass
VALID_JOB_STATUSES = {"active", "closed", "inactive"}
REQUIRED_TABLES = (
    "users",
    "jobs",
    "applications",
    "saved_jobs",
    "offers",
    "messages",
    "notifications",
    "otps",
    "attendance",
    "payments",
    "call_logs",
)


def load_dotenv_files() -> None:
    """Load simple KEY=VALUE entries from .env and backend/.env without overriding process env."""
    for env_path in (BASE_DIR / ".env", BASE_DIR / "backend" / ".env"):
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[7:].strip()
                if "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                if not key:
                    continue
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                os.environ.setdefault(key, value)
        except Exception as exc:
            print(f"[db_service] Warning: failed to read {env_path.name}: {exc}", file=sys.stderr)


def load_config() -> Dict[str, Any]:
    load_dotenv_files()
    cfg: Dict[str, Any] = {
        "appName": "WorkConnect",
        "version": "4.0.0",
        "nodeHost": "0.0.0.0",
        "nodePort": 3000,
        "pythonHost": "127.0.0.1",
        "pythonPort": 5051,
        "engine": "supabase",
        "supabaseUrl": "",
        "supabaseSchema": "public",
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
    if CONFIG_PATH.exists():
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
            cfg["engine"] = txt("database/engine", cfg["engine"])
            cfg["supabaseUrl"] = txt("database/url", cfg["supabaseUrl"]).rstrip("/")
            cfg["supabaseSchema"] = txt("database/schema", cfg["supabaseSchema"])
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

    env_url = (os.environ.get("SUPABASE_URL") or "").strip().rstrip("/")
    if env_url:
        cfg["supabaseUrl"] = env_url
    env_schema = (os.environ.get("SUPABASE_SCHEMA") or "").strip()
    if env_schema:
        cfg["supabaseSchema"] = env_schema
    return cfg


CONFIG = load_config()


class SupabaseError(Exception):
    def __init__(
        self,
        status: int,
        message: str,
        code: str = "",
        details: str = "",
        hint: str = "",
    ) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code
        self.details = details
        self.hint = hint


def pg_quote(value: str) -> str:
    """Quote a literal value for PostgREST logical-tree filters (or / in)."""
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def pg_in(values: Iterable[str]) -> str:
    return f"in.({','.join(pg_quote(v) for v in values)})"


def parse_content_range_total(content_range: str) -> int:
    # Format examples: "0-0/42", "*/42", "*/0"
    if not content_range or "/" not in content_range:
        return 0
    total = content_range.rsplit("/", 1)[-1].strip()
    return int(total) if total.isdigit() else 0


class SupabaseClient:
    """Minimal stdlib-only PostgREST client for Supabase server-side backend use."""

    def __init__(self) -> None:
        self.timeout = 15.0

    def _get_credentials(self) -> Tuple[str, str, str]:
        load_dotenv_files()
        url = (os.environ.get("SUPABASE_URL") or CONFIG.get("supabaseUrl") or "").strip().rstrip("/")
        schema = (os.environ.get("SUPABASE_SCHEMA") or CONFIG.get("supabaseSchema") or "public").strip()
        key = (
            os.environ.get("SUPABASE_SECRET_KEY")
            or os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
            or ""
        ).strip()

        if not url or not url.startswith(("https://", "http://")):
            raise SupabaseError(
                503,
                "SUPABASE_URL is not configured. Copy .env.example to .env and set SUPABASE_URL.",
            )
        if not key:
            raise SupabaseError(
                503,
                "SUPABASE_SECRET_KEY is not configured. Copy .env.example to .env and set your Supabase secret key (sb_secret_...).",
            )
        if key.startswith("sb_publishable_"):
            raise SupabaseError(
                503,
                "SUPABASE_SECRET_KEY must be a server-side secret key (sb_secret_...) or legacy service_role key, not a publishable key.",
            )
        return url, schema, key

    def is_configured(self) -> bool:
        try:
            self._get_credentials()
            return True
        except SupabaseError:
            return False

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[List[Tuple[str, str]]] = None,
        json_body: Optional[Any] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Any, Dict[str, str]]:
        base_url, schema, key = self._get_credentials()
        query = f"?{urllib.parse.urlencode(params, quote_via=urllib.parse.quote)}" if params else ""
        full_url = f"{base_url}/rest/v1/{path.lstrip('/')}{query}"

        headers: Dict[str, str] = {
            "apikey": key,
            "Accept": "application/json",
            "User-Agent": f"WorkConnect-Backend/{CONFIG['version']}",
        }
        # New opaque sb_secret_ keys must be sent on apikey only, not Authorization: Bearer.
        if not key.startswith("sb_"):
            headers["Authorization"] = f"Bearer {key}"

        if schema and schema != "public":
            if method in ("GET", "HEAD"):
                headers["Accept-Profile"] = schema
            else:
                headers["Content-Profile"] = schema

        data: Optional[bytes] = None
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        if extra_headers:
            headers.update(extra_headers)

        req = urllib.request.Request(full_url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                parsed = json.loads(raw) if raw else None
                return resp.status, parsed, resp_headers
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            code = ""
            details = ""
            hint = ""
            msg = f"Supabase request failed ({exc.code})"
            try:
                err_obj = json.loads(raw)
                if isinstance(err_obj, dict):
                    code = str(err_obj.get("code") or "")
                    details = str(err_obj.get("details") or "")
                    hint = str(err_obj.get("hint") or "")
                    msg = str(err_obj.get("message") or msg)
            except Exception:
                pass
            if exc.code in (401, 403):
                msg = (
                    "Supabase authentication failed. Verify SUPABASE_SECRET_KEY in .env "
                    "is a valid server-side secret (sb_secret_...) or service_role key."
                )
            raise SupabaseError(exc.code, msg, code=code, details=details, hint=hint) from exc
        except urllib.error.URLError as exc:
            raise SupabaseError(503, f"Cannot reach Supabase API: {exc.reason}") from exc
        except TimeoutError as exc:
            raise SupabaseError(504, "Supabase request timed out") from exc

    def select(
        self,
        table: str,
        params: Optional[List[Tuple[str, str]]] = None,
    ) -> List[Dict[str, Any]]:
        _, data, _ = self._request("GET", table, params=params)
        return data if isinstance(data, list) else []

    def count(
        self,
        table: str,
        params: Optional[List[Tuple[str, str]]] = None,
    ) -> int:
        query_params = list(params or [])
        query_params.append(("select", "id"))
        query_params.append(("limit", "0"))
        _, _, headers = self._request(
            "GET",
            table,
            params=query_params,
            extra_headers={"Prefer": "count=exact"},
        )
        return parse_content_range_total(headers.get("content-range", ""))

    def insert(
        self,
        table: str,
        payload: Any,
        select: str = "*",
        upsert: bool = False,
        on_conflict: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params: List[Tuple[str, str]] = [("select", select)]
        prefer_parts = ["return=representation"]
        if upsert:
            prefer_parts.append("resolution=merge-duplicates")
            if on_conflict:
                params.append(("on_conflict", on_conflict))
        _, data, _ = self._request(
            "POST",
            table,
            params=params,
            json_body=payload,
            extra_headers={"Prefer": ",".join(prefer_parts)},
        )
        return data if isinstance(data, list) else []

    def update(
        self,
        table: str,
        params: List[Tuple[str, str]],
        payload: Dict[str, Any],
        select: str = "*",
    ) -> List[Dict[str, Any]]:
        query_params = list(params)
        query_params.append(("select", select))
        _, data, _ = self._request(
            "PATCH",
            table,
            params=query_params,
            json_body=payload,
            extra_headers={"Prefer": "return=representation"},
        )
        return data if isinstance(data, list) else []

    def delete(
        self,
        table: str,
        params: List[Tuple[str, str]],
        select: str = "id",
    ) -> List[Dict[str, Any]]:
        query_params = list(params)
        query_params.append(("select", select))
        _, data, _ = self._request(
            "DELETE",
            table,
            params=query_params,
            extra_headers={"Prefer": "return=representation"},
        )
        return data if isinstance(data, list) else []

    def rpc(self, fn_name: str, payload: Dict[str, Any]) -> Any:
        _, data, _ = self._request("POST", f"rpc/{fn_name}", json_body=payload)
        return data

    def ping(self) -> None:
        self._request("GET", "users", params=[("select", "id"), ("limit", "1")])


DB = SupabaseClient()


def now_ms() -> int:
    return int(time.time() * 1000)


def normalize_email(val: str) -> str:
    return (val or "").strip().lower()


def normalize_phone(val: str) -> str:
    return re.sub(r"\D", "", val or "")


def mask_phone(mobile: str) -> str:
    digits = normalize_phone(mobile)
    if len(digits) < 4:
        return "••••"
    return f"••••••{digits[-4:]}"


def parse_coord(val: Any, min_val: float, max_val: float) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        num = float(val)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(num) or num < min_val or num > max_val:
        return None
    return round(num, 6)


def parse_positive_float(val: Any) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        num = float(val)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(num) or num <= 0:
        return None
    return round(num, 2)


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(r * c, 2)


def resolve_coords(
    lat: Any,
    lng: Any,
    city: str = "",
    district: str = "",
) -> Tuple[Optional[float], Optional[float], str]:
    p_lat = parse_coord(lat, -90.0, 90.0)
    p_lng = parse_coord(lng, -180.0, 180.0)
    if p_lat is not None and p_lng is not None:
        return p_lat, p_lng, "exact"
    for candidate in (city, district):
        key = (candidate or "").strip().lower()
        if key and key in CITY_COORDS:
            c_lat, c_lng = CITY_COORDS[key]
            return c_lat, c_lng, "city_center"
    return None, None, "none"


def format_wage_display(amount: Any, unit: str = "day") -> str:
    try:
        amt = float(amount or 0)
    except (ValueError, TypeError):
        return ""
    if amt <= 0:
        return ""
    amt_str = str(int(amt)) if amt == int(amt) else f"{amt:.2f}"
    return f"₹{amt_str}/{unit or 'day'}"


def generate_masked_bridge(app_id: int) -> Tuple[str, str]:
    suffix = ((app_id * 7919) % 9000) + 1000
    ext = ((app_id * 1301) % 9000) + 1000
    return f"+91-80-4090-{suffix:04d}", f"{ext:04d}"


def generate_attendance_codes(app_id: int) -> Tuple[str, str]:
    otp = str(secrets.randbelow(900_000) + 100_000)
    qr_token = f"WC-ATT:{app_id}:{secrets.token_hex(4).upper()}"
    return otp, qr_token


def is_valid_iso_date(val: str) -> bool:
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", val or ""):
        return False
    try:
        datetime.date.fromisoformat(val)
        return True
    except ValueError:
        return False


def ensure_attendance_row(app_row: Dict[str, Any]) -> Dict[str, Any]:
    app_id = int(app_row["id"])
    existing = DB.select("attendance", [("app_id", f"eq.{app_id}"), ("limit", "1")])
    if existing:
        return existing[0]
    ts = now_ms()
    otp, qr_token = generate_attendance_codes(app_id)
    try:
        rows = DB.insert(
            "attendance",
            {
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "worker_email": normalize_email(app_row["worker_email"]),
                "manager_email": normalize_email(app_row["manager_email"]),
                "otp_code": otp,
                "qr_token": qr_token,
                "status": "pending",
                "method": "",
                "otp_expires_at": ts + ATTENDANCE_OTP_TTL_MS,
                "otp_attempts": 0,
                "created_at": ts,
                "updated_at": ts,
            },
        )
        return rows[0]
    except SupabaseError as exc:
        if exc.code == "23505":
            retry = DB.select("attendance", [("app_id", f"eq.{app_id}"), ("limit", "1")])
            if retry:
                return retry[0]
        raise


def ensure_payment_row(app_row: Dict[str, Any], job_row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    app_id = int(app_row["id"])
    existing = DB.select("payments", [("app_id", f"eq.{app_id}"), ("limit", "1")])
    if existing:
        return existing[0]
    wage_amt = parse_positive_float((job_row or {}).get("wage_amount"))
    if wage_amt is None:
        return None
    wage_unit = str((job_row or {}).get("wage_unit") or "day").strip().lower()
    if wage_unit not in VALID_WAGE_UNITS:
        wage_unit = "day"
    ts = now_ms()
    try:
        rows = DB.insert(
            "payments",
            {
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "worker_email": normalize_email(app_row["worker_email"]),
                "worker_name": app_row["worker_name"],
                "manager_email": normalize_email(app_row["manager_email"]),
                "manager_name": app_row["manager_name"],
                "job_title": app_row["job_title"],
                "amount": wage_amt,
                "currency": "INR",
                "wage_unit": wage_unit,
                "status": "pending",
                "payment_method": "",
                "reference_note": "",
                "created_at": ts,
                "updated_at": ts,
            },
        )
        return rows[0]
    except SupabaseError as exc:
        if exc.code == "23505":
            retry = DB.select("payments", [("app_id", f"eq.{app_id}"), ("limit", "1")])
            if retry:
                return retry[0]
        raise


def ensure_list(value: Any) -> List[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []
    return []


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


def generate_referral_code(name: str) -> str:
    prefix = re.sub(r"[^A-Z0-9]", "", (name or "WC").upper())[:3] or "WKC"
    for _ in range(20):
        suffix = "".join(secrets.choice(REFERRAL_ALPHABET) for _ in range(4))
        code = f"{prefix}{suffix}"
        existing = DB.select("users", [("select", "id"), ("referral_code", f"eq.{code}"), ("limit", "1")])
        if not existing:
            return code
    return f"{prefix}{secrets.token_hex(2).upper()}"


def init_db() -> None:
    """Verify Supabase credentials and ensure required tables exist."""
    for table in REQUIRED_TABLES:
        col = "email" if table == "otps" else "id"
        DB._request("GET", table, params=[("select", col), ("limit", "1")])


def fetch_accepted_counts_by_email(emails: Iterable[str]) -> Dict[str, int]:
    unique_emails = sorted({normalize_email(e) for e in emails if normalize_email(e)})
    if not unique_emails:
        return {}
    rows = DB.select(
        "applications",
        [
            ("select", "worker_email"),
            ("worker_email", pg_in(unique_emails)),
            ("status", "eq.accepted"),
        ],
    )
    counts: Dict[str, int] = {e: 0 for e in unique_emails}
    for row in rows:
        em = normalize_email(row.get("worker_email", ""))
        counts[em] = counts.get(em, 0) + 1
    return counts


def calculate_trust_score(user_dict: Dict[str, Any], accepted_apps_count: Optional[int] = None) -> int:
    fields = ["name", "mobile", "email", "workType", "experience", "state", "district", "city", "timing", "education"]
    filled = sum(1 for f in fields if user_dict.get(f))
    score = round((filled / len(fields)) * 40)
    if user_dict.get("mobile") and re.match(r"^[6-9]\d{9}$", str(user_dict["mobile"])):
        score += 15
    if user_dict.get("email") and "@" in str(user_dict["email"]):
        score += 5
    if accepted_apps_count is None:
        email = normalize_email(user_dict.get("email", ""))
        accepted_apps_count = (
            DB.count("applications", [("worker_email", f"eq.{email}"), ("status", "eq.accepted")])
            if email
            else 0
        )
    score += min(accepted_apps_count * 10, 30)
    if user_dict.get("skillTestPassed"):
        score += 10
    return min(score, 100)


def calculate_match_score(worker: Dict[str, Any], job: Dict[str, Any]) -> int:
    score = 0
    total_weight = 100

    worker_roles = [str(r).lower() for r in (worker.get("jobRoles") or [])]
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


def row_to_user(row: Dict[str, Any], accepted_apps_count: Optional[int] = None) -> Dict[str, Any]:
    lat, lng, loc_source = resolve_coords(
        row.get("latitude"),
        row.get("longitude"),
        row.get("city") or "",
        row.get("district") or "",
    )
    if loc_source == "none" and (row.get("pincode") or row.get("village")):
        pin_info = lookup_pincode_or_village(row.get("pincode") or "", row.get("village") or "")
        if pin_info:
            lat, lng, loc_source = pin_info["latitude"], pin_info["longitude"], pin_info["source"]
    shows = int(row.get("shows_count") or 0)
    no_shows = int(row.get("no_shows_count") or 0)
    total_shifts = shows + no_shows
    reliability_pct = round((shows / total_shifts) * 100) if total_shifts > 0 else 100
    user = {
        "id": row["id"],
        "name": row["name"],
        "mobile": row["mobile"],
        "email": row["email"],
        "profession": row["profession"],
        "role": canonical_role(row["profession"]),
        "workType": row.get("work_type") or "",
        "experience": row.get("experience") or "",
        "state": row.get("state") or "",
        "district": row.get("district") or "",
        "city": row.get("city") or "",
        "village": row.get("village") or "",
        "pincode": row.get("pincode") or "",
        "timing": row.get("timing") or "",
        "education": row.get("education") or "",
        "workersRequired": row.get("workers_required") or 0,
        "jobRoles": ensure_list(row.get("job_roles")),
        "verified": bool(row.get("verified")),
        "otpVerified": bool(row.get("otp_verified")),
        "otpVerifiedAt": row.get("otp_verified_at"),
        "skillTestPassed": ensure_list(row.get("skill_test_passed")),
        "referralCode": row.get("referral_code") or "",
        "referredBy": row.get("referred_by") or "",
        "referralPoints": row.get("referral_points") or 0,
        "avgRating": float(row.get("avg_rating") or 0),
        "ratingCount": int(row.get("rating_count") or 0),
        "showsCount": shows,
        "noShowsCount": no_shows,
        "reliabilityPct": reliability_pct,
        "latitude": parse_coord(row.get("latitude"), -90.0, 90.0),
        "longitude": parse_coord(row.get("longitude"), -180.0, 180.0),
        "resolvedLat": lat,
        "resolvedLng": lng,
        "locationSource": loc_source,
        "locationUpdatedAt": row.get("location_updated_at"),
        "createdAt": row["created_at"],
    }
    user["trustScore"] = calculate_trust_score(user, accepted_apps_count=accepted_apps_count)
    return user


def row_to_job(row: Dict[str, Any]) -> Dict[str, Any]:
    wage_amt = float(row.get("wage_amount") or 0)
    wage_unit = row.get("wage_unit") or "day"
    wage_chk = check_minimum_wage(row.get("role") or "General", wage_amt, wage_unit, row.get("city") or "")
    has_voice = bool(row.get("voice_note_data"))
    return {
        "id": row["id"],
        "title": row["title"],
        "role": row["role"],
        "workers": row["workers"],
        "city": row["city"],
        "district": row["district"],
        "state": row.get("state") or "",
        "village": row.get("village") or "",
        "pincode": row.get("pincode") or "",
        "location": row.get("location") or row["city"],
        "timing": row["timing"],
        "experience": row["experience"],
        "education": row.get("education") or "Any",
        "workType": row["work_type"],
        "wageAmount": wage_amt,
        "wageUnit": wage_unit,
        "wageDisplay": format_wage_display(wage_amt, wage_unit),
        "minWageAmount": float(row.get("min_wage_amount") or wage_chk["minWageAmount"]),
        "belowMinWage": bool(row.get("below_min_wage")) if "below_min_wage" in row else wage_chk["belowMinWage"],
        "minWageCheck": wage_chk,
        "startTime": row.get("start_time") or "",
        "latitude": parse_coord(row.get("latitude"), -90.0, 90.0),
        "longitude": parse_coord(row.get("longitude"), -180.0, 180.0),
        "notifyRadiusKm": float(row.get("notify_radius_km") or DEFAULT_NOTIFY_RADIUS_KM),
        "notifiedWorkersCount": int(row.get("notified_workers_count") or 0),
        "hasVoiceNote": has_voice,
        "voiceNoteData": row.get("voice_note_data") or "",
        "voiceNoteMime": row.get("voice_note_mime") or "",
        "voiceNoteDurationSec": int(row.get("voice_note_duration_sec") or 0),
        "teluguAlertText": build_telugu_job_alert(
            {
                "role": row["role"],
                "location": row.get("location") or row["city"],
                "city": row["city"],
                "wageDisplay": format_wage_display(wage_amt, wage_unit),
            }
        ),
        "manager": row["manager"],
        "managerEmail": row["manager_email"],
        "posted": row["posted"],
        "status": row["status"],
    }


def row_to_application(row: Dict[str, Any], reveal_contact: bool = False) -> Dict[str, Any]:
    unlocked = row.get("status") == "accepted" or reveal_contact
    masked_num = row.get("masked_number") or ""
    session_code = row.get("call_session_code") or ""
    if unlocked and not masked_num:
        masked_num, session_code = generate_masked_bridge(int(row["id"]))
    return {
        "id": row["id"],
        "jobId": row["job_id"],
        "jobTitle": row["job_title"],
        "managerEmail": row["manager_email"],
        "managerName": row["manager_name"],
        "workerEmail": row["worker_email"],
        "workerName": row["worker_name"],
        # Never expose raw personal phone numbers across parties.
        "workerMobile": mask_phone(row.get("worker_mobile") or ""),
        "status": row["status"],
        "date": row["date"],
        "quick": bool(row.get("quick")),
        "distanceKm": row.get("distance_km"),
        "workerAcceptedAt": row.get("worker_accepted_at") or row["date"],
        "confirmedAt": row.get("confirmed_at"),
        "contactUnlocked": unlocked,
        "maskedNumber": masked_num if unlocked else "",
        "callSessionCode": session_code if unlocked else "",
    }


def sanitize_attendance(row: Dict[str, Any], role: str) -> Dict[str, Any]:
    attempts = int(row.get("otp_attempts") or 0)
    base: Dict[str, Any] = {
        "id": row["id"],
        "appId": row["app_id"],
        "jobId": row["job_id"],
        "status": row["status"],
        "method": row.get("method") or "",
        "otpExpiresAt": row.get("otp_expires_at"),
        "otpAttempts": attempts,
        "locked": attempts >= MAX_ATTENDANCE_ATTEMPTS,
        "maxAttempts": MAX_ATTENDANCE_ATTEMPTS,
        "checkInAt": row.get("check_in_at"),
        "checkInDistanceKm": row.get("check_in_distance_km"),
        "checkOutAt": row.get("check_out_at"),
        "updatedAt": row.get("updated_at"),
    }
    if role == "manager":
        mgr_q = urllib.parse.quote(normalize_email(row.get("manager_email") or ""))
        base["otpCode"] = row.get("otp_code") or ""
        base["qrToken"] = row.get("qr_token") or ""
        base["qrSvgUrl"] = f"/api/hires/{row['app_id']}/qr.svg?managerEmail={mgr_q}"
    return base


def row_to_payment(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "appId": row["app_id"],
        "jobId": row["job_id"],
        "workerEmail": row["worker_email"],
        "workerName": row["worker_name"],
        "managerEmail": row["manager_email"],
        "managerName": row["manager_name"],
        "jobTitle": row["job_title"],
        "amount": float(row.get("amount") or 0),
        "currency": row.get("currency") or "INR",
        "wageUnit": row.get("wage_unit") or "day",
        "status": row["status"],
        "paymentDate": str(row.get("payment_date") or ""),
        "paidAt": row.get("paid_at"),
        "paymentMethod": row.get("payment_method") or "",
        "referenceNote": row.get("reference_note") or "",
        "createdAt": row.get("created_at"),
        "updatedAt": row.get("updated_at"),
    }


def row_to_call_log(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "appId": row["app_id"],
        "jobId": row["job_id"],
        "callerEmail": row["caller_email"],
        "callerRole": row["caller_role"],
        "calleeEmail": row["callee_email"],
        "maskedNumber": row["masked_number"],
        "callSessionCode": row["call_session_code"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


def summarize_payments(payments: List[Dict[str, Any]]) -> Dict[str, Any]:
    total_paid = round(sum(p["amount"] for p in payments if p["status"] == "paid"), 2)
    total_pending = round(sum(p["amount"] for p in payments if p["status"] != "paid"), 2)
    return {
        "totalPaid": total_paid,
        "totalPending": total_pending,
        "paidCount": sum(1 for p in payments if p["status"] == "paid"),
        "pendingCount": sum(1 for p in payments if p["status"] != "paid"),
    }


def row_to_offer(row: Dict[str, Any]) -> Dict[str, Any]:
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


def row_to_message(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row["id"],
        "from": row["from_email"],
        "fromName": row["from_name"],
        "to": row["to_email"],
        "toName": row["to_name"],
        "text": row["text"],
        "date": row["date"],
        "read": bool(row.get("read")),
    }


def row_to_notification(row: Dict[str, Any]) -> Dict[str, Any]:
    meta = row.get("metadata")
    return {
        "id": row["id"],
        "to": row["to_email"],
        "type": row["type"],
        "text": row["text"],
        "appId": row.get("app_id"),
        "jobId": row.get("job_id"),
        "distanceKm": row.get("distance_km"),
        "metadata": meta if isinstance(meta, dict) else {},
        "workerEmail": row.get("worker_email") or "",
        "workerName": row.get("worker_name") or "",
        "jobTitle": row.get("job_title") or "",
        "date": row["date"],
        "read": bool(row.get("read")),
        "actioned": bool(row.get("actioned")),
    }


def find_user_by_email(email: str, include_password: bool = False) -> Optional[Dict[str, Any]]:
    norm = normalize_email(email)
    if not norm:
        return None
    cols = USER_AUTH_COLUMNS if include_password else USER_PUBLIC_COLUMNS
    rows = DB.select("users", [("select", cols), ("email_lower", f"eq.{norm}"), ("limit", "1")])
    return rows[0] if rows else None


def find_user_by_identifier(identifier: str, include_password: bool = False) -> Optional[Dict[str, Any]]:
    ident = (identifier or "").strip()
    if not ident:
        return None
    row = find_user_by_email(ident, include_password=include_password)
    if row:
        return row
    digits = normalize_phone(ident)
    if not digits:
        return None
    cols = USER_AUTH_COLUMNS if include_password else USER_PUBLIC_COLUMNS
    rows = DB.select("users", [("select", cols), ("mobile_digits", f"eq.{digits}"), ("limit", "1")])
    return rows[0] if rows else None


def _xml_value(val: Any) -> str:
    if val is None:
        return ""
    if isinstance(val, bool):
        return "1" if val else "0"
    if isinstance(val, (list, dict)):
        return json.dumps(val)
    return str(val)


def export_xml() -> str:
    xml_path = Path(CONFIG["xmlExportPath"])
    xml_path.parent.mkdir(parents=True, exist_ok=True)

    root = ET.Element("workconnectExport", version=CONFIG["version"], exportedAt=str(now_ms()))
    tables = [
        (
            "users",
            "user",
            "users",
            "id,name,mobile,email,profession,work_type,experience,state,district,city,timing,"
            "education,workers_required,job_roles,verified,skill_test_passed,referral_code,"
            "referred_by,referral_points,latitude,longitude,location_updated_at,created_at",
            "id.asc",
            {"job_roles": "job_roles_json", "skill_test_passed": "skill_test_passed_json"},
        ),
        ("jobs", "job", "jobs", "*", "id.asc", {}),
        ("applications", "application", "applications", "*", "id.asc", {}),
        ("savedJobs", "savedJob", "saved_jobs", "*", "id.asc", {}),
        ("offers", "offer", "offers", "*", "id.asc", {}),
        ("messages", "message", "messages", "*", "id.asc", {}),
        ("notifications", "notification", "notifications", "*", "id.asc", {}),
        (
            "attendance",
            "attendanceRecord",
            "attendance",
            "id,app_id,job_id,worker_email,manager_email,status,method,otp_expires_at,otp_attempts,"
            "check_in_at,check_in_lat,check_in_lng,check_in_distance_km,check_out_at,created_at,updated_at",
            "id.asc",
            {},
        ),
        ("payments", "payment", "payments", "*", "id.asc", {}),
        ("callLogs", "callLog", "call_logs", "*", "id.asc", {}),
    ]
    for group_tag, item_tag, table, cols, order, key_map in tables:
        group_el = ET.SubElement(root, group_tag)
        offset = 0
        page_size = 1000
        while True:
            rows = DB.select(
                table,
                [("select", cols), ("order", order), ("limit", str(page_size)), ("offset", str(offset))],
            )
            if not rows:
                break
            for row in rows:
                item_el = ET.SubElement(group_el, item_tag)
                for key, val in row.items():
                    tag_name = key_map.get(key, key)
                    child = ET.SubElement(item_el, tag_name)
                    child.text = _xml_value(val)
            if len(rows) < page_size:
                break
            offset += page_size

    ET.indent(root, space="  ")
    tree = ET.ElementTree(root)
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
    return str(xml_path)


def _parse_positive_int(val: Any) -> Optional[int]:
    try:
        parsed = int(val)
    except (ValueError, TypeError):
        return None
    return parsed if parsed > 0 else None


def _matches_job_query(job: Dict[str, Any], q: str) -> bool:
    if not q:
        return True
    return (
        q in job["title"].lower()
        or q in job["role"].lower()
        or q in job["city"].lower()
        or q in job["district"].lower()
        or q in job["state"].lower()
        or q in job["manager"].lower()
    )


# -------------------- SERVICE OPERATIONS --------------------


def op_stats() -> Dict[str, Any]:
    return {
        "workers": DB.count("users", [("profession", "eq.worker")]),
        "managers": DB.count("users", [("profession", "eq.manager")]),
        "jobs": DB.count("jobs"),
    }


def op_register(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    profession = (payload.get("profession") or "").strip().lower()
    if profession not in VALID_PROFESSIONS:
        return 400, {"error": "Invalid role. Choose worker, employer, manager, or admin."}

    name = (payload.get("name") or "").strip()
    mobile = (payload.get("mobile") or "").strip()
    email = normalize_email(payload.get("email") or "")
    password = payload.get("password") or ""
    village = (payload.get("village") or "").strip()
    pincode = re.sub(r"\D", "", str(payload.get("pincode") or ""))[:6]
    state = (payload.get("state") or "").strip()
    district = (payload.get("district") or "").strip()
    city = (payload.get("city") or "").strip()
    if (pincode or village) and not (city and district and state):
        pin_info = lookup_pincode_or_village(pincode=pincode, village=village)
        if pin_info:
            village = village or pin_info["village"]
            pincode = pincode or pin_info["pincode"]
            city = city or pin_info["city"]
            district = district or pin_info["district"]
            state = state or pin_info["state"]

    work_type = (payload.get("workType") or "").strip()
    experience = (payload.get("experience") or "").strip()
    timing = (payload.get("timing") or "").strip()
    education = (payload.get("education") or "").strip()
    job_role = (payload.get("jobRole") or "").strip()
    raw_roles = payload.get("jobRoles")
    job_roles = [str(r).strip() for r in raw_roles if str(r).strip()] if isinstance(raw_roles, list) else ([job_role] if job_role else [])

    if profession == "worker":
        if not all([name, mobile, email, password, work_type, experience, state, district, timing]) or not job_roles:
            return 400, {"error": "Please fill all required fields"}
    elif profession in ("manager", "employer"):
        if not all([name, mobile, email, password, state, district, city]):
            return 400, {"error": "Please fill all required fields"}
    else:
        if not all([name, mobile, email, password]):
            return 400, {"error": "Please fill all required fields"}
        city = city or "Hyderabad"
        district = district or city
        state = state or "Telangana"

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return 400, {"error": "Enter a valid email address"}
    digits = normalize_phone(mobile)
    if len(digits) < 10:
        return 400, {"error": "Enter a valid 10-digit mobile number"}
    if len(password) < CONFIG["minPasswordLength"]:
        return 400, {"error": f"Password must be at least {CONFIG['minPasswordLength']} characters"}

    try:
        workers_required = max(0, int(payload.get("workersRequired") or 0))
    except (ValueError, TypeError):
        return 400, {"error": "Invalid workersRequired value"}

    if find_user_by_email(email):
        return 409, {"error": "Email already registered"}
    if digits:
        existing_phone = DB.select("users", [("select", "id"), ("mobile_digits", f"eq.{digits}"), ("limit", "1")])
        if existing_phone:
            return 409, {"error": "Phone number already registered"}

    pw_hash = hash_password(password)
    created_ts = now_ms()
    u_lat, u_lng, _ = resolve_coords(payload.get("latitude"), payload.get("longitude"), city, district)
    if (u_lat is None or u_lng is None) and (pincode or village):
        pin_info = lookup_pincode_or_village(pincode=pincode, village=village)
        if pin_info:
            u_lat, u_lng = pin_info["latitude"], pin_info["longitude"]

    for attempt in range(5):
        ref_code = generate_referral_code(name)
        record: Dict[str, Any] = {
            "name": name,
            "mobile": mobile,
            "email": email,
            "password_hash": pw_hash,
            "profession": profession,
            "work_type": work_type,
            "experience": experience,
            "state": state,
            "district": district,
            "city": city,
            "timing": timing,
            "education": education,
            "workers_required": workers_required,
            "job_roles": job_roles,
            "trust_score": 0,
            "verified": False,
            "skill_test_passed": [],
            "referral_code": ref_code,
            "referred_by": "",
            "referral_points": 0,
            "latitude": u_lat,
            "longitude": u_lng,
            "location_updated_at": created_ts if u_lat is not None and u_lng is not None else None,
            "created_at": created_ts,
        }
        try:
            try:
                rows = DB.insert(
                    "users",
                    {**record, "village": village, "pincode": pincode},
                    select=USER_PUBLIC_COLUMNS,
                )
            except SupabaseError as ext_exc:
                # Backward-compatible if Phase-2/3 migration not yet applied
                if ext_exc.code in ("42703", "PGRST204", "23514"):
                    if ext_exc.code == "23514" and profession in ("employer", "admin"):
                        return 400, {"error": "Run the Phase-2/3 Supabase migration to enable employer/admin roles."}
                    rows = DB.insert("users", record, select=USER_PUBLIC_COLUMNS)
                else:
                    raise
            if not rows:
                raise SupabaseError(500, "Failed to create user record")
            user_obj = row_to_user(rows[0], accepted_apps_count=0)
            token = create_session_token(email, profession)
            log_audit("auth.register", actor_email=email, actor_role=user_obj["role"], target_type="user", target_id=str(user_obj["id"]), status="ok")
            return 201, {
                "user": user_obj,
                "token": token,
                "message": "Account created! Please login to continue.",
            }
        except SupabaseError as exc:
            if exc.code == "23505":
                err_blob = f"{exc.message} {exc.details}".lower()
                if "referral_code" in err_blob and attempt < 4:
                    continue
                if "mobile_digits" in err_blob:
                    return 409, {"error": "Phone number already registered"}
                return 409, {"error": "Email already registered"}
            raise
    return 500, {"error": "Could not generate a unique referral code"}


def op_login(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    identifier = (payload.get("identifier") or payload.get("email") or "").strip()
    password = payload.get("password") or ""
    if not identifier or not password:
        return 400, {"error": "Enter email/phone and password"}

    row = find_user_by_identifier(identifier, include_password=True)
    if not row or not verify_password(password, row.get("password_hash") or ""):
        log_audit("auth.login", actor_email=identifier, status="denied", metadata={"reason": "invalid_credentials"})
        return 401, {"error": "Invalid email/phone or password"}
    user_obj = row_to_user(row)
    token = create_session_token(row["email"], row["profession"])
    log_audit("auth.login", actor_email=row["email"], actor_role=user_obj["role"], status="ok")
    return 200, {"user": user_obj, "token": token}


def op_send_otp(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    if not email:
        return 400, {"error": "Enter your email"}

    user = find_user_by_email(email)
    if not user:
        return 404, {"error": "Invalid email"}
    otp = str(secrets.randbelow(900_000) + 100_000)
    expires_at = now_ms() + CONFIG["otpExpirySeconds"] * 1000
    target_email = normalize_email(user["email"])
    DB.insert(
        "otps",
        {"email": target_email, "otp": otp, "expires_at": expires_at},
        select="email",
        upsert=True,
        on_conflict="email",
    )
    return 200, {
        "email": user["email"],
        "demoOtp": otp,
        "expiresInSeconds": CONFIG["otpExpirySeconds"],
        "message": f"OTP sent to {user['email']}",
    }


def op_reset_password(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    otp = (payload.get("otp") or "").strip()
    new_password = payload.get("newPassword") or ""
    if not email or not otp or not new_password:
        return 400, {"error": "Enter OTP and new password"}
    if len(new_password) < CONFIG["minPasswordLength"]:
        return 400, {"error": f"Password must be at least {CONFIG['minPasswordLength']} characters"}

    rows = DB.select("otps", [("email", f"eq.{email}"), ("limit", "1")])
    if not rows:
        return 400, {"error": "Please request an OTP first"}
    otp_row = rows[0]
    if now_ms() > int(otp_row["expires_at"]):
        return 400, {"error": "OTP expired. Click Resend OTP."}
    if not secrets.compare_digest(otp, str(otp_row["otp"])):
        return 400, {"error": "Invalid OTP"}

    user = find_user_by_email(email)
    if not user:
        return 404, {"error": "Invalid email"}
    DB.update("users", [("id", f"eq.{user['id']}")], {"password_hash": hash_password(new_password)}, select="id")
    DB.delete("otps", [("email", f"eq.{email}")], select="email")
    return 200, {"message": "Password reset successful!"}


def op_get_user(email: str, viewer_email: str = "") -> Tuple[int, Dict[str, Any]]:
    row = find_user_by_email(email)
    if not row:
        return 404, {"error": "User not found"}
    user = row_to_user(row)
    norm_viewer = normalize_email(viewer_email)
    if norm_viewer and norm_viewer != normalize_email(row["email"]):
        user["mobile"] = mask_phone(user.get("mobile") or "")
    return 200, {"user": user}


def op_update_user(email: str, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    row = find_user_by_email(email)
    if not row:
        return 404, {"error": "User not found"}

    profession = str(payload.get("profession", row["profession"])).strip().lower()
    if profession not in ("worker", "manager"):
        return 400, {"error": "Invalid profession"}

    raw_roles = payload.get("jobRoles")
    if raw_roles is None:
        job_roles = ensure_list(row.get("job_roles"))
    elif isinstance(raw_roles, list):
        job_roles = [str(r).strip() for r in raw_roles if str(r).strip()]
    else:
        return 400, {"error": "jobRoles must be a list"}

    new_city = payload.get("city", row.get("city") or "")
    new_district = payload.get("district", row.get("district") or "")
    update_fields: Dict[str, Any] = {
        "name": payload.get("name", row["name"]),
        "mobile": payload.get("mobile", row["mobile"]),
        "profession": profession,
        "work_type": payload.get("workType", row.get("work_type") or ""),
        "experience": payload.get("experience", row.get("experience") or ""),
        "state": payload.get("state", row.get("state") or ""),
        "district": new_district,
        "city": new_city,
        "timing": payload.get("timing", row.get("timing") or ""),
        "education": payload.get("education", row.get("education") or ""),
        "job_roles": job_roles,
    }
    if "latitude" in payload and "longitude" in payload:
        lat_raw = payload.get("latitude")
        lng_raw = payload.get("longitude")
        if lat_raw in (None, "") and lng_raw in (None, ""):
            update_fields["latitude"] = None
            update_fields["longitude"] = None
            update_fields["location_updated_at"] = None
        else:
            p_lat = parse_coord(lat_raw, -90.0, 90.0)
            p_lng = parse_coord(lng_raw, -180.0, 180.0)
            if p_lat is None or p_lng is None:
                return 400, {"error": "Invalid latitude or longitude coordinates"}
            update_fields["latitude"] = p_lat
            update_fields["longitude"] = p_lng
            update_fields["location_updated_at"] = now_ms()
    elif row.get("latitude") is None or row.get("longitude") is None:
        c_lat, c_lng, src = resolve_coords(None, None, new_city, new_district)
        if src == "city_center" and c_lat is not None and c_lng is not None:
            update_fields["latitude"] = c_lat
            update_fields["longitude"] = c_lng
            update_fields["location_updated_at"] = now_ms()
    try:
        updated_rows = DB.update(
            "users",
            [("id", f"eq.{row['id']}")],
            update_fields,
            select=USER_PUBLIC_COLUMNS,
        )
    except SupabaseError as exc:
        if exc.code == "23505" and "mobile_digits" in f"{exc.message} {exc.details}".lower():
            return 409, {"error": "Phone number already registered"}
        raise
    if not updated_rows:
        return 404, {"error": "User not found"}
    return 200, {"user": row_to_user(updated_rows[0]), "message": "Profile updated!"}


def _annotate_job_distance(job: Dict[str, Any], ref_lat: Optional[float], ref_lng: Optional[float]) -> None:
    radius = float(job.get("notifyRadiusKm") or DEFAULT_NOTIFY_RADIUS_KM)
    j_lat, j_lng, _ = resolve_coords(job.get("latitude"), job.get("longitude"), job.get("city") or "", job.get("district") or "")
    if ref_lat is not None and ref_lng is not None and j_lat is not None and j_lng is not None:
        dist = haversine_km(ref_lat, ref_lng, j_lat, j_lng)
        job["distanceKm"] = dist
        job["isNearby"] = dist <= radius
    else:
        job["distanceKm"] = None
        job["isNearby"] = False


def op_list_jobs(params: Dict[str, List[str]]) -> Tuple[int, Dict[str, Any]]:
    q = (params.get("q", [""])[0] or "").strip().lower()
    manager_email = normalize_email(params.get("managerEmail", [""])[0] or "")
    worker_email = normalize_email(params.get("workerEmail", [""])[0] or "")
    include_inactive = params.get("includeInactive", ["false"])[0].lower() == "true"
    nearby_only = params.get("nearbyOnly", ["false"])[0].lower() == "true"
    radius_override = parse_positive_float(params.get("radiusKm", [""])[0])
    q_lat = parse_coord(params.get("lat", [""])[0], -90.0, 90.0)
    q_lng = parse_coord(params.get("lng", [""])[0], -180.0, 180.0)

    filters: List[Tuple[str, str]] = [("order", "posted.desc")]
    if manager_email:
        filters.append(("manager_email", f"eq.{manager_email}"))
    elif not include_inactive:
        filters.append(("status", "eq.active"))

    jobs = [row_to_job(r) for r in DB.select("jobs", filters)]
    if q:
        jobs = [j for j in jobs if _matches_job_query(j, q)]

    ref_lat, ref_lng = q_lat, q_lng
    if worker_email:
        w_row = find_user_by_email(worker_email)
        if w_row:
            w = row_to_user(w_row)
            if ref_lat is None or ref_lng is None:
                ref_lat, ref_lng, _ = resolve_coords(
                    w.get("latitude"),
                    w.get("longitude"),
                    w.get("city") or "",
                    w.get("district") or "",
                )
            for j in jobs:
                j["matchScore"] = calculate_match_score(w, j)
                _annotate_job_distance(j, ref_lat, ref_lng)
            if nearby_only:
                limit_km = radius_override if radius_override is not None else DEFAULT_NOTIFY_RADIUS_KM
                jobs = [j for j in jobs if j.get("distanceKm") is not None and j["distanceKm"] <= limit_km]
                jobs.sort(key=lambda j: (j["distanceKm"], -j.get("matchScore", 0), -j["posted"]))
            else:
                jobs.sort(key=lambda j: (1 if j.get("isNearby") else 0, j.get("matchScore", 0), j["posted"]), reverse=True)
            return 200, {"jobs": jobs}

    if ref_lat is not None and ref_lng is not None:
        for j in jobs:
            _annotate_job_distance(j, ref_lat, ref_lng)
        if nearby_only:
            limit_km = radius_override if radius_override is not None else DEFAULT_NOTIFY_RADIUS_KM
            jobs = [j for j in jobs if j.get("distanceKm") is not None and j["distanceKm"] <= limit_km]
            jobs.sort(key=lambda j: j["distanceKm"])

    return 200, {"jobs": jobs}


def op_create_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    raw_title = (payload.get("title") or "").strip()
    role = (payload.get("role") or payload.get("skill") or "").strip()
    if not role:
        title_lower = raw_title.lower()
        matched_role = next((r for r in JOB_ROLES if r.lower() in title_lower), "")
        role = matched_role or "General"
    city = (payload.get("city") or "").strip()
    location = (payload.get("location") or city).strip()
    district = (payload.get("district") or "").strip()
    timing = (payload.get("timing") or "Flexible").strip() or "Flexible"
    start_time = (payload.get("startTime") or timing or "Flexible").strip()
    experience = (payload.get("experience") or "Fresher").strip() or "Fresher"
    education = (payload.get("education") or "Any").strip() or "Any"
    work_type = (payload.get("workType") or "Daily Wage").strip() or "Daily Wage"
    manager_email = normalize_email(payload.get("managerEmail") or "")
    raw_workers = payload.get("workers")
    workers = _parse_positive_int(raw_workers) if raw_workers not in (None, "") else 1
    wage_amount = parse_positive_float(payload.get("wageAmount") if payload.get("wageAmount") not in (None, "") else payload.get("wage"))
    wage_unit = (payload.get("wageUnit") or "day").strip().lower()
    if wage_unit not in VALID_WAGE_UNITS:
        return 400, {"error": "wageUnit must be day, hour, or job"}

    radius_km = parse_positive_float(payload.get("notifyRadiusKm"))
    if radius_km is None:
        radius_km = DEFAULT_NOTIFY_RADIUS_KM
    radius_km = min(radius_km, 50.0)

    if not (location or city):
        return 400, {"error": "Job location is required"}
    if wage_amount is None:
        return 400, {"error": "Wage amount must be a positive number"}
    if not manager_email:
        return 400, {"error": "managerEmail is required"}
    if workers is None:
        return 400, {"error": "workers must be a positive integer"}

    mgr_row = find_user_by_email(manager_email)
    manager_name = (payload.get("manager") or (mgr_row["name"] if mgr_row else "Manager")).strip()
    state = (payload.get("state") or (mgr_row.get("state") if mgr_row else "") or "").strip()
    village = (payload.get("village") or "").strip()
    pincode = re.sub(r"\D", "", str(payload.get("pincode") or ""))[:6]
    if (pincode or village) and not city:
        pinfo = lookup_pincode_or_village(pincode=pincode, village=village)
        if pinfo:
            village = village or pinfo["village"]
            pincode = pincode or pinfo["pincode"]
            city = city or pinfo["city"]
            district = district or pinfo["district"]
            state = state or pinfo["state"]
    if not city:
        city = (mgr_row.get("city") if mgr_row else "") or location
    if not district:
        district = (mgr_row.get("district") if mgr_row else "") or city
    title = raw_title or (f"Worker needed at {location}" if role == "General" else f"{role} needed at {location}")

    j_lat, j_lng, coord_source = resolve_coords(payload.get("latitude"), payload.get("longitude"), city, district)
    if coord_source == "none" and (pincode or village):
        pinfo = lookup_pincode_or_village(pincode=pincode, village=village)
        if pinfo:
            j_lat, j_lng, coord_source = pinfo["latitude"], pinfo["longitude"], pinfo["source"]
    if coord_source == "none" and location:
        loc_lower = location.lower()
        for cname, (clat, clng) in CITY_COORDS.items():
            if cname in loc_lower:
                j_lat, j_lng, coord_source = clat, clng, "city_center"
                break
    if (j_lat is None or j_lng is None) and mgr_row:
        j_lat, j_lng, coord_source = resolve_coords(
            mgr_row.get("latitude"),
            mgr_row.get("longitude"),
            mgr_row.get("city") or "",
            mgr_row.get("district") or "",
        )
    if coord_source == "none":
        return 400, {"error": "Please click Use My GPS or enter a village/pincode so workers within 5 km can be notified."}

    wage_chk = check_minimum_wage(role, wage_amount, wage_unit, city)
    voice_data = str(payload.get("voiceNoteData") or "").strip()
    voice_mime = str(payload.get("voiceNoteMime") or "audio/webm").strip()[:60]
    try:
        voice_dur = max(0, min(MAX_VOICE_NOTE_SECONDS, int(payload.get("voiceNoteDurationSec") or 0)))
    except (ValueError, TypeError):
        voice_dur = 0
    if voice_data and len(voice_data) > MAX_VOICE_NOTE_BYTES:
        return 400, {"error": "Voice note too large (max ~60 seconds / 1.5 MB)."}

    posted = now_ms()
    base_job_record: Dict[str, Any] = {
        "title": title,
        "role": role,
        "workers": workers,
        "city": city,
        "district": district,
        "state": state,
        "location": location,
        "timing": timing,
        "experience": experience,
        "education": education,
        "work_type": work_type,
        "wage_amount": wage_amount,
        "wage_unit": wage_unit,
        "start_time": start_time,
        "latitude": j_lat,
        "longitude": j_lng,
        "notify_radius_km": radius_km,
        "notified_workers_count": 0,
        "manager": manager_name,
        "manager_email": manager_email,
        "posted": posted,
        "status": "active",
    }
    ext_job_record: Dict[str, Any] = {
        **base_job_record,
        "village": village,
        "pincode": pincode,
        "min_wage_amount": wage_chk["minWageAmount"],
        "below_min_wage": wage_chk["belowMinWage"],
        "voice_note_data": voice_data,
        "voice_note_mime": voice_mime if voice_data else "",
        "voice_note_duration_sec": voice_dur if voice_data else 0,
    }
    try:
        created_rows = DB.insert("jobs", ext_job_record)
    except SupabaseError as ext_exc:
        if ext_exc.code in ("42703", "PGRST204"):
            created_rows = DB.insert("jobs", base_job_record)
        else:
            raise
    created = row_to_job(created_rows[0])

    # Notify strictly workers within notify_radius_km only when notifyNearby is enabled
    notify_nearby = bool(payload.get("notifyNearby", True))
    nearby_workers_summary: List[Dict[str, Any]] = []
    if notify_nearby:
        try:
            nearby_workers_summary, sent_cnt = _notify_workers_within_radius(
                created_rows[0], j_lat, j_lng, radius_km
            )
            if sent_cnt > 0:
                DB.update(
                    "jobs",
                    [("id", f"eq.{created['id']}")],
                    {"notified_workers_count": sent_cnt},
                    select="id",
                )
                created["notifiedWorkersCount"] = sent_cnt
        except SupabaseError as exc:
            print(f"[db_service] Warning: failed to send job_posted notifications: {exc}", file=sys.stderr)

    cnt = len(nearby_workers_summary)
    if not notify_nearby:
        msg = "Job posted! (Workers within 5 km were not notified.)"
    elif cnt > 0:
        msg = f"Job posted! Notified {cnt} nearby worker{'s' if cnt != 1 else ''} within {radius_km:g} km."
    else:
        msg = f"Job posted! No workers currently within {radius_km:g} km of this location."
    return 201, {
        "job": created,
        "radiusKm": radius_km,
        "coordSource": coord_source,
        "notifySkipped": not notify_nearby,
        "notifiedWorkersCount": cnt,
        "nearbyWorkers": nearby_workers_summary,
        "message": msg,
    }


def op_update_job(job_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:


def _notify_workers_within_radius(
    job_row: Dict[str, Any],
    j_lat: float,
    j_lng: float,
    radius_km: float,
    skip_emails: Optional[set[str]] = None,
) -> Tuple[List[Dict[str, Any]], int]:
    """Send job_posted notifications strictly to workers within radius_km (skipping already-notified)."""
    job_id = int(job_row["id"])
    role = job_row.get("role") or "General"
    title = job_row.get("title") or f"{role} job"
    location = job_row.get("location") or job_row.get("city") or ""
    city = job_row.get("city") or location
    start_time = job_row.get("start_time") or job_row.get("timing") or "Flexible"
    wage_amount = float(job_row.get("wage_amount") or 0)
    wage_unit = job_row.get("wage_unit") or "day"
    wage_disp = format_wage_display(wage_amount, wage_unit)
    manager_email = normalize_email(job_row.get("manager_email") or "")
    already = skip_emails if skip_emails is not None else set()
    ts = now_ms()

    nearby_workers_summary: List[Dict[str, Any]] = []
    notifications: List[Dict[str, Any]] = []
    worker_rows = DB.select(
        "users",
        [("select", "email,name,city,district,latitude,longitude"), ("profession", "eq.worker")],
    )
    for wr in worker_rows:
        w_email = normalize_email(wr.get("email", ""))
        if not w_email or w_email == manager_email or w_email in already:
            continue
        w_lat, w_lng, w_src = resolve_coords(
            wr.get("latitude"),
            wr.get("longitude"),
            wr.get("city") or "",
            wr.get("district") or "",
        )
        if w_lat is None or w_lng is None:
            continue
        dist_km = haversine_km(j_lat, j_lng, w_lat, w_lng)
        if dist_km <= radius_km:
            nearby_workers_summary.append(
                {
                    "name": wr.get("name") or "Worker",
                    "distanceKm": dist_km,
                    "locationSource": w_src,
                }
            )
            notifications.append(
                {
                    "to_email": w_email,
                    "type": "job_posted",
                    "text": (
                        f'Nearby {role} job ({dist_km:.1f} km away): "{title}" · '
                        f"{location} · {wage_disp} · Timing: {start_time}"
                    ),
                    "app_id": None,
                    "job_id": job_id,
                    "distance_km": dist_km,
                    "metadata": {
                        "role": role,
                        "location": location,
                        "city": city,
                        "wageAmount": wage_amount,
                        "wageUnit": wage_unit,
                        "wageDisplay": wage_disp,
                        "startTime": start_time,
                        "distanceKm": dist_km,
                        "radiusKm": radius_km,
                    },
                    "worker_email": "",
                    "worker_name": "",
                    "job_title": title,
                    "date": ts,
                    "read": False,
                    "actioned": False,
                }
            )
    for start in range(0, len(notifications), 500):
        DB.insert("notifications", notifications[start : start + 500], select="id")
    nearby_workers_summary.sort(key=lambda w: w["distanceKm"])
    return nearby_workers_summary, len(notifications)


def op_notify_job_nearby(job_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    if payload.get("enabled") is False:
        return 400, {"error": "Check 'Notify Workers Within 5 km' first to send notifications."}
    manager_email = normalize_email(payload.get("managerEmail") or "")
    if not manager_email:
        return 400, {"error": "managerEmail is required"}

    rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not rows:
        return 404, {"error": "Job not found"}
    job_row = rows[0]
    if normalize_email(job_row["manager_email"]) != manager_email:
        return 403, {"error": "Only the employer who posted this job can notify nearby workers"}

    radius_km = parse_positive_float(payload.get("notifyRadiusKm")) or float(
        job_row.get("notify_radius_km") or DEFAULT_NOTIFY_RADIUS_KM
    )
    radius_km = min(radius_km, 50.0)

    j_lat, j_lng, coord_source = resolve_coords(
        job_row.get("latitude"),
        job_row.get("longitude"),
        job_row.get("city") or "",
        job_row.get("district") or "",
    )
    if coord_source == "none":
        mgr_row = find_user_by_email(manager_email)
        if mgr_row:
            j_lat, j_lng, coord_source = resolve_coords(
                mgr_row.get("latitude"),
                mgr_row.get("longitude"),
                mgr_row.get("city") or "",
                mgr_row.get("district") or "",
            )
    if j_lat is None or j_lng is None:
        return 400, {"error": "Job has no GPS coordinates to notify workers within 5 km."}

    existing_notifs = DB.select(
        "notifications",
        [("select", "to_email"), ("job_id", f"eq.{job_id}"), ("type", "eq.job_posted")],
    )
    already_notified = {normalize_email(n.get("to_email") or "") for n in existing_notifs if n.get("to_email")}

    nearby_workers_summary, new_count = _notify_workers_within_radius(
        job_row, j_lat, j_lng, radius_km, skip_emails=already_notified
    )
    total_count = len(already_notified) + new_count
    if new_count > 0:
        DB.update(
            "jobs",
            [("id", f"eq.{job_id}")],
            {"notified_workers_count": total_count},
            select="id",
        )
        job_row["notified_workers_count"] = total_count

    if new_count > 0:
        msg = f"Notified {new_count} worker{'s' if new_count != 1 else ''} within {radius_km:g} km!"
    elif already_notified:
        msg = f"All nearby workers within {radius_km:g} km ({len(already_notified)}) were already notified."
    else:
        msg = f"No workers found within {radius_km:g} km of this location."

    return 200, {
        "job": row_to_job(job_row),
        "radiusKm": radius_km,
        "newlyNotifiedCount": new_count,
        "notifiedWorkersCount": total_count,
        "nearbyWorkers": nearby_workers_summary,
        "message": msg,
    }
    rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not rows:
        return 404, {"error": "Job not found"}
    row = rows[0]

    title = (payload.get("title") if payload.get("title") is not None else row["title"]).strip()
    if not title:
        return 400, {"error": "Job title cannot be empty"}

    workers = row["workers"]
    if "workers" in payload and payload.get("workers") is not None:
        parsed_workers = _parse_positive_int(payload.get("workers"))
        if parsed_workers is None:
            return 400, {"error": "workers must be a positive integer"}
        workers = parsed_workers

    status = str(payload.get("status", row["status"])).strip().lower()
    if status not in VALID_JOB_STATUSES:
        return 400, {"error": "Invalid job status"}

    city = payload.get("city", row["city"])
    update_fields: Dict[str, Any] = {
        "title": title,
        "role": payload.get("role", row["role"]),
        "workers": workers,
        "city": city,
        "district": payload.get("district", row["district"]),
        "location": payload.get("location", row.get("location") or city),
        "timing": payload.get("timing", row["timing"]),
        "experience": payload.get("experience", row["experience"]),
        "education": payload.get("education", row["education"]),
        "work_type": payload.get("workType", row["work_type"]),
        "status": status,
    }
    if "wageAmount" in payload and payload.get("wageAmount") not in (None, ""):
        wage_amt = parse_positive_float(payload.get("wageAmount"))
        if wage_amt is None:
            return 400, {"error": "wageAmount must be a positive number"}
        update_fields["wage_amount"] = wage_amt
    if "wageUnit" in payload and payload.get("wageUnit"):
        wu = str(payload.get("wageUnit")).strip().lower()
        if wu not in VALID_WAGE_UNITS:
            return 400, {"error": "wageUnit must be day, hour, or job"}
        update_fields["wage_unit"] = wu
    if "startTime" in payload and payload.get("startTime") is not None:
        update_fields["start_time"] = str(payload.get("startTime")).strip()
    if "latitude" in payload and "longitude" in payload:
        p_lat = parse_coord(payload.get("latitude"), -90.0, 90.0)
        p_lng = parse_coord(payload.get("longitude"), -180.0, 180.0)
        if p_lat is not None and p_lng is not None:
            update_fields["latitude"] = p_lat
            update_fields["longitude"] = p_lng

    updated_rows = DB.update(
        "jobs",
        [("id", f"eq.{job_id}")],
        update_fields,
    )
    if not updated_rows:
        return 404, {"error": "Job not found"}
    return 200, {"job": row_to_job(updated_rows[0]), "message": "Job updated"}


def op_delete_job(job_id: int) -> Tuple[int, Dict[str, Any]]:
    deleted = DB.delete("jobs", [("id", f"eq.{job_id}")], select="id")
    if not deleted:
        return 404, {"error": "Job not found"}
    return 200, {"message": "Job deleted"}


def op_apply_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    job_id = _parse_positive_int(payload.get("jobId"))
    worker_email = normalize_email(payload.get("workerEmail") or "")
    quick = bool(payload.get("quick", False))
    if not job_id or not worker_email:
        return 400, {"error": "jobId and workerEmail are required"}

    job_rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not job_rows:
        return 404, {"error": "Job not found"}
    job_row = job_rows[0]

    worker_row = find_user_by_email(worker_email)
    if not worker_row:
        return 404, {"error": "Worker not found"}
    norm_worker = normalize_email(worker_row["email"])
    norm_manager = normalize_email(job_row["manager_email"])

    existing = DB.select(
        "applications",
        [("select", "id"), ("job_id", f"eq.{job_id}"), ("worker_email", f"eq.{norm_worker}"), ("limit", "1")],
    )
    if existing:
        return 409, {"error": "Already applied" if quick else "You have already applied for this job"}

    ts = now_ms()
    dist_km: Optional[float] = None
    j_lat, j_lng, _ = resolve_coords(
        job_row.get("latitude"),
        job_row.get("longitude"),
        job_row.get("city") or "",
        job_row.get("district") or "",
    )
    w_lat, w_lng, _ = resolve_coords(
        worker_row.get("latitude"),
        worker_row.get("longitude"),
        worker_row.get("city") or "",
        worker_row.get("district") or "",
    )
    if j_lat is not None and j_lng is not None and w_lat is not None and w_lng is not None:
        dist_km = haversine_km(j_lat, j_lng, w_lat, w_lng)

    try:
        app_rows = DB.insert(
            "applications",
            {
                "job_id": job_id,
                "job_title": job_row["title"],
                "manager_email": norm_manager,
                "manager_name": job_row["manager"],
                "worker_email": norm_worker,
                "worker_name": worker_row["name"],
                "worker_mobile": worker_row["mobile"],
                "status": "pending",
                "date": ts,
                "worker_accepted_at": ts,
                "distance_km": dist_km,
                "quick": quick,
            },
        )
    except SupabaseError as exc:
        if exc.code == "23505":
            return 409, {"error": "Already accepted" if quick else "You have already accepted/applied for this job"}
        raise

    created = row_to_application(app_rows[0])
    dist_label = f" ({dist_km:.1f} km away)" if dist_km is not None else ""
    try:
        DB.insert(
            "notifications",
            {
                "to_email": norm_manager,
                "type": "application",
                "text": (
                    f'{worker_row["name"]} accepted "{job_row["title"]}"{dist_label}'
                    " — confirm to unlock masked call, chat & site OTP/QR"
                ),
                "app_id": created["id"],
                "job_id": job_id,
                "distance_km": dist_km,
                "worker_email": norm_worker,
                "worker_name": worker_row["name"],
                "job_title": job_row["title"],
                "date": ts,
                "read": False,
                "actioned": False,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to insert application notification: {exc}", file=sys.stderr)

    msg = (
        f'Job accepted! Waiting for {job_row["manager"]} to confirm "{job_row["title"]}".'
        if quick
        else f'Accepted "{job_row["title"]}"! Waiting for employer confirmation.'
    )
    return 201, {"application": created, "message": msg}


def op_respond_application(app_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    raw_status = (payload.get("status") or "").strip().lower()
    if raw_status == "confirmed":
        status = "accepted"
    elif raw_status in ("accepted", "rejected"):
        status = raw_status
    else:
        return 400, {"error": "Invalid status"}

    existing_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not existing_rows:
        return 404, {"error": "Application not found"}
    existing_app = existing_rows[0]

    req_mgr = normalize_email(payload.get("managerEmail") or "")
    if req_mgr and req_mgr != normalize_email(existing_app["manager_email"]):
        return 403, {"error": "Only the job employer can confirm or reject this booking"}

    ts = now_ms()
    update_fields: Dict[str, Any] = {"status": status}
    if status == "accepted":
        masked_num = existing_app.get("masked_number") or ""
        ext_code = existing_app.get("call_session_code") or ""
        if not masked_num:
            masked_num, ext_code = generate_masked_bridge(app_id)
        update_fields.update(
            {
                "confirmed_at": existing_app.get("confirmed_at") or ts,
                "masked_number": masked_num,
                "call_session_code": ext_code,
            }
        )

    updated_rows = DB.update("applications", [("id", f"eq.{app_id}")], update_fields)
    if not updated_rows:
        return 404, {"error": "Application not found"}
    app_row = updated_rows[0]

    DB.update("notifications", [("app_id", f"eq.{app_id}")], {"actioned": True}, select="id")

    attendance_data: Optional[Dict[str, Any]] = None
    payment_data: Optional[Dict[str, Any]] = None
    norm_worker = normalize_email(app_row["worker_email"])
    norm_manager = normalize_email(app_row["manager_email"])

    if status == "accepted":
        job_rows = DB.select("jobs", [("id", f"eq.{app_row['job_id']}"), ("limit", "1")])
        job_row = job_rows[0] if job_rows else None
        att_row = ensure_attendance_row(app_row)
        attendance_data = sanitize_attendance(att_row, "manager")
        pay_row = ensure_payment_row(app_row, job_row)
        payment_data = row_to_payment(pay_row) if pay_row else None

        # Seed initial in-app chat thread so both parties can message immediately
        try:
            w_q = pg_quote(norm_worker)
            m_q = pg_quote(norm_manager)
            existing_msgs = DB.select(
                "messages",
                [
                    ("select", "id"),
                    (
                        "or",
                        f"(and(from_email.eq.{w_q},to_email.eq.{m_q}),and(from_email.eq.{m_q},to_email.eq.{w_q}))",
                    ),
                    ("limit", "1"),
                ],
            )
            if not existing_msgs:
                DB.insert(
                    "messages",
                    {
                        "from_email": norm_manager,
                        "from_name": app_row["manager_name"],
                        "to_email": norm_worker,
                        "to_name": app_row["worker_name"],
                        "text": (
                            f'Booking confirmed for "{app_row["job_title"]}". '
                            f'In-app chat & masked calling ({app_row["masked_number"]} Ext. {app_row["call_session_code"]}) '
                            "are now active. Ask the site manager for your OTP or scan QR on arrival."
                        ),
                        "date": ts,
                        "read": False,
                    },
                    select="id",
                )
        except SupabaseError as exc:
            print(f"[db_service] Warning: failed to seed booking chat message: {exc}", file=sys.stderr)

    try:
        notif_text = (
            f'Confirmed by {app_row["manager_name"]} for "{app_row["job_title"]}"! '
            "Masked calling, in-app chat & site OTP/QR check-in are now ready."
            if status == "accepted"
            else f'Your booking request for "{app_row["job_title"]}" was declined.'
        )
        DB.insert(
            "notifications",
            {
                "to_email": norm_worker,
                "type": "application_status",
                "text": notif_text,
                "app_id": app_id,
                "job_id": app_row["job_id"],
                "worker_email": "",
                "worker_name": "",
                "job_title": app_row["job_title"],
                "date": ts,
                "read": False,
                "actioned": True,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to insert status notification: {exc}", file=sys.stderr)

    resp: Dict[str, Any] = {
        "application": row_to_application(app_row),
        "message": (
            "Worker confirmed! Masked contact, chat & site OTP/QR unlocked."
            if status == "accepted"
            else "Booking declined."
        ),
    }
    if attendance_data is not None:
        resp["attendance"] = attendance_data
    if payment_data is not None:
        resp["payment"] = payment_data
    return 200, resp


def op_initiate_masked_call(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    app_id = _parse_positive_int(payload.get("appId"))
    caller_email = normalize_email(payload.get("callerEmail") or "")
    if not app_id or not caller_email:
        return 400, {"error": "appId and callerEmail are required"}

    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if app_row["status"] != "accepted":
        return 403, {"error": "Masked calling unlocks only after the employer confirms the booking"}

    norm_worker = normalize_email(app_row["worker_email"])
    norm_manager = normalize_email(app_row["manager_email"])
    if caller_email == norm_worker:
        caller_role = "worker"
        callee_email = norm_manager
        caller_name = app_row["worker_name"]
        callee_name = app_row["manager_name"]
    elif caller_email == norm_manager:
        caller_role = "manager"
        callee_email = norm_worker
        caller_name = app_row["manager_name"]
        callee_name = app_row["worker_name"]
    else:
        return 403, {"error": "You are not part of this booking"}

    masked_num = app_row.get("masked_number") or ""
    ext_code = app_row.get("call_session_code") or ""
    if not masked_num:
        masked_num, ext_code = generate_masked_bridge(app_id)
        DB.update(
            "applications",
            [("id", f"eq.{app_id}")],
            {"masked_number": masked_num, "call_session_code": ext_code},
            select="id",
        )

    ts = now_ms()
    log_rows = DB.insert(
        "call_logs",
        {
            "app_id": app_id,
            "job_id": int(app_row["job_id"]),
            "caller_email": caller_email,
            "caller_role": caller_role,
            "callee_email": callee_email,
            "worker_email": norm_worker,
            "manager_email": norm_manager,
            "masked_number": masked_num,
            "call_session_code": ext_code,
            "status": "initiated",
            "created_at": ts,
        },
    )
    try:
        DB.insert(
            "notifications",
            {
                "to_email": callee_email,
                "type": "masked_call",
                "text": (
                    f"Masked call from {caller_name} regarding \"{app_row['job_title']}\" "
                    f"via {masked_num} (Ext. {ext_code})"
                ),
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "worker_email": norm_worker,
                "worker_name": app_row["worker_name"],
                "job_title": app_row["job_title"],
                "date": ts,
                "read": False,
                "actioned": False,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to notify masked call: {exc}", file=sys.stderr)

    call_item = row_to_call_log(log_rows[0])
    call_item["calleeName"] = callee_name
    call_item["note"] = "Relay bridge active (demo). Both personal phone numbers remain hidden."
    return 201, {
        "call": call_item,
        "message": f"Masked call ready: dial {masked_num} (Ext. {ext_code}) — personal numbers stay hidden.",
    }


def op_get_qr_svg(app_id: int, manager_email: str) -> Tuple[int, str, str]:
    """Returns (status_code, content_type, body)."""
    norm_mgr = normalize_email(manager_email)
    if not norm_mgr:
        return 400, "application/json; charset=utf-8", json.dumps({"error": "managerEmail is required"})

    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, "application/json; charset=utf-8", json.dumps({"error": "Booking not found"})
    app_row = app_rows[0]
    if app_row["status"] != "accepted":
        return 403, "application/json; charset=utf-8", json.dumps({"error": "Booking not confirmed yet"})
    if normalize_email(app_row["manager_email"]) != norm_mgr:
        return 403, "application/json; charset=utf-8", json.dumps({"error": "Only the employer can view the site QR code"})

    att_row = ensure_attendance_row(app_row)
    svg = qr_svg(str(att_row["qr_token"]), size_px=240)
    return 200, "image/svg+xml; charset=utf-8", svg


def op_get_attendance(app_id: int, email: str) -> Tuple[int, Dict[str, Any]]:
    norm_email = normalize_email(email)
    if not norm_email:
        return 400, {"error": "email is required"}
    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if app_row["status"] != "accepted":
        return 403, {"error": "Booking is not confirmed yet"}

    if norm_email == normalize_email(app_row["manager_email"]):
        role = "manager"
    elif norm_email == normalize_email(app_row["worker_email"]):
        role = "worker"
    else:
        return 403, {"error": "Not authorized for this booking"}

    att_row = ensure_attendance_row(app_row)
    return 200, {"attendance": sanitize_attendance(att_row, role)}


def op_regenerate_attendance(app_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    manager_email = normalize_email(payload.get("managerEmail") or "")
    if not manager_email:
        return 400, {"error": "managerEmail is required"}
    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if normalize_email(app_row["manager_email"]) != manager_email:
        return 403, {"error": "Only the employer can regenerate the site OTP/QR"}
    if app_row["status"] != "accepted":
        return 400, {"error": "Booking is not confirmed yet"}

    att_row = ensure_attendance_row(app_row)
    if att_row["status"] != "pending":
        return 409, {"error": "Attendance is already verified and cannot be regenerated"}

    ts = now_ms()
    otp, qr_token = generate_attendance_codes(app_id)
    updated = DB.update(
        "attendance",
        [("id", f"eq.{att_row['id']}")],
        {
            "otp_code": otp,
            "qr_token": qr_token,
            "otp_expires_at": ts + ATTENDANCE_OTP_TTL_MS,
            "otp_attempts": 0,
            "updated_at": ts,
        },
    )
    return 200, {
        "attendance": sanitize_attendance(updated[0], "manager"),
        "message": "New site OTP & QR code generated!",
    }


def op_verify_attendance(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    app_id = _parse_positive_int(payload.get("appId"))
    worker_email = normalize_email(payload.get("workerEmail") or "")
    method = (payload.get("method") or "otp").strip().lower()
    raw_code = str(payload.get("code") or "").strip()

    if not app_id or not worker_email or not raw_code:
        return 400, {"error": "appId, workerEmail, and code are required"}
    if method not in ("otp", "qr"):
        return 400, {"error": "method must be otp or qr"}

    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if app_row["status"] != "accepted":
        return 403, {"error": "Booking must be confirmed before attendance check-in"}
    if normalize_email(app_row["worker_email"]) != worker_email:
        return 403, {"error": "Only the assigned worker can check in for this job"}

    att_row = ensure_attendance_row(app_row)
    if att_row["status"] in ("checked_in", "checked_out"):
        return 409, {"error": f"Attendance already recorded ({att_row['status'].replace('_', ' ')})"}

    attempts = int(att_row.get("otp_attempts") or 0)
    if attempts >= MAX_ATTENDANCE_ATTEMPTS:
        return 429, {"error": "Too many failed attempts. Ask the employer to regenerate the site OTP/QR."}

    ts = now_ms()
    if ts > int(att_row["otp_expires_at"]):
        return 400, {"error": "Site OTP/QR has expired. Ask the employer to regenerate it."}

    if method == "otp":
        candidate = re.sub(r"\D", "", raw_code)
        matched = len(candidate) == 6 and secrets.compare_digest(candidate, str(att_row["otp_code"]))
    else:
        candidate = raw_code.strip().upper()
        matched = secrets.compare_digest(candidate, str(att_row["qr_token"]).upper())

    if not matched:
        new_attempts = attempts + 1
        DB.update(
            "attendance",
            [("id", f"eq.{att_row['id']}")],
            {"otp_attempts": new_attempts, "updated_at": ts},
            select="id",
        )
        left = max(0, MAX_ATTENDANCE_ATTEMPTS - new_attempts)
        label = "OTP" if method == "otp" else "QR token"
        return 400, {"error": f"Invalid site {label}. {left} attempt{'s' if left != 1 else ''} remaining."}

    chk_lat = parse_coord(payload.get("latitude"), -90.0, 90.0)
    chk_lng = parse_coord(payload.get("longitude"), -180.0, 180.0)
    chk_dist: Optional[float] = None
    if chk_lat is not None and chk_lng is not None:
        job_rows = DB.select("jobs", [("id", f"eq.{app_row['job_id']}"), ("limit", "1")])
        if job_rows:
            j_lat, j_lng, _ = resolve_coords(
                job_rows[0].get("latitude"),
                job_rows[0].get("longitude"),
                job_rows[0].get("city") or "",
                job_rows[0].get("district") or "",
            )
            if j_lat is not None and j_lng is not None:
                chk_dist = haversine_km(chk_lat, chk_lng, j_lat, j_lng)

    updated = DB.update(
        "attendance",
        [("id", f"eq.{att_row['id']}")],
        {
            "status": "checked_in",
            "method": method,
            "check_in_at": ts,
            "check_in_lat": chk_lat,
            "check_in_lng": chk_lng,
            "check_in_distance_km": chk_dist,
            "updated_at": ts,
        },
    )
    try:
        dist_note = f" ({chk_dist:.2f} km from pin)" if chk_dist is not None else ""
        DB.insert(
            "notifications",
            {
                "to_email": normalize_email(app_row["manager_email"]),
                "type": "attendance",
                "text": (
                    f'{app_row["worker_name"]} checked in at site for "{app_row["job_title"]}" '
                    f"via {method.upper()}{dist_note}."
                ),
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "distance_km": chk_dist,
                "worker_email": worker_email,
                "worker_name": app_row["worker_name"],
                "job_title": app_row["job_title"],
                "date": ts,
                "read": False,
                "actioned": True,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to notify attendance check-in: {exc}", file=sys.stderr)

    return 200, {
        "attendance": sanitize_attendance(updated[0], "worker"),
        "message": f"Attendance verified via {method.upper()}! Checked in at site.",
    }


def op_checkout_attendance(app_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    manager_email = normalize_email(payload.get("managerEmail") or "")
    if not manager_email:
        return 400, {"error": "managerEmail is required"}
    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if normalize_email(app_row["manager_email"]) != manager_email:
        return 403, {"error": "Only the employer can mark check-out"}
    att_row = ensure_attendance_row(app_row)
    if att_row["status"] != "checked_in":
        return 400, {"error": "Worker must check in via OTP/QR before check-out"}

    ts = now_ms()
    updated = DB.update(
        "attendance",
        [("id", f"eq.{att_row['id']}")],
        {"status": "checked_out", "check_out_at": ts, "updated_at": ts},
    )
    return 200, {
        "attendance": sanitize_attendance(updated[0], "manager"),
        "message": f'{app_row["worker_name"]} marked checked out.',
    }


def op_mark_payment_paid(payload: Dict[str, Any], payment_id: Optional[int] = None) -> Tuple[int, Dict[str, Any]]:
    manager_email = normalize_email(payload.get("managerEmail") or "")
    app_id = _parse_positive_int(payload.get("appId"))
    if payment_id is not None:
        existing_pay = DB.select("payments", [("id", f"eq.{payment_id}"), ("limit", "1")])
        if not existing_pay:
            return 404, {"error": "Payment record not found"}
        app_id = int(existing_pay[0]["app_id"])
    else:
        existing_pay = (
            DB.select("payments", [("app_id", f"eq.{app_id}"), ("limit", "1")]) if app_id else []
        )

    if not app_id or not manager_email:
        return 400, {"error": "appId (or paymentId) and managerEmail are required"}

    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if normalize_email(app_row["manager_email"]) != manager_email:
        return 403, {"error": "Only the employer can mark payment as paid"}
    if app_row["status"] != "accepted":
        return 400, {"error": "Confirm the worker before recording payment"}

    amount = parse_positive_float(payload.get("amount"))
    if amount is None and existing_pay:
        amount = parse_positive_float(existing_pay[0].get("amount"))
    if amount is None:
        return 400, {"error": "Payment amount must be a positive number"}

    payment_date = (payload.get("paymentDate") or datetime.date.today().isoformat()).strip()
    if not is_valid_iso_date(payment_date):
        return 400, {"error": "paymentDate must be a valid YYYY-MM-DD date"}

    payment_method = (payload.get("paymentMethod") or "upi").strip().lower()
    if payment_method not in VALID_PAYMENT_METHODS:
        return 400, {"error": "paymentMethod must be upi, cash, or bank_transfer"}

    reference_note = str(payload.get("referenceNote") or "").strip()[:180]
    job_rows = DB.select("jobs", [("id", f"eq.{app_row['job_id']}"), ("limit", "1")])
    wage_unit = (job_rows[0].get("wage_unit") if job_rows else "day") or "day"
    if wage_unit not in VALID_WAGE_UNITS:
        wage_unit = "day"

    ts = now_ms()
    if existing_pay:
        pay_rows = DB.update(
            "payments",
            [("id", f"eq.{existing_pay[0]['id']}")],
            {
                "amount": amount,
                "wage_unit": wage_unit,
                "status": "paid",
                "payment_date": payment_date,
                "paid_at": ts,
                "payment_method": payment_method,
                "reference_note": reference_note,
                "updated_at": ts,
            },
        )
    else:
        pay_rows = DB.insert(
            "payments",
            {
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "worker_email": normalize_email(app_row["worker_email"]),
                "worker_name": app_row["worker_name"],
                "manager_email": manager_email,
                "manager_name": app_row["manager_name"],
                "job_title": app_row["job_title"],
                "amount": amount,
                "currency": "INR",
                "wage_unit": wage_unit,
                "status": "paid",
                "payment_date": payment_date,
                "paid_at": ts,
                "payment_method": payment_method,
                "reference_note": reference_note,
                "created_at": ts,
                "updated_at": ts,
            },
        )

    payment = row_to_payment(pay_rows[0])
    amt_str = str(int(amount)) if amount == int(amount) else f"{amount:.2f}"
    method_label = {"upi": "UPI", "cash": "Cash", "bank_transfer": "Bank Transfer"}.get(payment_method, payment_method.upper())
    try:
        DB.insert(
            "notifications",
            {
                "to_email": normalize_email(app_row["worker_email"]),
                "type": "payment",
                "text": (
                    f'Payment marked PAID: ₹{amt_str} on {payment_date} for "{app_row["job_title"]}" ({method_label}).'
                ),
                "app_id": app_id,
                "job_id": int(app_row["job_id"]),
                "metadata": {
                    "paymentId": payment["id"],
                    "amount": amount,
                    "paymentDate": payment_date,
                    "paymentMethod": payment_method,
                },
                "worker_email": "",
                "worker_name": "",
                "job_title": app_row["job_title"],
                "date": ts,
                "read": False,
                "actioned": True,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to notify payment: {exc}", file=sys.stderr)

    return 200, {
        "payment": payment,
        "message": f"Payment of ₹{amt_str} marked PAID on {payment_date}!",
    }


def op_toggle_saved_job(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    job_id = _parse_positive_int(payload.get("jobId"))
    worker_email = normalize_email(payload.get("workerEmail") or "")
    if not job_id or not worker_email:
        return 400, {"error": "jobId and workerEmail required"}

    existing = DB.select(
        "saved_jobs",
        [("select", "id"), ("job_id", f"eq.{job_id}"), ("worker_email", f"eq.{worker_email}"), ("limit", "1")],
    )
    if existing:
        DB.delete("saved_jobs", [("id", f"eq.{existing[0]['id']}")], select="id")
        return 200, {"saved": False, "message": "Removed from saved"}

    try:
        DB.insert(
            "saved_jobs",
            {"job_id": job_id, "worker_email": worker_email, "date": now_ms()},
            select="id",
        )
    except SupabaseError as exc:
        if exc.code == "23503":
            return 404, {"error": "Job not found"}
        if exc.code == "23505":
            return 200, {"saved": True, "message": "Job saved"}
        raise
    return 200, {"saved": True, "message": "Job saved"}


def op_create_offer(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    app_id = _parse_positive_int(payload.get("appId"))
    if not app_id:
        return 400, {"error": "appId required"}

    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Application not found"}
    app_row = app_rows[0]

    ts = now_ms()
    norm_worker = normalize_email(app_row["worker_email"])
    try:
        offer_rows = DB.insert(
            "offers",
            {
                "app_id": app_id,
                "worker_email": norm_worker,
                "worker_name": app_row["worker_name"],
                "manager_email": normalize_email(app_row["manager_email"]),
                "manager_name": app_row["manager_name"],
                "job_title": app_row["job_title"],
                "status": "pending",
                "date": ts,
            },
        )
    except SupabaseError as exc:
        if exc.code == "23505":
            return 409, {"error": "Offer already sent"}
        raise

    try:
        DB.insert(
            "notifications",
            {
                "to_email": norm_worker,
                "type": "offer",
                "text": f'New job offer: {app_row["job_title"]}',
                "app_id": None,
                "worker_email": "",
                "worker_name": "",
                "job_title": "",
                "date": ts,
                "read": False,
                "actioned": False,
            },
            select="id",
        )
    except SupabaseError as exc:
        print(f"[db_service] Warning: failed to insert offer notification: {exc}", file=sys.stderr)

    return 201, {"offer": row_to_offer(offer_rows[0]), "message": "Job offer sent!"}


def op_respond_offer(offer_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    status = (payload.get("status") or "").strip().lower()
    if status not in ("accepted", "rejected"):
        return 400, {"error": "Invalid status"}

    updated_rows = DB.update("offers", [("id", f"eq.{offer_id}")], {"status": status})
    if not updated_rows:
        return 404, {"error": "Offer not found"}
    return 200, {"offer": row_to_offer(updated_rows[0]), "message": f"Offer {status}"}


def op_send_message(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    from_email = normalize_email(payload.get("from") or "")
    to_email = normalize_email(payload.get("to") or "")
    text = (payload.get("text") or "").strip()
    if not from_email or not to_email or not text:
        return 400, {"error": "from, to, and text are required"}

    from_name = (payload.get("fromName") or "").strip()
    to_name = (payload.get("toName") or "").strip()
    if not from_name:
        from_user = find_user_by_email(from_email)
        from_name = from_user["name"] if from_user else from_email
    if not to_name:
        to_user = find_user_by_email(to_email)
        to_name = to_user["name"] if to_user else to_email

    rows = DB.insert(
        "messages",
        {
            "from_email": from_email,
            "from_name": from_name,
            "to_email": to_email,
            "to_name": to_name,
            "text": text,
            "date": now_ms(),
            "read": False,
        },
    )
    return 201, {"messageItem": row_to_message(rows[0])}


def op_mark_messages_read(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    other_email = normalize_email(payload.get("otherEmail") or "")
    if not email or not other_email:
        return 400, {"error": "email and otherEmail required"}
    DB.update(
        "messages",
        [("from_email", f"eq.{other_email}"), ("to_email", f"eq.{email}"), ("read", "eq.false")],
        {"read": True},
        select="id",
    )
    return 200, {"ok": True}


def op_submit_skill_test(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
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
    row = find_user_by_email(email)
    if not row:
        return 404, {"error": "User not found"}

    if passed:
        passed_list = ensure_list(row.get("skill_test_passed"))
        if role not in passed_list:
            passed_list.append(role)
        updated_rows = DB.update(
            "users",
            [("id", f"eq.{row['id']}")],
            {"skill_test_passed": passed_list, "verified": True},
            select=USER_PUBLIC_COLUMNS,
        )
        if updated_rows:
            row = updated_rows[0]

    return 200, {
        "passed": passed,
        "score": correct,
        "total": len(questions),
        "user": row_to_user(row),
        "message": f"Passed! You are now a Verified {role}!" if passed else f"You got {correct}/5. Need 4/5 to pass. Try again!",
    }


def op_apply_referral(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    code = (payload.get("code") or "").strip().upper()
    if not email or not code:
        return 400, {"error": "Enter a referral code"}

    result = DB.rpc("apply_referral", {"p_email": email, "p_code": code})
    if not isinstance(result, dict):
        return 500, {"error": "Unexpected referral response"}
    status = int(result.get("status", 500))
    if status != 200:
        return status, {"error": str(result.get("error") or "Referral failed")}
    user_row = result.get("user")
    return 200, {
        "user": row_to_user(user_row) if isinstance(user_row, dict) else None,
        "message": str(result.get("message") or "Referral applied! You got 10 points"),
    }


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
    user_row = find_user_by_email(email)
    if not user_row:
        return 404, {"error": "User not found"}
    norm_email = normalize_email(user_row["email"])

    app_rows = DB.select("applications", [("worker_email", f"eq.{norm_email}"), ("order", "date.desc")])
    accepted_count = sum(1 for r in app_rows if r["status"] == "accepted")
    user = row_to_user(user_row, accepted_apps_count=accepted_count)
    w_lat, w_lng = user.get("resolvedLat"), user.get("resolvedLng")

    all_jobs = [row_to_job(r) for r in DB.select("jobs", [("status", "eq.active"), ("order", "posted.desc")])]
    jobs_by_id: Dict[int, Dict[str, Any]] = {}
    for j in all_jobs:
        j["matchScore"] = calculate_match_score(user, j)
        _annotate_job_distance(j, w_lat, w_lng)
        jobs_by_id[j["id"]] = j
    all_jobs.sort(key=lambda j: (1 if j.get("isNearby") else 0, j["matchScore"], j["posted"]), reverse=True)

    att_rows = DB.select("attendance", [("worker_email", f"eq.{norm_email}")])
    att_by_app = {int(r["app_id"]): sanitize_attendance(r, "worker") for r in att_rows}
    pay_rows = DB.select("payments", [("worker_email", f"eq.{norm_email}"), ("order", "updated_at.desc")])
    payments = [row_to_payment(r) for r in pay_rows]
    pay_by_app = {int(p["appId"]): p for p in payments}
    call_rows = DB.select("call_logs", [("worker_email", f"eq.{norm_email}"), ("order", "created_at.desc"), ("limit", "50")])
    calls = [row_to_call_log(r) for r in call_rows]
    calls_by_app: Dict[int, List[Dict[str, Any]]] = {}
    for cl in calls:
        calls_by_app.setdefault(int(cl["appId"]), []).append(cl)

    # Ensure job metadata is present even for closed/inactive jobs referenced by older bookings
    missing_job_ids = sorted({int(r["job_id"]) for r in app_rows if int(r["job_id"]) not in jobs_by_id})
    if missing_job_ids:
        extra_jobs = DB.select("jobs", [("id", f"in.({','.join(str(i) for i in missing_job_ids)})")])
        for ej in extra_jobs:
            jd = row_to_job(ej)
            _annotate_job_distance(jd, w_lat, w_lng)
            jobs_by_id[jd["id"]] = jd

    apps: List[Dict[str, Any]] = []
    for r in app_rows:
        app_d = row_to_application(r)
        j_info = jobs_by_id.get(int(app_d["jobId"]))
        if j_info:
            app_d["wageAmount"] = j_info["wageAmount"]
            app_d["wageUnit"] = j_info["wageUnit"]
            app_d["wageDisplay"] = j_info["wageDisplay"]
            app_d["startTime"] = j_info["startTime"]
            app_d["jobLocation"] = j_info["location"]
            app_d["jobCity"] = j_info["city"]
            app_d["jobLat"] = j_info["latitude"]
            app_d["jobLng"] = j_info["longitude"]
        app_d["attendance"] = att_by_app.get(int(app_d["id"]))
        app_d["payment"] = pay_by_app.get(int(app_d["id"]))
        app_d["callLogs"] = calls_by_app.get(int(app_d["id"]), [])[:5]
        apps.append(app_d)

    q = query.strip().lower()
    filtered_jobs = [j for j in all_jobs if _matches_job_query(j, q)] if q else all_jobs

    saved_rows = DB.select(
        "saved_jobs",
        [("select", "job_id"), ("worker_email", f"eq.{norm_email}"), ("order", "date.desc")],
    )
    saved_ids = [r["job_id"] for r in saved_rows]
    saved_id_set = set(saved_ids)
    saved_jobs = [j for j in all_jobs if j["id"] in saved_id_set]

    offers = [
        row_to_offer(r)
        for r in DB.select("offers", [("worker_email", f"eq.{norm_email}"), ("order", "date.desc")])
    ]
    quoted = pg_quote(norm_email)
    messages = [
        row_to_message(r)
        for r in DB.select(
            "messages",
            [("or", f"(from_email.eq.{quoted},to_email.eq.{quoted})"), ("order", "date.asc")],
        )
    ]
    notifications = [
        row_to_notification(r)
        for r in DB.select(
            "notifications",
            [("to_email", f"eq.{norm_email}"), ("order", "date.desc"), ("limit", "25")],
        )
    ]

    applied_ids = {a["jobId"] for a in apps}
    smart_matches = [j for j in all_jobs if j["id"] not in applied_ids and (j.get("isNearby") or j["matchScore"] >= 70)][:3]
    payment_summary = summarize_payments(payments)

    stats = {
        "available": len(all_jobs),
        "nearbyJobs": sum(1 for j in all_jobs if j.get("isNearby")),
        "applied": len(apps),
        "pending": sum(1 for a in apps if a["status"] == "pending"),
        "accepted": accepted_count,
        "rejected": sum(1 for a in apps if a["status"] == "rejected"),
        "saved": len(saved_jobs),
        "paidCount": payment_summary["paidCount"],
        "totalPaid": payment_summary["totalPaid"],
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
        "payments": payments,
        "paymentSummary": payment_summary,
        "callLogs": calls,
    }


def op_manager_dashboard(email: str) -> Tuple[int, Dict[str, Any]]:
    user_row = find_user_by_email(email)
    if not user_row:
        return 404, {"error": "User not found"}
    norm_email = normalize_email(user_row["email"])
    user = row_to_user(user_row, accepted_apps_count=0)

    jobs = [
        row_to_job(r)
        for r in DB.select("jobs", [("manager_email", f"eq.{norm_email}"), ("order", "posted.desc")])
    ]
    jobs_by_id = {int(j["id"]): j for j in jobs}
    app_rows = DB.select("applications", [("manager_email", f"eq.{norm_email}"), ("order", "date.desc")])

    att_rows = DB.select("attendance", [("manager_email", f"eq.{norm_email}")])
    att_by_app = {int(r["app_id"]): sanitize_attendance(r, "manager") for r in att_rows}
    pay_rows = DB.select("payments", [("manager_email", f"eq.{norm_email}"), ("order", "updated_at.desc")])
    payments = [row_to_payment(r) for r in pay_rows]
    pay_by_app = {int(p["appId"]): p for p in payments}
    call_rows = DB.select("call_logs", [("manager_email", f"eq.{norm_email}"), ("order", "created_at.desc"), ("limit", "50")])
    calls = [row_to_call_log(r) for r in call_rows]
    calls_by_app: Dict[int, List[Dict[str, Any]]] = {}
    for cl in calls:
        calls_by_app.setdefault(int(cl["appId"]), []).append(cl)

    # Batch-fetch applicant profiles and accepted counts to avoid N+1 requests
    worker_emails = sorted({normalize_email(r.get("worker_email", "")) for r in app_rows if r.get("worker_email")})
    worker_profiles_by_email: Dict[str, Dict[str, Any]] = {}
    if worker_emails:
        accepted_counts = fetch_accepted_counts_by_email(worker_emails)
        w_rows = DB.select(
            "users",
            [("select", USER_PUBLIC_COLUMNS), ("email_lower", pg_in(worker_emails))],
        )
        for wr in w_rows:
            em = normalize_email(wr["email"])
            profile = row_to_user(wr, accepted_apps_count=accepted_counts.get(em, 0))
            # Always mask personal phone numbers in cross-party views
            profile["mobile"] = mask_phone(profile.get("mobile") or "")
            worker_profiles_by_email[em] = profile

    applications = []
    for r in app_rows:
        app_d = row_to_application(r)
        j_info = jobs_by_id.get(int(app_d["jobId"]))
        if j_info:
            app_d["wageAmount"] = j_info["wageAmount"]
            app_d["wageUnit"] = j_info["wageUnit"]
            app_d["wageDisplay"] = j_info["wageDisplay"]
            app_d["startTime"] = j_info["startTime"]
            app_d["jobLocation"] = j_info["location"]
            app_d["jobCity"] = j_info["city"]
        w = worker_profiles_by_email.get(normalize_email(app_d["workerEmail"]))
        if w:
            app_d["workerProfile"] = w
            app_d["workerTrustScore"] = w["trustScore"]
        else:
            app_d["workerTrustScore"] = 0
        app_d["attendance"] = att_by_app.get(int(app_d["id"]))
        app_d["payment"] = pay_by_app.get(int(app_d["id"]))
        app_d["callLogs"] = calls_by_app.get(int(app_d["id"]), [])[:5]
        applications.append(app_d)

    offers = [
        row_to_offer(r)
        for r in DB.select("offers", [("manager_email", f"eq.{norm_email}"), ("order", "date.desc")])
    ]
    quoted = pg_quote(norm_email)
    messages = [
        row_to_message(r)
        for r in DB.select(
            "messages",
            [("or", f"(from_email.eq.{quoted},to_email.eq.{quoted})"), ("order", "date.asc")],
        )
    ]
    notifications = [
        row_to_notification(r)
        for r in DB.select(
            "notifications",
            [("to_email", f"eq.{norm_email}"), ("order", "date.desc"), ("limit", "25")],
        )
    ]
    payment_summary = summarize_payments(payments)

    stats = {
        "activeJobs": sum(1 for j in jobs if j["status"] == "active"),
        "applications": len(applications),
        "pending": sum(1 for a in applications if a["status"] == "pending"),
        "accepted": sum(1 for a in applications if a["status"] == "accepted"),
        "rejected": sum(1 for a in applications if a["status"] == "rejected"),
        "checkedIn": sum(1 for a in applications if (a.get("attendance") or {}).get("status") in ("checked_in", "checked_out")),
        "paidCount": payment_summary["paidCount"],
        "totalPaid": payment_summary["totalPaid"],
    }
    return 200, {
        "user": user,
        "stats": stats,
        "jobs": jobs,
        "applications": applications,
        "offers": offers,
        "messages": messages,
        "notifications": notifications,
        "payments": payments,
        "paymentSummary": payment_summary,
        "callLogs": calls,
    }


# -------------------- PHASE-2/3: RANKING, VOICE, OTP, RATINGS, REPORTS, ADMIN --------------------


def op_get_ranked_workers(job_id: int) -> Tuple[int, Dict[str, Any]]:
    job_rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not job_rows:
        return 404, {"error": "Job not found"}
    job = row_to_job(job_rows[0])
    try:
        worker_rows = DB.select("users", [("select", USER_EXTENDED_COLUMNS), ("profession", "eq.worker")])
    except SupabaseError:
        worker_rows = DB.select("users", [("select", USER_PUBLIC_COLUMNS), ("profession", "eq.worker")])

    # Exclude raw phone & password_hash; mask phone for employer privacy
    candidates: List[Dict[str, Any]] = []
    for wr in worker_rows:
        u = row_to_user(wr)
        u["mobile"] = mask_phone(u.get("mobile") or "")
        candidates.append(u)

    ranked = rank_workers_for_job(candidates, job)
    return 200, {
        "job": job,
        "rankedWorkers": ranked,
        "totalCandidates": len(ranked),
    }


def op_send_verify_otp(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    if not email:
        return 400, {"error": "email is required"}
    user = find_user_by_email(email)
    if not user:
        return 404, {"error": "User not found"}
    otp = str(secrets.randbelow(900_000) + 100_000)
    expires_at = now_ms() + CONFIG["otpExpirySeconds"] * 1000
    DB.insert(
        "otps",
        {"email": email, "otp": otp, "expires_at": expires_at},
        select="email",
        upsert=True,
        on_conflict="email",
    )
    log_audit("auth.verify_otp_sent", actor_email=email, actor_role=canonical_role(user.get("profession", "")), target_type="user", target_id=str(user["id"]))
    return 200, {
        "email": user["email"],
        "demoOtp": otp,
        "expiresInSeconds": CONFIG["otpExpirySeconds"],
        "message": f"Verification OTP sent to {user['email']}.",
    }


def op_confirm_verify_otp(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    email = normalize_email(payload.get("email") or "")
    otp = re.sub(r"\D", "", str(payload.get("otp") or ""))
    if not email or len(otp) != 6:
        return 400, {"error": "Enter your email and 6-digit OTP"}
    rows = DB.select("otps", [("email", f"eq.{email}"), ("limit", "1")])
    if not rows:
        return 400, {"error": "Please request a verification OTP first"}
    if now_ms() > int(rows[0]["expires_at"]):
        return 400, {"error": "OTP expired. Request a new OTP."}
    if not secrets.compare_digest(otp, str(rows[0]["otp"])):
        log_audit("auth.verify_otp_failed", actor_email=email, status="denied")
        return 400, {"error": "Invalid OTP"}

    user = find_user_by_email(email)
    if not user:
        return 404, {"error": "User not found"}
    ts = now_ms()
    try:
        updated = DB.update(
            "users",
            [("id", f"eq.{user['id']}")],
            {"verified": True, "otp_verified": True, "otp_verified_at": ts},
            select=USER_PUBLIC_COLUMNS,
        )
    except SupabaseError:
        updated = DB.update(
            "users",
            [("id", f"eq.{user['id']}")],
            {"verified": True},
            select=USER_PUBLIC_COLUMNS,
        )
    DB.delete("otps", [("email", f"eq.{email}")], select="email")
    log_audit("auth.otp_verified", actor_email=email, actor_role=canonical_role(user.get("profession", "")), target_type="user", target_id=str(user["id"]))
    return 200, {
        "user": row_to_user(updated[0]) if updated else row_to_user(user),
        "message": "Account verified by OTP!",
    }


def op_mark_no_show(app_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    manager_email = normalize_email(payload.get("managerEmail") or "")
    app_rows = DB.select("applications", [("id", f"eq.{app_id}"), ("limit", "1")])
    if not app_rows:
        return 404, {"error": "Booking not found"}
    app_row = app_rows[0]
    if manager_email and normalize_email(app_row["manager_email"]) != manager_email:
        return 403, {"error": "Only the employer can mark a no-show"}
    att_row = ensure_attendance_row(app_row)
    if att_row["status"] in ("checked_in", "checked_out"):
        return 409, {"error": "Worker already checked in; cannot mark no-show"}
    if att_row["status"] == "no_show":
        return 200, {"attendance": sanitize_attendance(att_row, "manager"), "message": "Already marked no-show"}

    ts = now_ms()
    updated = DB.update(
        "attendance",
        [("id", f"eq.{att_row['id']}")],
        {"status": "no_show", "updated_at": ts},
    )
    # Increment worker no_shows_count safely if column exists
    w_email = normalize_email(app_row["worker_email"])
    try:
        w_rows = DB.select("users", [("select", "id,no_shows_count"), ("email_lower", f"eq.{w_email}"), ("limit", "1")])
        if w_rows:
            cur = int(w_rows[0].get("no_shows_count") or 0)
            DB.update("users", [("id", f"eq.{w_rows[0]['id']}")], {"no_shows_count": cur + 1}, select="id")
    except SupabaseError:
        pass
    log_audit("attendance.no_show", actor_email=manager_email or app_row["manager_email"], actor_role="employer", target_type="application", target_id=str(app_id))
    return 200, {
        "attendance": sanitize_attendance(updated[0], "manager"),
        "message": f'{app_row["worker_name"]} marked as no-show (affects reliability rank).',
    }


def op_submit_rating(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    rater_email = normalize_email(payload.get("raterEmail") or "")
    ratee_email = normalize_email(payload.get("rateeEmail") or "")
    app_id = _parse_positive_int(payload.get("appId"))
    job_id = _parse_positive_int(payload.get("jobId"))
    try:
        score = int(payload.get("score") or 0)
    except (ValueError, TypeError):
        score = 0
    comment = str(payload.get("comment") or "").strip()[:300]

    if not rater_email or not ratee_email or score < 1 or score > 5:
        return 400, {"error": "raterEmail, rateeEmail, and score (1-5) are required"}
    if rater_email == ratee_email:
        return 400, {"error": "You cannot rate yourself"}

    rater = find_user_by_email(rater_email)
    ratee = find_user_by_email(ratee_email)
    if not rater or not ratee:
        return 404, {"error": "User not found"}

    rater_role = canonical_role(rater.get("profession", ""))
    ratee_role = "employer" if canonical_role(ratee.get("profession", "")) == "employer" else "worker"
    ts = now_ms()
    try:
        rows = DB.insert(
            "ratings",
            {
                "app_id": app_id,
                "job_id": job_id,
                "rater_email": rater_email,
                "rater_role": rater_role,
                "ratee_email": ratee_email,
                "ratee_role": ratee_role,
                "score": score,
                "comment": comment,
                "created_at": ts,
            },
        )
    except SupabaseError as exc:
        if exc.code == "23505":
            return 409, {"error": "You already rated this booking"}
        raise

    # Recompute avg_rating & rating_count on ratee
    try:
        all_ratings = DB.select("ratings", [("select", "score"), ("ratee_email", f"eq.{ratee_email}")])
        scores = [int(r["score"]) for r in all_ratings if r.get("score") is not None]
        if scores:
            avg = round(sum(scores) / len(scores), 2)
            DB.update(
                "users",
                [("id", f"eq.{ratee['id']}")],
                {"avg_rating": avg, "rating_count": len(scores)},
                select="id",
            )
    except SupabaseError:
        pass

    log_audit("rating.submitted", actor_email=rater_email, actor_role=rater_role, target_type="user", target_id=str(ratee["id"]), metadata={"score": score})
    return 201, {"rating": rows[0] if rows else {}, "message": f"Rating ({score}/5) submitted!"}


def op_submit_report(payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    reporter_email = normalize_email(payload.get("reporterEmail") or "")
    reported_email = normalize_email(payload.get("reportedEmail") or "")
    category = str(payload.get("category") or "other").strip().lower()
    description = str(payload.get("description") or "").strip()[:600]
    job_id = _parse_positive_int(payload.get("jobId"))
    app_id = _parse_positive_int(payload.get("appId"))

    if not reporter_email or not reported_email or not description:
        return 400, {"error": "reporterEmail, reportedEmail, and description are required"}
    if category not in VALID_REPORT_CATEGORIES:
        return 400, {"error": f"Invalid category. Choose one of: {', '.join(sorted(VALID_REPORT_CATEGORIES))}"}

    reporter = find_user_by_email(reporter_email)
    rep_role = canonical_role(reporter.get("profession", "")) if reporter else "worker"
    ts = now_ms()
    rows = DB.insert(
        "reports",
        {
            "reporter_email": reporter_email,
            "reporter_role": rep_role,
            "reported_email": reported_email,
            "job_id": job_id,
            "app_id": app_id,
            "category": category,
            "description": description,
            "status": "open",
            "resolution_note": "",
            "resolved_by": "",
            "created_at": ts,
            "updated_at": ts,
        },
    )
    log_audit("report.submitted", actor_email=reporter_email, actor_role=rep_role, target_type="user", target_id=reported_email, metadata={"category": category})
    return 201, {"report": rows[0] if rows else {}, "message": "Misuse report submitted. Admin will review it."}


def op_update_report(report_id: int, payload: Dict[str, Any], admin_email: str) -> Tuple[int, Dict[str, Any]]:
    status = str(payload.get("status") or "").strip().lower()
    if status not in VALID_REPORT_STATUSES:
        return 400, {"error": "Invalid report status"}
    note = str(payload.get("resolutionNote") or "").strip()[:400]
    updated = DB.update(
        "reports",
        [("id", f"eq.{report_id}")],
        {
            "status": status,
            "resolution_note": note,
            "resolved_by": normalize_email(admin_email),
            "updated_at": now_ms(),
        },
    )
    if not updated:
        return 404, {"error": "Report not found"}
    log_audit("report.updated", actor_email=admin_email, actor_role="admin", target_type="report", target_id=str(report_id), metadata={"status": status})
    return 200, {"report": updated[0], "message": f"Report marked {status}."}


def op_attach_voice_note(job_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    manager_email = normalize_email(payload.get("managerEmail") or "")
    voice_data = str(payload.get("voiceNoteData") or "").strip()
    voice_mime = str(payload.get("voiceNoteMime") or "audio/webm").strip()[:60]
    try:
        duration_sec = int(payload.get("durationSec") or payload.get("voiceNoteDurationSec") or 0)
    except (ValueError, TypeError):
        return 400, {"error": "Invalid voice note duration"}

    if not voice_data:
        return 400, {"error": "voiceNoteData is required"}
    if duration_sec < 1 or duration_sec > MAX_VOICE_NOTE_SECONDS:
        return 400, {"error": f"Voice note must be between 1 and {MAX_VOICE_NOTE_SECONDS} seconds"}
    if len(voice_data) > MAX_VOICE_NOTE_BYTES:
        return 400, {"error": "Voice note exceeds maximum allowed size (1.5 MB)"}

    rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not rows:
        return 404, {"error": "Job not found"}
    if manager_email and normalize_email(rows[0]["manager_email"]) != manager_email:
        return 403, {"error": "Only the job employer can attach a voice note"}

    updated = DB.update(
        "jobs",
        [("id", f"eq.{job_id}")],
        {
            "voice_note_data": voice_data,
            "voice_note_mime": voice_mime,
            "voice_note_duration_sec": duration_sec,
        },
    )
    log_audit("job.voice_note_attached", actor_email=manager_email or rows[0]["manager_email"], actor_role="employer", target_type="job", target_id=str(job_id), metadata={"durationSec": duration_sec})
    return 200, {"job": row_to_job(updated[0]), "message": f"Voice note ({duration_sec}s) attached to job!"}


def op_trigger_ivr_alert(job_id: int, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    worker_email = normalize_email(payload.get("workerEmail") or "")
    rows = DB.select("jobs", [("id", f"eq.{job_id}"), ("limit", "1")])
    if not rows:
        return 404, {"error": "Job not found"}
    job = row_to_job(rows[0])
    alert_text = build_telugu_job_alert(job)
    ts = now_ms()
    target_email = worker_email or job["managerEmail"]
    try:
        DB.insert(
            "notifications",
            {
                "to_email": target_email,
                "type": "ivr_alert",
                "text": f"[Simulated IVR/Missed-Call Te] {alert_text}",
                "app_id": None,
                "job_id": job_id,
                "worker_email": worker_email,
                "worker_name": "",
                "job_title": job["title"],
                "date": ts,
                "read": False,
                "actioned": True,
            },
            select="id",
        )
    except SupabaseError:
        pass
    log_audit("voice.ivr_alert_simulated", actor_email=target_email, target_type="job", target_id=str(job_id))
    return 200, {
        "jobId": job_id,
        "teluguAlertText": alert_text,
        "channel": "simulated_ivr_missed_call",
        "message": "Simulated Telugu IVR / missed-call job alert logged and ready to read aloud.",
    }


def op_admin_overview() -> Tuple[int, Dict[str, Any]]:
    users_raw = DB.select("users", [("select", USER_PUBLIC_COLUMNS), ("order", "created_at.desc"), ("limit", "100")])
    users = []
    for ur in users_raw:
        u = row_to_user(ur)
        u["mobile"] = mask_phone(u.get("mobile") or "")
        users.append(u)
    try:
        reports = DB.select("reports", [("order", "created_at.desc"), ("limit", "100")])
    except SupabaseError:
        reports = []
    try:
        audit_logs = DB.select("audit_logs", [("order", "created_at.desc"), ("limit", "100")])
    except SupabaseError:
        audit_logs = []
    try:
        payments_raw = DB.select("payments", [("order", "updated_at.desc"), ("limit", "100")])
        payments = [row_to_payment(p) for p in payments_raw]
    except SupabaseError:
        payments = []
    stats = {
        "totalUsers": len(users),
        "workers": sum(1 for u in users if u["role"] == "worker"),
        "employers": sum(1 for u in users if u["role"] == "employer"),
        "admins": sum(1 for u in users if u["role"] == "admin"),
        "openReports": sum(1 for r in reports if r.get("status") == "open"),
        "auditEvents": len(audit_logs),
        "totalPaid": sum(p["amount"] for p in payments if p["status"] == "paid"),
    }
    return 200, {
        "stats": stats,
        "users": users,
        "reports": reports,
        "auditLogs": audit_logs,
        "payments": payments,
        "benchmark": evaluate_ranking_benchmark(),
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
        parsed = json.loads(raw) if raw else {}
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

    def _client_ip(self) -> str:
        fwd = (self.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
        return fwd or (self.client_address[0] if self.client_address else "unknown")

    def _check_rate_limit(self, method: str, path: str) -> bool:
        if path in ("/health", "/api/health"):
            return True
        bucket, limit, window = _classify_rate_bucket(method, path)
        allowed, retry_after = RATE_LIMITER.allow(self._client_ip(), bucket, limit, window)
        if not allowed:
            log_audit(f"rate_limit.{bucket}", status="denied", ip_address=self._client_ip(), metadata={"path": path, "retryAfter": retry_after})
            body = json.dumps({"error": f"Too many requests. Rate limit exceeded; retry in {retry_after}s."}).encode("utf-8")
            self.send_response(429)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Retry-After", str(retry_after))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return False
        return True

    def _auth_context(self) -> Optional[Dict[str, Any]]:
        auth_hdr = (self.headers.get("Authorization") or "").strip()
        if auth_hdr.lower().startswith("bearer "):
            token = auth_hdr[7:].strip()
            return verify_session_token(token)
        return None

    def _require_role(self, allowed_roles: Iterable[str], action_name: str, fallback_email: str = "") -> Optional[Dict[str, Any]]:
        """
        Enforces RBAC on endpoints. Uses signed Bearer token when provided,
        otherwise falls back to verifying the claimed email's role from DB so
        older cached clients still fail with 403 for wrong roles.
        """
        allowed = set(allowed_roles)
        ctx = self._auth_context()
        if ctx:
            role = ctx.get("role", "")
            if role not in allowed:
                log_audit(f"rbac.denied.{action_name}", actor_email=ctx.get("email", ""), actor_role=role, status="denied", ip_address=self._client_ip())
                self._send_json(403, {"error": f"Forbidden: role '{role}' cannot perform this action (requires {', '.join(sorted(allowed))})."})
                return None
            return ctx
        if fallback_email:
            u_row = find_user_by_email(fallback_email)
            if u_row:
                role = canonical_role(u_row.get("profession", ""))
                if role not in allowed:
                    log_audit(f"rbac.denied.{action_name}", actor_email=fallback_email, actor_role=role, status="denied", ip_address=self._client_ip())
                    self._send_json(403, {"error": f"Forbidden: role '{role}' cannot perform this action (requires {', '.join(sorted(allowed))})."})
                    return None
                return {"email": normalize_email(u_row["email"]), "role": role}
        log_audit(f"rbac.denied.{action_name}", status="denied", ip_address=self._client_ip(), metadata={"reason": "missing_credentials"})
        self._send_json(403, {"error": f"Forbidden: requires role {', '.join(sorted(allowed))}."})
        return None

    def _handle_exception(self, exc: Exception) -> None:
        if isinstance(exc, SupabaseError):
            self._send_json(exc.status, {"error": exc.message})
        elif isinstance(exc, ValueError):
            self._send_json(400, {"error": str(exc)})
        else:
            print(f"[db_service] Internal error: {type(exc).__name__}", file=sys.stderr)
            self._send_json(500, {"error": "Internal server error. Please try again."})

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)

        if not self._check_rate_limit("GET", path):
            return

        try:
            if path == "/api/ranking/benchmark":
                self._send_json(200, evaluate_ranking_benchmark())
                return

            if path == "/api/wage-check":
                role = params.get("role", ["General"])[0]
                city = params.get("city", [""])[0]
                unit = params.get("wageUnit", ["day"])[0]
                amt = parse_positive_float(params.get("amount", ["0"])[0]) or 0.0
                self._send_json(200, check_minimum_wage(role, amt, unit, city))
                return

            if path == "/api/geo/lookup":
                pin = params.get("pincode", [""])[0]
                vill = params.get("village", [""])[0]
                info = lookup_pincode_or_village(pincode=pin, village=vill)
                if not info:
                    self._send_json(404, {"error": "Pincode or village not found in offline directory"})
                    return
                self._send_json(200, {"location": info})
                return

            if path.startswith("/api/jobs/") and path.endswith("/ranked-workers"):
                mid = path[len("/api/jobs/") : -len("/ranked-workers")]
                job_id = _parse_positive_int(mid)
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                ctx = self._require_role(("employer", "admin"), "ranked_workers", fallback_email=params.get("email", [""])[0])
                if ctx is None:
                    return
                code, res = op_get_ranked_workers(job_id)
                self._send_json(code, res)
                return

            if path == "/api/reports":
                ctx = self._require_role(("admin",), "list_reports", fallback_email=params.get("email", [""])[0])
                if ctx is None:
                    return
                try:
                    rows = DB.select("reports", [("order", "created_at.desc"), ("limit", "100")])
                except SupabaseError:
                    rows = []
                self._send_json(200, {"reports": rows})
                return

            if path == "/api/admin/overview":
                ctx = self._require_role(("admin",), "admin_overview", fallback_email=params.get("email", [""])[0])
                if ctx is None:
                    return
                code, res = op_admin_overview()
                self._send_json(code, res)
                return

            if path == "/api/admin/audit-logs":
                ctx = self._require_role(("admin",), "admin_audit_logs", fallback_email=params.get("email", [""])[0])
                if ctx is None:
                    return
                try:
                    rows = DB.select("audit_logs", [("order", "created_at.desc"), ("limit", "100")])
                except SupabaseError:
                    rows = []
                self._send_json(200, {"auditLogs": rows})
                return
            if path == "/health":
                try:
                    DB.ping()
                    self._send_json(
                        200,
                        {
                            "status": "ok",
                            "engine": "supabase",
                            "supabaseUrl": CONFIG["supabaseUrl"],
                            "schema": CONFIG["supabaseSchema"],
                        },
                    )
                except SupabaseError as exc:
                    self._send_json(
                        503,
                        {
                            "status": "error",
                            "engine": "supabase",
                            "supabaseUrl": CONFIG["supabaseUrl"],
                            "error": exc.message,
                        },
                    )
                return

            if path == "/api/config":
                self._send_json(
                    200,
                    {
                        "appName": CONFIG["appName"],
                        "version": CONFIG["version"],
                        "theme": CONFIG["theme"],
                        "locations": LOCATIONS,
                        "cityCoords": {k: [v[0], v[1]] for k, v in CITY_COORDS.items()},
                        "jobRoles": JOB_ROLES,
                        "wageData": WAGE_DATA,
                        "cityMultiplier": CITY_MULTIPLIER,
                        "skillQuestions": SKILL_QUESTIONS,
                        "defaultNotifyRadiusKm": DEFAULT_NOTIFY_RADIUS_KM,
                    },
                )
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
                email = urllib.parse.unquote(path[len("/api/users/") :])
                viewer_email = params.get("viewerEmail", [""])[0]
                code, res = op_get_user(email, viewer_email=viewer_email)
                self._send_json(code, res)
                return

            if path.startswith("/api/hires/") and path.endswith("/qr.svg"):
                mid = path[len("/api/hires/") : -len("/qr.svg")]
                app_id = _parse_positive_int(mid)
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                manager_email = params.get("managerEmail", [""])[0]
                code, ctype, raw_body = op_get_qr_svg(app_id, manager_email)
                body_bytes = raw_body.encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body_bytes)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body_bytes)
                return

            if path.startswith("/api/attendance/"):
                app_id = _parse_positive_int(path[len("/api/attendance/") :])
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                email = params.get("email", [""])[0]
                code, res = op_get_attendance(app_id, email)
                self._send_json(code, res)
                return

            if path == "/api/payments":
                worker_email = normalize_email(params.get("workerEmail", [""])[0])
                manager_email = normalize_email(params.get("managerEmail", [""])[0])
                filters = [("order", "updated_at.desc")]
                if worker_email:
                    filters.append(("worker_email", f"eq.{worker_email}"))
                elif manager_email:
                    filters.append(("manager_email", f"eq.{manager_email}"))
                rows = DB.select("payments", filters)
                pay_list = [row_to_payment(r) for r in rows]
                self._send_json(200, {"payments": pay_list, "summary": summarize_payments(pay_list)})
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
                worker_email = normalize_email(params.get("workerEmail", [""])[0])
                manager_email = normalize_email(params.get("managerEmail", [""])[0])
                filters: List[Tuple[str, str]] = [("order", "date.desc")]
                if worker_email:
                    filters.append(("worker_email", f"eq.{worker_email}"))
                elif manager_email:
                    filters.append(("manager_email", f"eq.{manager_email}"))
                rows = DB.select("applications", filters)
                self._send_json(200, {"applications": [row_to_application(r) for r in rows]})
                return

            if path == "/api/saved-jobs":
                worker_email = normalize_email(params.get("workerEmail", [""])[0])
                if not worker_email:
                    self._send_json(200, {"savedJobs": []})
                    return
                rows = DB.select(
                    "saved_jobs",
                    [
                        ("select", "date,jobs(*)"),
                        ("worker_email", f"eq.{worker_email}"),
                        ("order", "date.desc"),
                    ],
                )
                saved_jobs = [row_to_job(r["jobs"]) for r in rows if isinstance(r.get("jobs"), dict)]
                self._send_json(200, {"savedJobs": saved_jobs})
                return

            if path == "/api/offers":
                worker_email = normalize_email(params.get("workerEmail", [""])[0])
                manager_email = normalize_email(params.get("managerEmail", [""])[0])
                filters = [("order", "date.desc")]
                if worker_email:
                    filters.append(("worker_email", f"eq.{worker_email}"))
                elif manager_email:
                    filters.append(("manager_email", f"eq.{manager_email}"))
                rows = DB.select("offers", filters)
                self._send_json(200, {"offers": [row_to_offer(r) for r in rows]})
                return

            if path == "/api/messages":
                email = normalize_email(params.get("email", [""])[0])
                other = normalize_email(params.get("otherEmail", [""])[0])
                if email and other:
                    e_q = pg_quote(email)
                    o_q = pg_quote(other)
                    rows = DB.select(
                        "messages",
                        [
                            (
                                "or",
                                f"(and(from_email.eq.{e_q},to_email.eq.{o_q}),and(from_email.eq.{o_q},to_email.eq.{e_q}))",
                            ),
                            ("order", "date.asc"),
                        ],
                    )
                elif email:
                    e_q = pg_quote(email)
                    rows = DB.select(
                        "messages",
                        [("or", f"(from_email.eq.{e_q},to_email.eq.{e_q})"), ("order", "date.asc")],
                    )
                else:
                    rows = []
                self._send_json(200, {"messages": [row_to_message(r) for r in rows]})
                return

            if path == "/api/notifications":
                email = normalize_email(params.get("email", [""])[0])
                if not email:
                    self._send_json(200, {"notifications": []})
                    return
                rows = DB.select(
                    "notifications",
                    [("to_email", f"eq.{email}"), ("order", "date.desc"), ("limit", "30")],
                )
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
            self._handle_exception(exc)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._check_rate_limit("POST", path):
            return

        try:
            body = self._read_json()

            if path == "/api/auth/verify-otp/send":
                code, res = op_send_verify_otp(body)
                self._send_json(code, res)
                return
            if path == "/api/auth/verify-otp/confirm":
                code, res = op_confirm_verify_otp(body)
                self._send_json(code, res)
                return
            if path == "/api/voice/parse":
                parsed_v = parse_voice_query(str(body.get("transcript") or ""))
                self._send_json(200, parsed_v)
                return
            if path.startswith("/api/jobs/") and path.endswith("/voice-note"):
                mid = path[len("/api/jobs/") : -len("/voice-note")]
                job_id = _parse_positive_int(mid)
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                ctx = self._require_role(("employer", "admin"), "attach_voice_note", fallback_email=str(body.get("managerEmail") or ""))
                if ctx is None:
                    return
                code, res = op_attach_voice_note(job_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/jobs/") and path.endswith("/ivr-alert"):
                mid = path[len("/api/jobs/") : -len("/ivr-alert")]
                job_id = _parse_positive_int(mid)
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                code, res = op_trigger_ivr_alert(job_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/attendance/") and path.endswith("/no-show"):
                mid = path[len("/api/attendance/") : -len("/no-show")]
                app_id = _parse_positive_int(mid)
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                ctx = self._require_role(("employer", "admin"), "mark_no_show", fallback_email=str(body.get("managerEmail") or ""))
                if ctx is None:
                    return
                code, res = op_mark_no_show(app_id, body)
                self._send_json(code, res)
                return
            if path == "/api/ratings":
                code, res = op_submit_rating(body)
                self._send_json(code, res)
                return
            if path == "/api/reports":
                code, res = op_submit_report(body)
                self._send_json(code, res)
                return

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
                ctx = self._require_role(("employer", "admin"), "create_job", fallback_email=str(body.get("managerEmail") or ""))
                if ctx is None:
                    return
                code, res = op_create_job(body)
                self._send_json(code, res)
                return
            if path.startswith("/api/jobs/") and path.endswith("/accept"):
                mid = path[len("/api/jobs/") : -len("/accept")]
                job_id = _parse_positive_int(mid)
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                code, res = op_apply_job({**body, "jobId": job_id, "quick": True})
                self._send_json(code, res)
                return
            if path.startswith("/api/jobs/") and path.endswith("/notify-nearby"):
                mid = path[len("/api/jobs/") : -len("/notify-nearby")]
                job_id = _parse_positive_int(mid)
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                code, res = op_notify_job_nearby(job_id, body)
                self._send_json(code, res)
                return
            if path == "/api/applications":
                code, res = op_apply_job(body)
                self._send_json(code, res)
                return
            if path == "/api/calls/masked":
                code, res = op_initiate_masked_call(body)
                self._send_json(code, res)
                return
            if path == "/api/attendance/verify":
                code, res = op_verify_attendance(body)
                self._send_json(code, res)
                return
            if path.startswith("/api/attendance/") and path.endswith("/regenerate"):
                mid = path[len("/api/attendance/") : -len("/regenerate")]
                app_id = _parse_positive_int(mid)
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                code, res = op_regenerate_attendance(app_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/attendance/") and path.endswith("/checkout"):
                mid = path[len("/api/attendance/") : -len("/checkout")]
                app_id = _parse_positive_int(mid)
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                code, res = op_checkout_attendance(app_id, body)
                self._send_json(code, res)
                return
            if path == "/api/payments/mark-paid":
                ctx = self._require_role(("employer", "admin"), "mark_payment_paid", fallback_email=str(body.get("managerEmail") or ""))
                if ctx is None:
                    return
                code, res = op_mark_payment_paid(body)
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
                ctx = self._require_role(("admin",), "export_xml", fallback_email=str(body.get("adminEmail") or ""))
                if ctx is None:
                    return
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
            self._handle_exception(exc)

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._check_rate_limit("PUT", path):
            return
        try:
            body = self._read_json()
            if path.startswith("/api/users/"):
                email = urllib.parse.unquote(path[len("/api/users/") :])
                code, res = op_update_user(email, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/jobs/"):
                job_id = _parse_positive_int(path[len("/api/jobs/") :])
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                code, res = op_update_job(job_id, body)
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._handle_exception(exc)

    def do_PATCH(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._check_rate_limit("PATCH", path):
            return
        try:
            body = self._read_json()
            if path.startswith("/api/applications/"):
                app_id = _parse_positive_int(path[len("/api/applications/") :])
                if app_id is None:
                    self._send_json(400, {"error": "Invalid application ID"})
                    return
                code, res = op_respond_application(app_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/offers/"):
                offer_id = _parse_positive_int(path[len("/api/offers/") :])
                if offer_id is None:
                    self._send_json(400, {"error": "Invalid offer ID"})
                    return
                code, res = op_respond_offer(offer_id, body)
                self._send_json(code, res)
                return
            if path.startswith("/api/payments/"):
                payment_id = _parse_positive_int(path[len("/api/payments/") :])
                if payment_id is None:
                    self._send_json(400, {"error": "Invalid payment ID"})
                    return
                code, res = op_mark_payment_paid(body, payment_id=payment_id)
                self._send_json(code, res)
                return
            if path.startswith("/api/reports/"):
                report_id = _parse_positive_int(path[len("/api/reports/") :])
                if report_id is None:
                    self._send_json(400, {"error": "Invalid report ID"})
                    return
                ctx = self._require_role(("admin",), "update_report", fallback_email=str(body.get("adminEmail") or ""))
                if ctx is None:
                    return
                code, res = op_update_report(report_id, body, ctx.get("email", ""))
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._handle_exception(exc)

    def do_DELETE(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if not self._check_rate_limit("DELETE", path):
            return
        try:
            if path.startswith("/api/jobs/"):
                job_id = _parse_positive_int(path[len("/api/jobs/") :])
                if job_id is None:
                    self._send_json(400, {"error": "Invalid job ID"})
                    return
                code, res = op_delete_job(job_id)
                self._send_json(code, res)
                return
            self._send_json(404, {"error": f"Not found: {path}"})
        except Exception as exc:
            self._handle_exception(exc)


def serve() -> None:
    host = CONFIG["pythonHost"]
    port = CONFIG["pythonPort"]
    if DB.is_configured():
        try:
            init_db()
            print(f"[db_service] Connected to Supabase ({CONFIG['supabaseUrl']}, schema: {CONFIG['supabaseSchema']})")
        except SupabaseError as exc:
            print(f"[db_service] Warning: Supabase check failed at startup: {exc.message}", file=sys.stderr)
    else:
        print(
            "[db_service] Warning: SUPABASE_SECRET_KEY is not set. Copy .env.example to .env and add your key.",
            file=sys.stderr,
        )

    server = ThreadingHTTPServer((host, port), RequestHandler)
    print(f"[db_service] Supabase service listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description="WorkConnect Python Supabase Service")
    parser.add_argument("--init", action="store_true", help="Verify Supabase connection and schema tables")
    parser.add_argument("--export-xml", action="store_true", help="Export Supabase data to XML")
    parser.add_argument("--serve", action="store_true", help="Start HTTP Supabase service")
    args = parser.parse_args()

    try:
        if args.init:
            init_db()
            print(f"[db_service] Verified Supabase schema at {CONFIG['supabaseUrl']} ({CONFIG['supabaseSchema']})")
        if args.export_xml:
            out = export_xml()
            print(f"[db_service] Exported XML snapshot to {out}")
    except SupabaseError as exc:
        print(f"[db_service] Error: {exc.message}", file=sys.stderr)
        sys.exit(1)

    if args.serve or (not args.init and not args.export_xml):
        serve()


if __name__ == "__main__":
    main()
