"""HTTP client for the WorkConnect Flet (Python Flutter) app talking to Node.js + Python Supabase API."""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
MOBILE_CONFIG_PATH = Path(__file__).resolve().parent / "mobile_config.json"


def _load_default_api_url() -> str:
    env_url = os.environ.get("WORKCONNECT_API_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")
    try:
        if MOBILE_CONFIG_PATH.exists():
            cfg = json.loads(MOBILE_CONFIG_PATH.read_text(encoding="utf-8"))
            url = str(cfg.get("apiUrl") or "").strip()
            if url:
                return url.rstrip("/")
    except Exception:
        pass
    return "http://localhost:3000/api"


class ApiError(Exception):
    pass


class WorkConnectApi:
    def __init__(self, base_url: Optional[str] = None) -> None:
        self.base_url = (base_url or _load_default_api_url()).rstrip("/")
        self._server_proc: Optional[subprocess.Popen[Any]] = None

    def health(self) -> bool:
        try:
            with httpx.Client(timeout=1.5) as client:
                resp = client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def ensure_server_running(self) -> bool:
        """Ensure shared Node.js + Python Supabase server is running so website & app share the same database."""
        if self.health():
            return True
        if "localhost:3000" not in self.base_url and "127.0.0.1:3000" not in self.base_url:
            return False

        server_js = ROOT_DIR / "server.js"
        if not server_js.exists():
            return False

        try:
            self._server_proc = subprocess.Popen(
                ["node", str(server_js)],
                cwd=str(ROOT_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            return False

        for _ in range(30):
            if self.health():
                return True
            time.sleep(0.2)
        return False

    def _request(self, method: str, path: str, json_body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.request(method, url, json=json_body)
        except httpx.HTTPError as exc:
            raise ApiError('Cannot reach WorkConnect server. Run "npm start" first.') from exc

        try:
            data = resp.json()
        except Exception:
            data = {}

        if resp.status_code >= 400:
            raise ApiError(str(data.get("error") or f"Request failed ({resp.status_code})"))
        return data

    def fetch_stats(self) -> Dict[str, Any]:
        return self._request("GET", "/stats")

    def get_prefs(self) -> Dict[str, Any]:
        return self._request("GET", "/prefs")

    def set_prefs(self, lang: str) -> Dict[str, Any]:
        return self._request("POST", "/prefs", {"lang": lang})

    def login(self, identifier: str, password: str) -> Dict[str, Any]:
        return self._request("POST", "/auth/login", {"identifier": identifier, "password": password})

    def register(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/auth/register", payload)

    def send_forgot_otp(self, email: str) -> Dict[str, Any]:
        return self._request("POST", "/auth/forgot/send-otp", {"email": email})

    def reset_password(self, email: str, otp: str, new_password: str) -> Dict[str, Any]:
        return self._request("POST", "/auth/forgot/reset", {"email": email, "otp": otp, "newPassword": new_password})

    def fetch_user(self, email: str, viewer_email: str = "") -> Dict[str, Any]:
        suffix = f"?viewerEmail={urllib.parse.quote(viewer_email, safe='')}" if viewer_email else ""
        return self._request("GET", f"/users/{urllib.parse.quote(email, safe='')}{suffix}")

    def update_user(self, email: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("PUT", f"/users/{urllib.parse.quote(email, safe='')}", payload)

    def worker_dashboard(self, email: str, query: str = "") -> Dict[str, Any]:
        qp = httpx.QueryParams({"email": email, **({"q": query} if query else {})})
        return self._request("GET", f"/dashboard/worker?{qp}")

    def manager_dashboard(self, email: str) -> Dict[str, Any]:
        qp = httpx.QueryParams({"email": email})
        return self._request("GET", f"/dashboard/manager?{qp}")

    def create_job(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/jobs", payload)

    def notify_job_nearby(self, job_id: int, manager_email: str, enabled: bool = True, radius_km: float = 5.0) -> Dict[str, Any]:
        return self._request(
            "POST",
            f"/jobs/{job_id}/notify-nearby",
            {"managerEmail": manager_email, "enabled": enabled, "notifyRadiusKm": radius_km},
        )

    def update_job_title(self, job_id: int, title: str) -> Dict[str, Any]:
        return self._request("PUT", f"/jobs/{job_id}", {"title": title})

    def delete_job(self, job_id: int) -> Dict[str, Any]:
        return self._request("DELETE", f"/jobs/{job_id}")

    def apply_job(self, job_id: int, worker_email: str, quick: bool = False) -> Dict[str, Any]:
        return self._request("POST", "/applications", {"jobId": job_id, "workerEmail": worker_email, "quick": quick})

    def accept_job(self, job_id: int, worker_email: str) -> Dict[str, Any]:
        return self._request("POST", f"/jobs/{job_id}/accept", {"workerEmail": worker_email})

    def respond_application(self, app_id: int, status: str, manager_email: str = "") -> Dict[str, Any]:
        body: Dict[str, Any] = {"status": status}
        if manager_email:
            body["managerEmail"] = manager_email
        return self._request("PATCH", f"/applications/{app_id}", body)

    def initiate_masked_call(self, app_id: int, caller_email: str) -> Dict[str, Any]:
        return self._request("POST", "/calls/masked", {"appId": app_id, "callerEmail": caller_email})

    def qr_svg_url(self, app_id: int, manager_email: str, version: str = "") -> str:
        qp = httpx.QueryParams({"managerEmail": manager_email, **({"v": version} if version else {})})
        return f"{self.base_url}/hires/{app_id}/qr.svg?{qp}"

    def verify_attendance(
        self,
        app_id: int,
        worker_email: str,
        method: str,
        code: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "appId": app_id,
            "workerEmail": worker_email,
            "method": method,
            "code": code,
        }
        if latitude is not None and longitude is not None:
            body["latitude"] = latitude
            body["longitude"] = longitude
        return self._request("POST", "/attendance/verify", body)

    def regenerate_attendance(self, app_id: int, manager_email: str) -> Dict[str, Any]:
        return self._request("POST", f"/attendance/{app_id}/regenerate", {"managerEmail": manager_email})

    def checkout_attendance(self, app_id: int, manager_email: str) -> Dict[str, Any]:
        return self._request("POST", f"/attendance/{app_id}/checkout", {"managerEmail": manager_email})

    def mark_payment_paid(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/payments/mark-paid", payload)

    def toggle_saved_job(self, job_id: int, worker_email: str) -> Dict[str, Any]:
        return self._request("POST", "/saved-jobs/toggle", {"jobId": job_id, "workerEmail": worker_email})

    def send_offer(self, app_id: int) -> Dict[str, Any]:
        return self._request("POST", "/offers", {"appId": app_id})

    def respond_offer(self, offer_id: int, status: str) -> Dict[str, Any]:
        return self._request("PATCH", f"/offers/{offer_id}", {"status": status})

    def send_message(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", "/messages", payload)

    def mark_messages_read(self, email: str, other_email: str) -> Dict[str, Any]:
        return self._request("POST", "/messages/mark-read", {"email": email, "otherEmail": other_email})

    def submit_skill_test(self, email: str, role: str, answers: List[Optional[int]]) -> Dict[str, Any]:
        return self._request("POST", "/skill-test/submit", {"email": email, "role": role, "answers": answers})

    def apply_referral(self, email: str, code: str) -> Dict[str, Any]:
        return self._request("POST", "/referrals/apply", {"email": email, "code": code})
