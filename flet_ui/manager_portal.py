"""Manager Portal implemented in pure Python + Flet (Flutter Material 3 App Layout)."""

from __future__ import annotations

import datetime
from typing import Any, Callable, Dict, Optional

import flet as ft

from backend.db_service import JOB_ROLES
from flet_ui.api_client import WorkConnectApi
from flet_ui.components import (
    BORDER,
    DANGER,
    EDUCATIONS,
    EXPERIENCES,
    PRIMARY,
    SECONDARY,
    SUCCESS,
    SURFACE,
    TEXT_MAIN,
    TEXT_MUTED,
    TIMINGS,
    WARNING,
    WORK_TYPES,
    app_frame,
    build_messages_view,
    build_payments_view,
    build_referral_view,
    build_wage_estimator_view,
    format_money,
    language_menu,
    quick_action_pill,
    section_header,
    show_app_sheet,
    show_masked_call_sheet,
    show_toast,
    stat_card,
    status_chip,
    time_ago,
    trust_score_card,
)
from flet_ui.i18n import tr


class ManagerPortal:
    MENU_KEYS = [
        (ft.Icons.HOME, "menu_dashboard"),
        (ft.Icons.ADD_CIRCLE, "menu_post_job"),
        (ft.Icons.WORK, "menu_my_jobs"),
        (ft.Icons.PEOPLE, "menu_client_requests"),
        (ft.Icons.VERIFIED, "menu_accepted_workers"),
        (ft.Icons.RECEIPT_LONG, "menu_payments"),
        (ft.Icons.CHAT, "menu_messages"),
        (ft.Icons.CALCULATE, "menu_wage_estimator"),
        (ft.Icons.GROUP_ADD, "menu_referrals"),
        (ft.Icons.MANAGE_ACCOUNTS, "menu_account"),
    ]

    def __init__(
        self,
        page: ft.Page,
        api: WorkConnectApi,
        user: Dict[str, Any],
        lang: str,
        on_lang_change: Callable[[str], None],
        on_user_updated: Callable[[Dict[str, Any]], None],
        on_logout: Callable[[], None],
    ) -> None:
        self.page = page
        self.api = api
        self.user = user
        self.lang = lang
        self.on_lang_change = on_lang_change
        self.on_user_updated = on_user_updated
        self.on_logout = on_logout

        self.section_idx = 0
        self.data: Dict[str, Any] = {}
        self.active_peer: Optional[Dict[str, str]] = None
        self.last_posted_job_id: Optional[int] = None
        self.body_host = ft.Container(expand=True)

    def _t(self, key: str) -> str:
        return tr(self.lang, key)

    def refresh(self, render: bool = True) -> None:
        try:
            res = self.api.manager_dashboard(self.user["email"])
            self.data = res
            self.user = res["user"]
            self.on_user_updated(self.user)
        except Exception as exc:
            show_toast(self.page, str(exc), "error")
        if render:
            self.render()

    def _unread_msg_count(self) -> int:
        me = (self.user.get("email") or "").lower()
        return sum(1 for m in (self.data.get("messages") or []) if m["to"].lower() == me and not m.get("read"))

    def render(self) -> None:
        if not self.data:
            self.refresh(render=False)

        first_name = (self.user.get("name") or "Manager").split()[0]
        unread_notifs = sum(1 for n in (self.data.get("notifications") or []) if not n.get("actioned"))
        pending_reqs = int((self.data.get("stats") or {}).get("pending", 0))
        unread_msgs = self._unread_msg_count()

        def on_drawer_change(e: ft.ControlEvent) -> None:
            idx = e.control.selected_index
            if idx == len(self.MENU_KEYS):
                self.page.close_drawer()
                self.on_logout()
                return
            self.section_idx = idx
            self.page.close_drawer()
            self.render_body()

        drawer = ft.NavigationDrawer(
            selected_index=self.section_idx,
            on_change=on_drawer_change,
            controls=[
                ft.Container(
                    padding=18,
                    bgcolor=SURFACE,
                    content=ft.Row(
                        [
                            ft.CircleAvatar(
                                radius=22,
                                bgcolor=SECONDARY,
                                content=ft.Text(first_name[:1].upper(), color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            ),
                            ft.Column(
                                [
                                    ft.Text(self.user.get("name", self._t("manager")), size=15, weight=ft.FontWeight.W_800),
                                    ft.Text(f"{self._t('manager_portal')} · {self.user.get('city') or self.user.get('district') or ''}", size=12, color=TEXT_MUTED),
                                ],
                                spacing=1,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                ),
                ft.Divider(height=1),
                *[ft.NavigationDrawerDestination(icon=ic, label=self._t(key)) for ic, key in self.MENU_KEYS],
                ft.Divider(),
                ft.NavigationDrawerDestination(icon=ft.Icons.LOGOUT, label=self._t("menu_logout")),
            ],
        )

        def on_nav_change(e: ft.ControlEvent) -> None:
            idx = e.control.selected_index
            self.section_idx = 6 if idx == 4 else idx
            self.render_body()

        nav_bar = ft.NavigationBar(
            bgcolor=ft.Colors.WHITE,
            selected_index=self.section_idx if self.section_idx < 4 else (4 if self.section_idx == 6 else 0),
            on_change=on_nav_change,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label=self._t("nav_home")),
                ft.NavigationBarDestination(icon=ft.Icons.ADD_CIRCLE_OUTLINE, selected_icon=ft.Icons.ADD_CIRCLE, label=self._t("nav_post")),
                ft.NavigationBarDestination(icon=ft.Icons.WORK_OUTLINE, selected_icon=ft.Icons.WORK, label=self._t("nav_jobs")),
                ft.NavigationBarDestination(
                    icon=ft.Icons.PEOPLE_OUTLINE,
                    selected_icon=ft.Icons.PEOPLE,
                    label=self._t("nav_requests"),
                    badge=str(pending_reqs) if pending_reqs > 0 else None,
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.CHAT_BUBBLE_OUTLINE,
                    selected_icon=ft.Icons.CHAT_BUBBLE,
                    label=self._t("nav_chat"),
                    badge=str(unread_msgs) if unread_msgs > 0 else None,
                ),
            ],
        )

        self.page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.MENU, on_click=lambda _: self.page.show_drawer()),
            title=ft.Column(
                [
                    ft.Text("WorkConnect", size=16, weight=ft.FontWeight.W_900, color=TEXT_MAIN),
                    ft.Text(f"{self._t('manager')} · {first_name}", size=11, color=TEXT_MUTED),
                ],
                spacing=0,
            ),
            bgcolor=ft.Colors.WHITE,
            actions=[
                ft.IconButton(
                    ft.Icons.NOTIFICATIONS_OUTLINED,
                    tooltip=self._t("notifications"),
                    badge=str(unread_notifs) if unread_notifs > 0 else None,
                    on_click=lambda _: self._show_notifs_sheet(),
                ),
                language_menu(self.lang, self.on_lang_change),
                ft.Container(
                    padding=ft.Padding.only(right=10, left=4),
                    content=ft.GestureDetector(
                        on_tap=lambda _: self._go(9),
                        content=ft.CircleAvatar(
                            radius=16,
                            bgcolor=SECONDARY,
                            content=ft.Text(first_name[:1].upper(), color=ft.Colors.WHITE, size=13, weight=ft.FontWeight.BOLD),
                        ),
                    ),
                ),
            ],
        )
        self.page.drawer = drawer
        self.page.navigation_bar = nav_bar
        self.page.floating_action_button_location = ft.FloatingActionButtonLocation.END_FLOAT
        self.page.floating_action_button = ft.FloatingActionButton(
            icon=ft.Icons.ADD if self.section_idx != 1 else ft.Icons.REFRESH,
            bgcolor=SECONDARY,
            foreground_color=ft.Colors.WHITE,
            tooltip=self._t("menu_post_job"),
            on_click=lambda _: self._go(1) if self.section_idx != 1 else self.refresh(),
        )
        self.page.controls = [app_frame(self.body_host)]
        self.render_body()

    def _go(self, idx: int) -> None:
        self.section_idx = idx
        self.render()

    def _respond_app(self, app_id: int, status: str) -> None:
        try:
            res = self.api.respond_application(app_id, status, manager_email=self.user["email"])
            show_toast(self.page, res.get("message", f"Booking {status}"), "success" if status in ("accepted", "confirmed") else "info")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _masked_call(self, app: Dict[str, Any]) -> None:
        try:
            res = self.api.initiate_masked_call(int(app["id"]), self.user["email"])
            call_info = res.get("call") or {}
            show_masked_call_sheet(
                self.page,
                call_info,
                lambda: self._message_worker(app["workerEmail"], app["workerName"]),
            )
            self.refresh(render=False)
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _regenerate_attendance(self, app_id: int) -> None:
        try:
            res = self.api.regenerate_attendance(app_id, self.user["email"])
            show_toast(self.page, res.get("message", "New OTP/QR generated!"), "success")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _checkout_attendance(self, app_id: int) -> None:
        try:
            res = self.api.checkout_attendance(app_id, self.user["email"])
            show_toast(self.page, res.get("message", "Checked out"), "success")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _open_mark_paid_sheet(self, app_id: int) -> None:
        apps = self.data.get("applications") or []
        app = next((x for x in apps if int(x["id"]) == int(app_id)), None)
        if not app:
            return
        pay = app.get("payment") or {}
        default_amt = pay.get("amount") or app.get("wageAmount") or ""
        amt_f = ft.TextField(label="Amount (₹) *", value=str(default_amt) if default_amt else "", keyboard_type=ft.KeyboardType.NUMBER, border=ft.InputBorder.OUTLINE)
        date_f = ft.TextField(label="Payment Date (YYYY-MM-DD) *", value=datetime.date.today().isoformat(), border=ft.InputBorder.OUTLINE)
        method_dd = ft.Dropdown(
            label="Payment Method",
            value="upi",
            border=ft.InputBorder.OUTLINE,
            options=[
                ft.dropdown.Option("upi", "UPI"),
                ft.dropdown.Option("cash", "Cash"),
                ft.dropdown.Option("bank_transfer", "Bank Transfer"),
            ],
        )
        ref_f = ft.TextField(label="Reference / Note (Optional)", border=ft.InputBorder.OUTLINE)

        def submit(_: ft.ControlEvent) -> None:
            try:
                res = self.api.mark_payment_paid(
                    {
                        "appId": int(app_id),
                        "managerEmail": self.user["email"],
                        "amount": (amt_f.value or "").strip(),
                        "paymentDate": (date_f.value or "").strip(),
                        "paymentMethod": method_dd.value or "upi",
                        "referenceNote": (ref_f.value or "").strip(),
                    }
                )
                self.page.pop_dialog()
                show_toast(self.page, res.get("message", "Marked paid!"), "success")
                self.refresh()
            except Exception as exc:
                show_toast(self.page, str(exc), "error")

        show_app_sheet(
            self.page,
            "Mark Payment Paid",
            [
                ft.Text(f"{app['workerName']} · {app['jobTitle']}", color=TEXT_MUTED),
                amt_f,
                date_f,
                method_dd,
                ref_f,
                ft.FilledButton("Confirm & Mark Paid", icon=ft.Icons.CHECK_CIRCLE, bgcolor=SUCCESS, width=float("inf"), on_click=submit),
            ],
        )

    def _send_offer(self, app_id: int) -> None:
        try:
            res = self.api.send_offer(app_id)
            show_toast(self.page, res.get("message", "Job offer sent!"), "success")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _message_worker(self, worker_email: str, worker_name: str) -> None:
        msgs = self.data.get("messages") or []
        me = self.user["email"].lower()
        exists = any((m["from"].lower() == me and m["to"].lower() == worker_email.lower()) or (m["from"].lower() == worker_email.lower() and m["to"].lower() == me) for m in msgs)
        if not exists:
            try:
                self.api.send_message({"from": self.user["email"], "fromName": self.user["name"], "to": worker_email, "toName": worker_name, "text": "(Conversation started)"})
                self.refresh(render=False)
            except Exception as exc:
                show_toast(self.page, str(exc), "error")
                return
        self.active_peer = {"email": worker_email, "name": worker_name}
        self._go(6)

    def _show_worker_sheet(self, app: Dict[str, Any]) -> None:
        w = app.get("workerProfile")
        if not w and app.get("workerEmail"):
            try:
                w = self.api.fetch_user(app["workerEmail"], viewer_email=self.user["email"]).get("user")
            except Exception:
                w = None

        name = (w or {}).get("name") or app.get("workerName") or self._t("worker")
        masked_phone = app.get("workerMobile") or (w or {}).get("mobile") or "Hidden for privacy"
        addr = ", ".join([p for p in [(w or {}).get("city"), (w or {}).get("district"), (w or {}).get("state")] if p]) or "Not specified"
        unlocked = bool(app.get("contactUnlocked"))

        body_controls: list[ft.Control] = []
        if w:
            body_controls.append(trust_score_card(w, self.lang))
        body_controls.append(
            ft.Container(
                bgcolor=SURFACE,
                border=ft.Border.all(1, BORDER),
                border_radius=12,
                padding=12,
                content=ft.Column(
                    [
                        ft.Text(
                            f"Masked Relay: {app.get('maskedNumber')} (Ext. {app.get('callSessionCode')})"
                            if unlocked
                            else f"Phone: {masked_phone} (Confirm to unlock masked call & chat)"
                        ),
                        ft.Text(f"Address: {addr}"),
                        ft.Text(f"Requested Job: {app['jobTitle']} ({'confirmed' if unlocked else app['status']})"),
                        ft.Text(f"Experience: {(w or {}).get('experience') or '-'}"),
                        ft.Text(f"Work Type: {(w or {}).get('workType') or '-'}"),
                        ft.Text(f"Skill Tests: {', '.join((w or {}).get('skillTestPassed') or []) or 'None'}"),
                    ],
                    spacing=4,
                ),
            )
        )

        actions: list[ft.Control] = []
        if unlocked:
            actions.extend(
                [
                    ft.FilledButton("Masked Call", icon=ft.Icons.PHONE, on_click=lambda _: (self.page.pop_dialog(), self._masked_call(app)), expand=True),
                    ft.OutlinedButton("Chat", icon=ft.Icons.CHAT, on_click=lambda _: (self.page.pop_dialog(), self._message_worker(app["workerEmail"], name))),
                ]
            )
        if app["status"] == "pending":
            actions.extend(
                [
                    ft.FilledButton("Confirm & Unlock", bgcolor=SUCCESS, on_click=lambda _: (self.page.pop_dialog(), self._respond_app(app["id"], "confirmed"))),
                    ft.OutlinedButton("Decline", on_click=lambda _: (self.page.pop_dialog(), self._respond_app(app["id"], "rejected"))),
                ]
            )
        if actions:
            body_controls.append(ft.Row(actions, wrap=True, spacing=8))
        show_app_sheet(self.page, name, body_controls)

    def _show_notifs_sheet(self) -> None:
        unread = [n for n in (self.data.get("notifications") or []) if not n.get("actioned")]
        items: list[ft.Control] = []
        for n in unread[:8]:
            if n.get("type") == "application" and n.get("appId"):
                items.append(
                    ft.ListTile(
                        title=ft.Text(n["text"], size=13),
                        subtitle=ft.Text(time_ago(n["date"]), size=11),
                        trailing=ft.Row(
                            [
                                ft.IconButton(ft.Icons.CHECK_CIRCLE, icon_color=SUCCESS, on_click=lambda _, aid=n["appId"]: (self.page.pop_dialog(), self._respond_app(aid, "accepted"))),
                                ft.IconButton(ft.Icons.CANCEL, icon_color=DANGER, on_click=lambda _, aid=n["appId"]: (self.page.pop_dialog(), self._respond_app(aid, "rejected"))),
                            ],
                            tight=True,
                        ),
                    )
                )
            else:
                items.append(ft.ListTile(title=ft.Text(n["text"], size=13), subtitle=ft.Text(time_ago(n["date"]), size=11)))
        show_app_sheet(self.page, self._t("notifications"), items or [ft.Text(self._t("no_new_notifications"), color=TEXT_MUTED)])

    def _edit_job(self, job: Dict[str, Any]) -> None:
        title_f = ft.TextField(label=self._t("lbl_job_title").replace(" *", ""), value=job["title"], border=ft.InputBorder.OUTLINE)

        def save(_) -> None:
            t = (title_f.value or "").strip()
            if not t:
                return
            self.page.pop_dialog()
            try:
                res = self.api.update_job_title(job["id"], t)
                show_toast(self.page, res.get("message", "Job updated"), "success")
                self.refresh()
            except Exception as exc:
                show_toast(self.page, str(exc), "error")

        self.page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(self._t("edit")),
                content=title_f,
                actions=[
                    ft.TextButton("Cancel", on_click=lambda _: self.page.pop_dialog()),
                    ft.FilledButton(self._t("save"), on_click=save),
                ],
            )
        )

    def _delete_job(self, job_id: int) -> None:
        try:
            res = self.api.delete_job(job_id)
            show_toast(self.page, res.get("message", "Job deleted"), "info")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _job_card(self, job: Dict[str, Any]) -> ft.Container:
        return ft.Container(
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, BORDER),
            border_radius=16,
            padding=14,
            content=ft.Column(
                [
                    ft.Row([ft.Text(job["title"], size=15, weight=ft.FontWeight.W_800, expand=True), status_chip(job["status"])]),
                    ft.Text(f"{job['role']} · {job.get('location') or job['city']} · {job['workers']} workers", size=12, color=TEXT_MUTED),
                    ft.Row(
                        [
                            *( [ft.Chip(label=ft.Text(job["wageDisplay"], size=11), bgcolor=ft.Colors.with_opacity(0.12, SUCCESS))] if job.get("wageDisplay") else [] ),
                            ft.Chip(label=ft.Text(f"{job.get('notifiedWorkersCount', 0)} notified ≤ {job.get('notifyRadiusKm', 5)} km", size=11)),
                            ft.Chip(label=ft.Text((job.get("startTime") or job["timing"]).replace("T", " "), size=11)),
                        ],
                        wrap=True,
                    ),
                    ft.Row(
                        [
                            ft.OutlinedButton(self._t("edit"), icon=ft.Icons.EDIT, on_click=lambda _, j=job: self._edit_job(j)),
                            ft.TextButton(self._t("delete"), icon=ft.Icons.DELETE, on_click=lambda _, jid=job["id"]: self._delete_job(jid)),
                        ]
                    ),
                ],
                spacing=8,
            ),
        )

    def render_body(self) -> None:
        idx = self.section_idx
        if idx == 0:
            s = self.data.get("stats") or {}
            jobs = self.data.get("jobs") or []
            apps = self.data.get("applications") or []

            quick_strip = ft.Row(
                scroll=ft.ScrollMode.AUTO,
                spacing=10,
                controls=[
                    quick_action_pill(ft.Icons.ADD_CIRCLE, self._t("qa_post_job"), lambda _: self._go(1), SECONDARY),
                    quick_action_pill(ft.Icons.PEOPLE, self._t("stat_requests"), lambda _: self._go(3), WARNING),
                    quick_action_pill(ft.Icons.VERIFIED, self._t("stat_accepted"), lambda _: self._go(4), SUCCESS),
                    quick_action_pill(ft.Icons.RECEIPT_LONG, self._t("menu_payments"), lambda _: self._go(5), SUCCESS),
                    quick_action_pill(ft.Icons.CALCULATE, self._t("qa_wages"), lambda _: self._go(7), PRIMARY),
                    quick_action_pill(ft.Icons.GROUP_ADD, self._t("menu_referrals"), lambda _: self._go(8), PRIMARY),
                ],
            )

            stats_strip = ft.Row(
                scroll=ft.ScrollMode.AUTO,
                spacing=10,
                controls=[
                    stat_card(self._t("stat_active_jobs"), s.get("activeJobs", 0), ft.Icons.WORK),
                    stat_card(self._t("stat_pending"), s.get("pending", 0), ft.Icons.HOURGLASS_TOP, WARNING),
                    stat_card(self._t("stat_accepted"), s.get("accepted", 0), ft.Icons.CHECK_CIRCLE, SUCCESS),
                    stat_card(self._t("stat_checked_in"), s.get("checkedIn", 0), ft.Icons.QR_CODE, PRIMARY),
                    stat_card(self._t("stat_total_paid"), format_money(s.get("totalPaid", 0)), ft.Icons.CURRENCY_RUPEE, SUCCESS),  # type: ignore[arg-type]
                ],
            )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    quick_strip,
                    stats_strip,
                    section_header(self._t("my_job_posts"), f"+ {self._t('post_job')}", lambda _: self._go(1)),
                    *( [self._job_card(j) for j in jobs[:3]] if jobs else [ft.Text(self._t("no_jobs_posted"), color=TEXT_MUTED)] ),
                    section_header(self._t("recent_requests"), self._t("view_all"), lambda _: self._go(3)),
                    *(
                        [
                            ft.Container(
                                bgcolor=ft.Colors.WHITE,
                                border=ft.Border.all(1, BORDER),
                                border_radius=14,
                                content=ft.ListTile(
                                    title=ft.Text(a["workerName"], weight=ft.FontWeight.BOLD),
                                    subtitle=ft.Text(a["jobTitle"]),
                                    trailing=status_chip(a["status"]),
                                    on_click=lambda _, app=a: self._show_worker_sheet(app),
                                ),
                            )
                            for a in apps[:5]
                        ]
                        if apps
                        else [ft.Text(self._t("no_requests"), color=TEXT_MUTED)]
                    ),
                ],
            )
        elif idx == 1:
            role_dd = ft.Dropdown(label="Job Role *", value=JOB_ROLES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(r) for r in JOB_ROLES])
            wage_f = ft.TextField(label="Wage Amount (₹) *", hint_text="e.g., 900", keyboard_type=ft.KeyboardType.NUMBER, border=ft.InputBorder.OUTLINE)
            wage_unit_dd = ft.Dropdown(
                label="Wage Unit *",
                value="day",
                border=ft.InputBorder.OUTLINE,
                options=[ft.dropdown.Option("day", "Per Day"), ft.dropdown.Option("hour", "Per Hour"), ft.dropdown.Option("job", "Per Job")],
            )
            loc_f = ft.TextField(label="Site Location / Landmark *", hint_text="e.g., Brodipet 4th Lane", border=ft.InputBorder.OUTLINE)
            lat_f = ft.TextField(label="Latitude (Optional GPS)", value=str(self.user.get("latitude") or ""), border=ft.InputBorder.OUTLINE)
            lng_f = ft.TextField(label="Longitude (Optional GPS)", value=str(self.user.get("longitude") or ""), border=ft.InputBorder.OUTLINE)
            workers_f = ft.TextField(label="Workers Required", value="1", keyboard_type=ft.KeyboardType.NUMBER, border=ft.InputBorder.OUTLINE)
            wt_dd = ft.Dropdown(label=self._t("lbl_worktype"), value="Daily Wage", border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(w) for w in WORK_TYPES])
            timing_dd = ft.Dropdown(label="Shift Timing", value="Flexible", border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(t) for t in TIMINGS])
            exp_dd = ft.Dropdown(label=self._t("lbl_experience"), value=EXPERIENCES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(e) for e in EXPERIENCES])
            edu_dd = ft.Dropdown(label=self._t("lbl_education"), value=EDUCATIONS[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(e) for e in EDUCATIONS])
            notify_chk = ft.Checkbox(label="Notify Workers Within 5 km", value=False)

            def post_job(_: ft.ControlEvent) -> None:
                try:
                    workers_cnt = max(1, int((workers_f.value or "1").strip()))
                except ValueError:
                    workers_cnt = 1
                try:
                    wage_val = float((wage_f.value or "0").strip())
                except ValueError:
                    wage_val = 0
                loc = (loc_f.value or "").strip()
                if not role_dd.value or not loc or wage_val <= 0:
                    show_toast(self.page, "Select Job Role and enter Site Location and Wage (>0)", "error")
                    return
                payload: Dict[str, Any] = {
                    "title": f"{role_dd.value} needed at {loc}",
                    "role": role_dd.value,
                    "wageAmount": wage_val,
                    "wageUnit": wage_unit_dd.value or "day",
                    "location": loc,
                    "city": self.user.get("city") or loc,
                    "district": self.user.get("district") or self.user.get("city") or loc,
                    "workers": workers_cnt,
                    "workType": wt_dd.value,
                    "timing": timing_dd.value,
                    "experience": exp_dd.value,
                    "education": edu_dd.value,
                    "notifyNearby": bool(notify_chk.value),
                    "manager": self.user["name"],
                    "managerEmail": self.user["email"],
                    "state": self.user.get("state", ""),
                }
                if (lat_f.value or "").strip() and (lng_f.value or "").strip():
                    payload["latitude"] = (lat_f.value or "").strip()
                    payload["longitude"] = (lng_f.value or "").strip()
                try:
                    res = self.api.create_job(payload)
                    if isinstance(res.get("job"), dict) and res["job"].get("id"):
                        self.last_posted_job_id = int(res["job"]["id"])
                    show_toast(self.page, res.get("message", "Job posted!"), "success")
                    self.refresh()
                except Exception as exc:
                    show_toast(self.page, str(exc), "error")

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    ft.Text(self._t("post_new_job"), size=20, weight=ft.FontWeight.W_800),
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=16,
                        padding=16,
                        content=ft.Column(
                            [
                                role_dd,
                                wage_f,
                                wage_unit_dd,
                                loc_f,
                                lat_f,
                                lng_f,
                                workers_f,
                                wt_dd,
                                timing_dd,
                                exp_dd,
                                edu_dd,
                                notify_chk,
                                ft.FilledButton("Post Job", icon=ft.Icons.ADD_CIRCLE, on_click=post_job, width=float("inf")),
                            ],
                            spacing=12,
                        ),
                    ),
                ],
            )
        elif idx == 2:
            jobs = self.data.get("jobs") or []
            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[
                    ft.Text(self._t("my_job_posts"), size=20, weight=ft.FontWeight.W_800),
                    *( [self._job_card(j) for j in jobs] if jobs else [ft.Text(self._t("no_jobs_posted"), color=TEXT_MUTED)] ),
                ],
            )
        elif idx == 3:
            apps = self.data.get("applications") or []
            cards = []
            for a in apps:
                actions: list[ft.Control] = []
                if a["status"] == "pending":
                    actions.extend(
                        [
                            ft.FilledButton("Confirm & Unlock", bgcolor=SUCCESS, on_click=lambda _, aid=a["id"]: self._respond_app(aid, "confirmed")),
                            ft.OutlinedButton("Decline", on_click=lambda _, aid=a["id"]: self._respond_app(aid, "rejected")),
                        ]
                    )
                elif a["status"] == "accepted":
                    actions.append(ft.FilledButton("Manage (Call / OTP / Pay)", on_click=lambda _: self._go(4)))
                actions.append(ft.TextButton(self._t("profile"), on_click=lambda _, app=a: self._show_worker_sheet(app)))

                cards.append(
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=14,
                        content=ft.Column(
                            [
                                ft.Row([ft.Text(f"{a['workerName']} ({self._t('trust_score')}: {a.get('workerTrustScore', 0)})", weight=ft.FontWeight.BOLD, color=SECONDARY, expand=True), status_chip(a["status"])]),
                                ft.Text(f"{a['jobTitle']} · {time_ago(a['date'])}", color=TEXT_MUTED, size=12),
                                ft.Row(actions, wrap=True),
                            ],
                            spacing=8,
                        ),
                    )
                )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[ft.Text(self._t("client_requests"), size=20, weight=ft.FontWeight.W_800), *(cards or [ft.Text(self._t("no_requests"), color=TEXT_MUTED)])],
            )
        elif idx == 4:
            accepted = [a for a in (self.data.get("applications") or []) if a["status"] == "accepted"]
            cards = []
            for a in accepted:
                att = a.get("attendance") or {}
                pay = a.get("payment") or {}
                qr_url = self.api.qr_svg_url(int(a["id"]), self.user["email"], str(att.get("qrToken") or att.get("updatedAt") or ""))
                att_controls: list[ft.Control] = []
                if att.get("status") in ("checked_in", "checked_out"):
                    att_controls.append(
                        ft.Text(
                            f"Attendance: {att['status'].replace('_', ' ').upper()} via {(att.get('method') or 'otp').upper()}",
                            color=SUCCESS,
                            weight=ft.FontWeight.BOLD,
                        )
                    )
                    if att.get("status") == "checked_in":
                        att_controls.append(
                            ft.OutlinedButton("Mark Checked Out", on_click=lambda _, aid=int(a["id"]): self._checkout_attendance(aid))
                        )
                else:
                    att_controls.extend(
                        [
                            ft.Container(
                                bgcolor=SURFACE,
                                border=ft.Border.all(1, PRIMARY),
                                border_radius=10,
                                padding=10,
                                alignment=ft.Alignment.CENTER,
                                content=ft.Column(
                                    [
                                        ft.Text("SITE OTP", size=10, color=TEXT_MUTED, weight=ft.FontWeight.BOLD),
                                        ft.Text(str(att.get("otpCode") or "------"), size=24, weight=ft.FontWeight.W_900, color=SECONDARY, selectable=True),
                                        ft.Image(src=qr_url, width=160, height=160, fit=ft.BoxFit.CONTAIN),
                                        ft.Text(str(att.get("qrToken") or ""), size=11, color=TEXT_MUTED, selectable=True),
                                    ],
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                    spacing=4,
                                ),
                            ),
                            ft.TextButton("Regenerate OTP / QR", icon=ft.Icons.REFRESH, on_click=lambda _, aid=int(a["id"]): self._regenerate_attendance(aid)),
                        ]
                    )

                pay_controls: list[ft.Control] = []
                if pay.get("status") == "paid":
                    pay_controls.append(
                        ft.Text(
                            f"PAID {format_money(pay.get('amount'))} on {pay.get('paymentDate')} (#PAY-{pay.get('id')})",
                            color=SUCCESS,
                            weight=ft.FontWeight.W_800,
                        )
                    )
                else:
                    pay_controls.append(
                        ft.FilledButton(
                            "Mark Paid",
                            icon=ft.Icons.CURRENCY_RUPEE,
                            bgcolor=SUCCESS,
                            on_click=lambda _, aid=int(a["id"]): self._open_mark_paid_sheet(aid),
                        )
                    )

                cards.append(
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=14,
                        content=ft.Column(
                            [
                                ft.Row(
                                    [
                                        ft.Text(f"{a['workerName']} ({a.get('workerTrustScore', 0)})", weight=ft.FontWeight.W_800, size=15, expand=True),
                                        status_chip("confirmed"),
                                    ]
                                ),
                                ft.Text(f"{a['jobTitle']} · Phone: {a.get('workerMobile') or '••••'}", size=12, color=TEXT_MUTED),
                                ft.Text(f"Masked Relay: {a.get('maskedNumber') or ''} (Ext. {a.get('callSessionCode') or ''})", size=12, weight=ft.FontWeight.BOLD, color=SECONDARY),
                                ft.Row(
                                    [
                                        ft.FilledButton("Masked Call", icon=ft.Icons.PHONE, on_click=lambda _, app=a: self._masked_call(app)),
                                        ft.OutlinedButton("Chat", icon=ft.Icons.CHAT, on_click=lambda _, app=a: self._message_worker(app["workerEmail"], app["workerName"])),
                                        ft.TextButton("Offer", on_click=lambda _, aid=int(a["id"]): self._send_offer(aid)),
                                    ],
                                    wrap=True,
                                ),
                                ft.Divider(height=8),
                                *att_controls,
                                ft.Divider(height=8),
                                *pay_controls,
                            ],
                            spacing=8,
                        ),
                    )
                )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[
                    ft.Text("Confirmed Workers", size=20, weight=ft.FontWeight.W_800),
                    *(cards or [ft.Text(self._t("no_accepted_workers"), color=TEXT_MUTED)]),
                ],
            )
        elif idx == 5:
            self.body_host.content = build_payments_view(
                self.data.get("payments") or [],
                self.data.get("paymentSummary") or {},
                is_manager=True,
                on_mark_paid=self._open_mark_paid_sheet,
            )
        elif idx == 6:
            def select_peer(peer: Optional[Dict[str, str]]) -> None:
                self.active_peer = peer
                self.refresh()

            self.body_host.content = build_messages_view(
                self.page,
                self.api,
                self.user,
                self.data.get("messages") or [],
                self.active_peer,
                select_peer,
                self.refresh,
                self.lang,
            )
        elif idx == 7:
            self.body_host.content = build_wage_estimator_view(self.lang)
        elif idx == 8:
            def on_ref_updated(u: Dict[str, Any]) -> None:
                self.user = u
                self.on_user_updated(u)
                self.render_body()

            self.body_host.content = build_referral_view(self.page, self.api, self.user, on_ref_updated, self.lang)
        else:
            name_f = ft.TextField(label=self._t("lbl_fullname").replace(" *", ""), value=self.user.get("name", ""), border=ft.InputBorder.OUTLINE)
            mobile_f = ft.TextField(label=self._t("lbl_mobile").replace(" *", ""), value=self.user.get("mobile", ""), border=ft.InputBorder.OUTLINE)
            email_f = ft.TextField(label=self._t("lbl_email_ro"), value=self.user.get("email", ""), read_only=True, border=ft.InputBorder.OUTLINE)
            wt_dd = ft.Dropdown(label=self._t("lbl_worktype").replace(" *", ""), value=self.user.get("workType") if self.user.get("workType") in WORK_TYPES else WORK_TYPES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(w) for w in WORK_TYPES])
            exp_dd = ft.Dropdown(label=self._t("lbl_experience").replace(" *", ""), value=self.user.get("experience") if self.user.get("experience") in EXPERIENCES else EXPERIENCES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(e) for e in EXPERIENCES])
            edu_f = ft.TextField(label=self._t("lbl_education").replace(" (Optional)", ""), value=self.user.get("education", ""), border=ft.InputBorder.OUTLINE)
            state_f = ft.TextField(label=self._t("lbl_state").replace(" *", ""), value=self.user.get("state", ""), border=ft.InputBorder.OUTLINE)
            dist_f = ft.TextField(label=self._t("lbl_district").replace(" *", ""), value=self.user.get("district", ""), border=ft.InputBorder.OUTLINE)
            city_f = ft.TextField(label=self._t("lbl_city").replace(" *", ""), value=self.user.get("city", ""), border=ft.InputBorder.OUTLINE)
            lat_f = ft.TextField(label="Default Site Latitude", value=str(self.user.get("latitude") or ""), border=ft.InputBorder.OUTLINE)
            lng_f = ft.TextField(label="Default Site Longitude", value=str(self.user.get("longitude") or ""), border=ft.InputBorder.OUTLINE)

            def save_profile(_: ft.ControlEvent) -> None:
                payload: Dict[str, Any] = {
                    "name": (name_f.value or "").strip(),
                    "mobile": (mobile_f.value or "").strip(),
                    "workType": wt_dd.value,
                    "experience": exp_dd.value,
                    "education": (edu_f.value or "").strip(),
                    "state": (state_f.value or "").strip(),
                    "district": (dist_f.value or "").strip(),
                    "city": (city_f.value or "").strip(),
                }
                lat_v = (lat_f.value or "").strip()
                lng_v = (lng_f.value or "").strip()
                if lat_v or lng_v:
                    payload["latitude"] = lat_v
                    payload["longitude"] = lng_v
                try:
                    res = self.api.update_user(self.user["email"], payload)
                    self.user = res["user"]
                    self.on_user_updated(self.user)
                    show_toast(self.page, res.get("message", "Profile updated!"), "success")
                    self.refresh()
                except Exception as exc:
                    show_toast(self.page, str(exc), "error")

            def switch_role(_: ft.ControlEvent) -> None:
                try:
                    self.api.update_user(self.user["email"], {"profession": "worker"})
                    show_toast(self.page, "Profession changed. Please login again.", "success")
                    self.on_logout()
                except Exception as exc:
                    show_toast(self.page, str(exc), "error")

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    ft.Text(self._t("account_settings"), size=20, weight=ft.FontWeight.W_800),
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=16,
                        padding=16,
                        content=ft.Column(
                            [
                                name_f,
                                mobile_f,
                                email_f,
                                wt_dd,
                                exp_dd,
                                edu_f,
                                state_f,
                                dist_f,
                                city_f,
                                lat_f,
                                lng_f,
                                ft.FilledButton(self._t("save_profile"), icon=ft.Icons.SAVE, on_click=save_profile, width=float("inf")),
                                ft.OutlinedButton(self._t("switch_to_worker"), icon=ft.Icons.SWAP_HORIZ, on_click=switch_role, width=float("inf")),
                            ],
                            spacing=12,
                        ),
                    ),
                ],
            )
        self.page.update()
