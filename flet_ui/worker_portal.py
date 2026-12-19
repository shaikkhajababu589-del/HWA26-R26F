"""Worker Portal implemented in pure Python + Flet (Flutter Material 3 App Layout)."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

import flet as ft

from backend.db_service import SKILL_QUESTIONS
from flet_ui.api_client import WorkConnectApi
from flet_ui.components import (
    BORDER,
    DANGER,
    EXPERIENCES,
    PRIMARY,
    SECONDARY,
    SUCCESS,
    SURFACE,
    TEXT_MAIN,
    TEXT_MUTED,
    WARNING,
    WORK_TYPES,
    app_frame,
    build_messages_view,
    build_payments_view,
    build_referral_view,
    build_wage_estimator_view,
    format_money,
    language_menu,
    match_badge,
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


class WorkerPortal:
    MENU_KEYS = [
        (ft.Icons.HOME, "menu_dashboard"),
        (ft.Icons.SEARCH, "menu_find_jobs"),
        (ft.Icons.ASSIGNMENT, "menu_applications"),
        (ft.Icons.BOOKMARK, "menu_saved"),
        (ft.Icons.CARD_GIFTCARD, "menu_offers"),
        (ft.Icons.RECEIPT_LONG, "menu_payments"),
        (ft.Icons.CHAT, "menu_messages"),
        (ft.Icons.WORKSPACE_PREMIUM, "menu_skill_test"),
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
        self.search_query = ""
        self.role_chip_filter = "All"
        self.data: Dict[str, Any] = {}
        self.active_peer: Optional[Dict[str, str]] = None
        self.skill_role = (user.get("jobRoles") or ["Electrician"])[0]
        if self.skill_role not in SKILL_QUESTIONS:
            self.skill_role = "Electrician"
        self.skill_answers: Dict[int, Optional[int]] = {}
        self.body_host = ft.Container(expand=True)

    def _t(self, key: str) -> str:
        return tr(self.lang, key)

    def refresh(self, render: bool = True) -> None:
        try:
            res = self.api.worker_dashboard(self.user["email"], self.search_query)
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

        first_name = (self.user.get("name") or "Worker").split()[0]
        unread_msgs = self._unread_msg_count()
        notif_count = len(self.data.get("notifications") or [])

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
                                bgcolor=PRIMARY,
                                content=ft.Text(first_name[:1].upper(), color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                            ),
                            ft.Column(
                                [
                                    ft.Text(self.user.get("name", self._t("worker")), size=15, weight=ft.FontWeight.W_800),
                                    ft.Text(f"{self._t('worker_portal')} · {self.user.get('city') or self.user.get('district') or ''}", size=12, color=TEXT_MUTED),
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
                ft.NavigationBarDestination(icon=ft.Icons.SEARCH, selected_icon=ft.Icons.MANAGE_SEARCH, label=self._t("nav_jobs")),
                ft.NavigationBarDestination(icon=ft.Icons.ASSIGNMENT_OUTLINED, selected_icon=ft.Icons.ASSIGNMENT, label=self._t("nav_apps")),
                ft.NavigationBarDestination(icon=ft.Icons.BOOKMARK_BORDER, selected_icon=ft.Icons.BOOKMARK, label=self._t("nav_saved")),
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
                    ft.Text(f"{self._t('welcome_hi')}, {first_name}", size=11, color=TEXT_MUTED),
                ],
                spacing=0,
            ),
            bgcolor=ft.Colors.WHITE,
            actions=[
                ft.IconButton(
                    ft.Icons.NOTIFICATIONS_OUTLINED,
                    tooltip=self._t("notifications"),
                    badge=str(notif_count) if notif_count > 0 else None,
                    on_click=lambda _: self._show_notifs_sheet(),
                ),
                language_menu(self.lang, self.on_lang_change),
                ft.Container(
                    padding=ft.Padding.only(right=10, left=4),
                    content=ft.GestureDetector(
                        on_tap=lambda _: self._go(10),
                        content=ft.CircleAvatar(
                            radius=16,
                            bgcolor=PRIMARY,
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
            icon=ft.Icons.SEARCH if self.section_idx != 1 else ft.Icons.REFRESH,
            bgcolor=PRIMARY,
            foreground_color=ft.Colors.WHITE,
            tooltip=self._t("find_jobs"),
            on_click=lambda _: self._go(1) if self.section_idx != 1 else self.refresh(),
        )
        self.page.controls = [app_frame(self.body_host)]
        self.render_body()

    def _go(self, idx: int) -> None:
        self.section_idx = idx
        self.render()

    def _apply(self, job_id: int, quick: bool = False) -> None:
        try:
            res = self.api.accept_job(job_id, self.user["email"])
            show_toast(self.page, res.get("message", "Job accepted! Waiting for confirmation."), "success")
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
                lambda: self._message_manager(app["managerEmail"], app["managerName"]),
            )
            self.refresh(render=False)
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _toggle_save(self, job_id: int) -> None:
        try:
            res = self.api.toggle_saved_job(job_id, self.user["email"])
            show_toast(self.page, res.get("message", ""), "success" if res.get("saved") else "info")
            self.refresh()
        except Exception as exc:
            show_toast(self.page, str(exc), "error")

    def _message_manager(self, mgr_email: str, mgr_name: str) -> None:
        msgs = self.data.get("messages") or []
        me = self.user["email"].lower()
        exists = any((m["from"].lower() == me and m["to"].lower() == mgr_email.lower()) or (m["from"].lower() == mgr_email.lower() and m["to"].lower() == me) for m in msgs)
        if not exists:
            try:
                self.api.send_message({"from": self.user["email"], "fromName": self.user["name"], "to": mgr_email, "toName": mgr_name, "text": "(Conversation started)"})
                self.refresh(render=False)
            except Exception as exc:
                show_toast(self.page, str(exc), "error")
                return
        self.active_peer = {"email": mgr_email, "name": mgr_name}
        self._go(6)

    def _show_notifs_sheet(self) -> None:
        notifs = self.data.get("notifications") or []
        controls = (
            [
                ft.ListTile(
                    leading=ft.CircleAvatar(bgcolor=ft.Colors.with_opacity(0.14, PRIMARY), content=ft.Icon(ft.Icons.NOTIFICATIONS, size=18, color=SECONDARY)),
                    title=ft.Text(n["text"], size=13),
                    subtitle=ft.Text(time_ago(n["date"]), size=11, color=TEXT_MUTED),
                )
                for n in notifs[:8]
            ]
            if notifs
            else [ft.Text(self._t("no_notifications"), color=TEXT_MUTED)]
        )
        show_app_sheet(self.page, self._t("notifications"), controls)

    def _show_job_sheet(self, job: Dict[str, Any]) -> None:
        def close_and_apply(_) -> None:
            self.page.pop_dialog()
            self._apply(job["id"])

        dist_txt = f" · {job['distanceKm']:.1f} km away" if isinstance(job.get("distanceKm"), (int, float)) else ""
        show_app_sheet(
            self.page,
            job["title"],
            [
                ft.Row([ft.Text(f"{job['manager']} · {job.get('location') or job['city']}{dist_txt}", color=TEXT_MUTED, expand=True), match_badge(int(job.get("matchScore", 0)))]),
                ft.Container(
                    bgcolor=SURFACE,
                    border=ft.Border.all(1, BORDER),
                    border_radius=12,
                    padding=12,
                    content=ft.Column(
                        [
                            ft.Text(f"Skill / Role: {job['role']}"),
                            ft.Text(f"Wage: {job.get('wageDisplay') or 'Discuss on confirm'}", weight=ft.FontWeight.BOLD, color=SUCCESS),
                            ft.Text(f"Start Time: {job.get('startTime') or job['timing']}"),
                            ft.Text(f"Site Location: {job.get('location') or job['city']}"),
                            ft.Text(f"Work Type: {job['workType']} · {job['workers']} workers"),
                            ft.Text("Contact: Masked call & in-app chat unlock after employer confirms.", size=12, color=TEXT_MUTED),
                        ],
                        spacing=4,
                    ),
                ),
                ft.FilledButton(self._t("apply"), icon=ft.Icons.SEND, on_click=close_and_apply, width=float("inf")),
            ],
        )

    def _job_card(self, job: Dict[str, Any]) -> ft.Container:
        saved_ids = self.data.get("savedJobIds") or []
        is_saved = job["id"] in saved_ids
        chips: list[ft.Control] = [ft.Chip(label=ft.Text(job["role"], size=11))]
        if job.get("wageDisplay"):
            chips.append(ft.Chip(label=ft.Text(job["wageDisplay"], size=11, weight=ft.FontWeight.BOLD), bgcolor=ft.Colors.with_opacity(0.12, SUCCESS)))
        if isinstance(job.get("distanceKm"), (int, float)):
            lbl = f"{job['distanceKm']:.1f} km · Nearby" if job.get("isNearby") else f"{job['distanceKm']:.1f} km"
            chips.append(ft.Chip(label=ft.Text(lbl, size=11), bgcolor=ft.Colors.with_opacity(0.12, SUCCESS if job.get("isNearby") else TEXT_MUTED)))
        if job.get("startTime"):
            chips.append(ft.Chip(label=ft.Text(job["startTime"].replace("T", " "), size=11)))

        return ft.Container(
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, BORDER),
            border_radius=16,
            padding=14,
            on_click=lambda _, j=job: self._show_job_sheet(j),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(job["title"], size=15, weight=ft.FontWeight.W_800, color=TEXT_MAIN),
                                    ft.Text(f"{job['manager']} · {job.get('location') or job['city']}", size=12, color=TEXT_MUTED),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            match_badge(int(job.get("matchScore", 0))),
                        ]
                    ),
                    ft.Row(chips, wrap=True, spacing=6),
                    ft.Row(
                        [
                            ft.FilledButton(self._t("apply"), icon=ft.Icons.SEND, on_click=lambda _, jid=job["id"]: self._apply(jid)),
                            ft.OutlinedButton(self._t("saved") if is_saved else self._t("save"), icon=ft.Icons.BOOKMARK if is_saved else ft.Icons.BOOKMARK_BORDER, on_click=lambda _, jid=job["id"]: self._toggle_save(jid)),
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
            smart = self.data.get("smartMatches") or []
            jobs = self.data.get("jobs") or []
            fields = ["name", "mobile", "email", "workType", "experience", "state", "district", "city", "timing"]
            pct = sum(1 for f in fields if self.user.get(f)) / len(fields)

            quick_strip = ft.Row(
                scroll=ft.ScrollMode.AUTO,
                spacing=10,
                controls=[
                    quick_action_pill(ft.Icons.SEARCH, self._t("find_jobs"), lambda _: self._go(1)),
                    quick_action_pill(ft.Icons.RECEIPT_LONG, self._t("menu_payments"), lambda _: self._go(5), SUCCESS),
                    quick_action_pill(ft.Icons.WORKSPACE_PREMIUM, self._t("menu_skill_test"), lambda _: self._go(7), SUCCESS),
                    quick_action_pill(ft.Icons.CALCULATE, self._t("qa_wages"), lambda _: self._go(8), SECONDARY),
                    quick_action_pill(ft.Icons.CARD_GIFTCARD, self._t("qa_offers"), lambda _: self._go(4), WARNING),
                    quick_action_pill(ft.Icons.GROUP_ADD, self._t("menu_referrals"), lambda _: self._go(9), PRIMARY),
                ],
            )

            stats_strip = ft.Row(
                scroll=ft.ScrollMode.AUTO,
                spacing=10,
                controls=[
                    stat_card(self._t("stat_available"), s.get("available", 0), ft.Icons.WORK),
                    stat_card(self._t("stat_nearby"), s.get("nearbyJobs", 0), ft.Icons.NEAR_ME, SUCCESS),
                    stat_card(self._t("stat_pending"), s.get("pending", 0), ft.Icons.HOURGLASS_TOP, WARNING),
                    stat_card(self._t("stat_accepted"), s.get("accepted", 0), ft.Icons.CHECK_CIRCLE, SUCCESS),
                    stat_card(self._t("stat_total_paid"), format_money(s.get("totalPaid", 0)), ft.Icons.CURRENCY_RUPEE, PRIMARY),  # type: ignore[arg-type]
                ],
            )

            smart_controls = (
                [
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        content=ft.ListTile(
                            leading=ft.CircleAvatar(bgcolor=ft.Colors.with_opacity(0.15, PRIMARY), content=ft.Icon(ft.Icons.STAR, color=PRIMARY)),
                            title=ft.Text(j["title"], weight=ft.FontWeight.BOLD, size=14),
                            subtitle=ft.Text(f"{j.get('matchScore', 0)}% match · {j['city']}", size=12),
                            trailing=ft.FilledButton(self._t("quick_apply"), on_click=lambda _, jid=j["id"]: self._apply(jid, quick=True)),
                        ),
                    )
                    for j in smart
                ]
                if smart
                else [ft.Container(bgcolor=ft.Colors.WHITE, border=ft.Border.all(1, BORDER), border_radius=12, padding=14, content=ft.Text(self._t("no_smart_matches"), color=TEXT_MUTED))]
            )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    quick_strip,
                    stats_strip,
                    trust_score_card(self.user, self.lang),
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=16,
                        padding=14,
                        content=ft.Column(
                            [
                                ft.Row([ft.Text(self._t("profile_completion"), weight=ft.FontWeight.BOLD, expand=True), ft.Text(f"{round(pct * 100)}%", weight=ft.FontWeight.BOLD, color=PRIMARY)]),
                                ft.ProgressBar(value=pct, color=PRIMARY),
                                ft.TextButton(self._t("complete_profile"), on_click=lambda _: self._go(10)),
                            ],
                            spacing=6,
                        ),
                    ),
                    section_header(self._t("smart_matches")),
                    *smart_controls,
                    section_header(self._t("recommended_jobs"), self._t("view_all"), lambda _: self._go(1)),
                    *( [self._job_card(j) for j in jobs[:4]] if jobs else [ft.Text(self._t("no_jobs_yet"), color=TEXT_MUTED)] ),
                ],
            )
        elif idx == 1:
            search_field = ft.TextField(value=self.search_query, hint_text=self._t("search_placeholder"), prefix_icon=ft.Icons.SEARCH, border=ft.InputBorder.OUTLINE, expand=True, dense=True)

            def do_search(_=None) -> None:
                self.search_query = (search_field.value or "").strip()
                self.refresh()

            def pick_chip(role: str) -> None:
                self.role_chip_filter = role
                self.render_body()

            search_field.on_submit = do_search
            jobs = self.data.get("jobs") or []
            if self.role_chip_filter == "Nearby ≤ 5 km":
                jobs = [j for j in jobs if j.get("isNearby")]
            elif self.role_chip_filter != "All":
                jobs = [j for j in jobs if j["role"] == self.role_chip_filter or j["workType"] == self.role_chip_filter]

            chip_options = ["All", "Nearby ≤ 5 km", "Electrician", "Plumber", "Carpenter", "Painter", "Daily Wage"]
            filter_chips = ft.Row(
                scroll=ft.ScrollMode.AUTO,
                spacing=6,
                controls=[
                    ft.Chip(
                        label=ft.Text(c, size=12),
                        selected=self.role_chip_filter == c,
                        on_select=lambda _, opt=c: pick_chip(opt),
                    )
                    for c in chip_options
                ],
            )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    ft.Text(self._t("find_jobs"), size=20, weight=ft.FontWeight.W_800),
                    ft.Row([search_field, ft.FilledButton(self._t("search"), on_click=do_search)]),
                    filter_chips,
                    *( [self._job_card(j) for j in jobs] if jobs else [ft.Text(self._t("no_jobs_match"), color=TEXT_MUTED)] ),
                ],
            )
        elif idx == 2:
            apps = self.data.get("applications") or []
            booking_cards = []
            for a in apps:
                att = a.get("attendance") or {}
                pay = a.get("payment") or {}
                is_conf = a["status"] == "accepted"
                items: list[ft.Control] = [
                    ft.Row(
                        [
                            ft.Text(a["jobTitle"], weight=ft.FontWeight.W_800, size=15, expand=True),
                            status_chip("confirmed" if is_conf else a["status"]),
                        ]
                    ),
                    ft.Text(
                        f"{a['managerName']} · {a.get('jobLocation') or a.get('jobCity') or ''}"
                        + (f" · {a.get('wageDisplay')}" if a.get("wageDisplay") else ""),
                        size=12,
                        color=TEXT_MUTED,
                    ),
                ]
                if not is_conf:
                    items.append(
                        ft.Text(
                            "Contact, masked calling & OTP/QR attendance unlock once employer confirms."
                            if a["status"] == "pending"
                            else "Booking was declined by the employer.",
                            size=12,
                            color=TEXT_MUTED,
                        )
                    )
                else:
                    items.append(
                        ft.Container(
                            bgcolor=SURFACE,
                            border=ft.Border.all(1, BORDER),
                            border_radius=10,
                            padding=10,
                            content=ft.Column(
                                [
                                    ft.Text(f"Masked Relay: {a.get('maskedNumber') or ''} (Ext. {a.get('callSessionCode') or ''})", size=12, weight=ft.FontWeight.BOLD, color=SECONDARY),
                                    ft.Row(
                                        [
                                            ft.FilledButton("Masked Call", icon=ft.Icons.PHONE, on_click=lambda _, app=a: self._masked_call(app)),
                                            ft.OutlinedButton("Chat", icon=ft.Icons.CHAT, on_click=lambda _, app=a: self._message_manager(app["managerEmail"], app["managerName"])),
                                        ],
                                        wrap=True,
                                    ),
                                ],
                                spacing=6,
                            ),
                        )
                    )
                    if att.get("status") in ("checked_in", "checked_out"):
                        items.append(
                            ft.Text(
                                f"Attendance: {att['status'].replace('_', ' ').upper()} via {(att.get('method') or 'otp').upper()}",
                                size=12,
                                color=SUCCESS,
                                weight=ft.FontWeight.BOLD,
                            )
                        )
                    else:
                        code_f = ft.TextField(hint_text="6-digit OTP or QR token (WC-ATT:...)", dense=True, border=ft.InputBorder.OUTLINE, expand=True)

                        def verify_cb(method_name: str, app_id: int, field: ft.TextField) -> None:
                            val = (field.value or "").strip()
                            if not val:
                                show_toast(self.page, "Enter OTP or QR token", "error")
                                return
                            try:
                                res = self.api.verify_attendance(app_id, self.user["email"], method_name, val)
                                show_toast(self.page, res.get("message", "Checked in!"), "success")
                                self.refresh()
                            except Exception as exc:
                                show_toast(self.page, str(exc), "error")

                        items.append(
                            ft.Column(
                                [
                                    code_f,
                                    ft.Row(
                                        [
                                            ft.FilledButton("Verify OTP", on_click=lambda _, aid=int(a["id"]), f=code_f: verify_cb("otp", aid, f)),
                                            ft.OutlinedButton("Verify QR", icon=ft.Icons.QR_CODE_SCANNER, on_click=lambda _, aid=int(a["id"]), f=code_f: verify_cb("qr", aid, f)),
                                        ],
                                        wrap=True,
                                    ),
                                ],
                                spacing=6,
                            )
                        )

                    if pay.get("status") == "paid":
                        items.append(
                            ft.Text(
                                f"PAID {format_money(pay.get('amount'))} on {pay.get('paymentDate')} (#PAY-{pay.get('id')})",
                                size=12,
                                color=SUCCESS,
                                weight=ft.FontWeight.W_800,
                            )
                        )
                    else:
                        items.append(ft.Text("Payment: Pending", size=12, color=WARNING, weight=ft.FontWeight.W_600))

                booking_cards.append(
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=14,
                        content=ft.Column(items, spacing=8),
                    )
                )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[
                    ft.Text("My Bookings & Attendance", size=20, weight=ft.FontWeight.W_800),
                    *(booking_cards or [ft.Text(self._t("no_applications"), color=TEXT_MUTED)]),
                ],
            )
        elif idx == 3:
            saved = self.data.get("savedJobs") or []
            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[
                    ft.Text(self._t("saved_jobs"), size=20, weight=ft.FontWeight.W_800),
                    *( [self._job_card(j) for j in saved] if saved else [ft.Text(self._t("no_saved_jobs"), color=TEXT_MUTED)] ),
                ],
            )
        elif idx == 4:
            offers = self.data.get("offers") or []

            def respond_offer(oid: int, status: str) -> None:
                try:
                    res = self.api.respond_offer(oid, status)
                    show_toast(self.page, res.get("message", f"Offer {status}"), "success" if status == "accepted" else "info")
                    self.refresh()
                except Exception as exc:
                    show_toast(self.page, str(exc), "error")

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=10,
                controls=[
                    ft.Text(self._t("job_offers"), size=20, weight=ft.FontWeight.W_800),
                    *(
                        [
                            ft.Container(
                                bgcolor=ft.Colors.WHITE,
                                border=ft.Border.all(1, BORDER),
                                border_radius=14,
                                padding=14,
                                content=ft.Column(
                                    [
                                        ft.Row([ft.Text(o["jobTitle"], size=16, weight=ft.FontWeight.BOLD, expand=True), status_chip(o["status"])]),
                                        ft.Text(f"From {o['managerName']}", color=TEXT_MUTED),
                                        *(
                                            [
                                                ft.Row(
                                                    [
                                                        ft.FilledButton(self._t("accept"), bgcolor=SUCCESS, on_click=lambda _, oid=o["id"]: respond_offer(oid, "accepted")),
                                                        ft.OutlinedButton(self._t("reject"), on_click=lambda _, oid=o["id"]: respond_offer(oid, "rejected")),
                                                    ]
                                                )
                                            ]
                                            if o["status"] == "pending"
                                            else []
                                        ),
                                    ],
                                    spacing=8,
                                ),
                            )
                            for o in offers
                        ]
                        if offers
                        else [ft.Text(self._t("no_offers"), color=TEXT_MUTED)]
                    ),
                ],
            )
        elif idx == 5:
            self.body_host.content = build_payments_view(
                self.data.get("payments") or [],
                self.data.get("paymentSummary") or {},
                is_manager=False,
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
            qs = SKILL_QUESTIONS.get(self.skill_role, SKILL_QUESTIONS["Electrician"])

            def pick_role(r: str) -> None:
                self.skill_role = r
                self.skill_answers.clear()
                self.render_body()

            def submit_test(_: ft.ControlEvent) -> None:
                ans = [self.skill_answers.get(i) for i in range(len(qs))]
                try:
                    res = self.api.submit_skill_test(self.user["email"], self.skill_role, ans)
                    passed = bool(res.get("passed"))
                    show_toast(self.page, res.get("message", ""), "success" if passed else "error")
                    self.refresh()
                except Exception as exc:
                    show_toast(self.page, str(exc), "error")

            q_cards = []
            for qi, q in enumerate(qs):
                def on_radio(e: ft.ControlEvent, idx_q: int = qi) -> None:
                    self.skill_answers[idx_q] = int(e.control.value) if e.control.value is not None else None

                q_cards.append(
                    ft.Container(
                        bgcolor=ft.Colors.WHITE,
                        border=ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=14,
                        content=ft.Column(
                            [
                                ft.Text(f"{qi + 1}. {q['q']}", weight=ft.FontWeight.BOLD),
                                ft.RadioGroup(
                                    value=str(self.skill_answers[qi]) if self.skill_answers.get(qi) is not None else None,
                                    on_change=on_radio,
                                    content=ft.Column([ft.Radio(value=str(oi), label=opt) for oi, opt in enumerate(q["options"])]),
                                ),
                            ],
                            spacing=6,
                        ),
                    )
                )

            self.body_host.content = ft.ListView(
                padding=16,
                spacing=12,
                controls=[
                    ft.Text(self._t("skill_cert_test"), size=20, weight=ft.FontWeight.W_800),
                    ft.Row(
                        [
                            ft.FilledButton(r, on_click=lambda _, role=r: pick_role(role))
                            if r == self.skill_role
                            else ft.OutlinedButton(r, on_click=lambda _, role=r: pick_role(role))
                            for r in SKILL_QUESTIONS.keys()
                        ],
                        wrap=True,
                    ),
                    ft.Text(f"{self.skill_role} {self._t('skill_sub')}", size=12, color=TEXT_MUTED),
                    *q_cards,
                    ft.FilledButton(self._t("submit_test"), icon=ft.Icons.CHECK, on_click=submit_test),
                ],
            )
        elif idx == 8:
            self.body_host.content = build_wage_estimator_view(self.lang)
        elif idx == 9:
            def on_ref_updated(u: Dict[str, Any]) -> None:
                self.user = u
                self.on_user_updated(u)
                self.render_body()

            self.body_host.content = build_referral_view(self.page, self.api, self.user, on_ref_updated, self.lang)
        else:
            name_f = ft.TextField(label=self._t("lbl_fullname").replace(" *", ""), value=self.user.get("name", ""), border=ft.InputBorder.OUTLINE)
            mobile_f = ft.TextField(label=self._t("lbl_mobile").replace(" *", ""), value=self.user.get("mobile", ""), border=ft.InputBorder.OUTLINE)
            email_f = ft.TextField(label=self._t("lbl_email_ro"), value=self.user.get("email", ""), read_only=True, border=ft.InputBorder.OUTLINE)
            roles_f = ft.TextField(label=self._t("lbl_jobroles_csv"), value=", ".join(self.user.get("jobRoles") or []), border=ft.InputBorder.OUTLINE)
            wt_dd = ft.Dropdown(label=self._t("lbl_worktype").replace(" *", ""), value=self.user.get("workType") if self.user.get("workType") in WORK_TYPES else WORK_TYPES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(w) for w in WORK_TYPES])
            exp_dd = ft.Dropdown(label=self._t("lbl_experience").replace(" *", ""), value=self.user.get("experience") if self.user.get("experience") in EXPERIENCES else EXPERIENCES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(e) for e in EXPERIENCES])
            state_f = ft.TextField(label=self._t("lbl_state").replace(" *", ""), value=self.user.get("state", ""), border=ft.InputBorder.OUTLINE)
            dist_f = ft.TextField(label=self._t("lbl_district").replace(" *", ""), value=self.user.get("district", ""), border=ft.InputBorder.OUTLINE)
            city_f = ft.TextField(label=self._t("lbl_city").replace(" *", ""), value=self.user.get("city", ""), border=ft.InputBorder.OUTLINE)
            edu_f = ft.TextField(label=self._t("lbl_education").replace(" (Optional)", ""), value=self.user.get("education", ""), border=ft.InputBorder.OUTLINE)
            lat_f = ft.TextField(label="Latitude (for 5 km alerts)", value=str(self.user.get("latitude") or ""), border=ft.InputBorder.OUTLINE)
            lng_f = ft.TextField(label="Longitude (for 5 km alerts)", value=str(self.user.get("longitude") or ""), border=ft.InputBorder.OUTLINE)

            def save_profile(_: ft.ControlEvent) -> None:
                roles = [r.strip() for r in (roles_f.value or "").split(",") if r.strip()]
                payload: Dict[str, Any] = {
                    "name": (name_f.value or "").strip(),
                    "mobile": (mobile_f.value or "").strip(),
                    "jobRoles": roles,
                    "workType": wt_dd.value,
                    "experience": exp_dd.value,
                    "state": (state_f.value or "").strip(),
                    "district": (dist_f.value or "").strip(),
                    "city": (city_f.value or "").strip(),
                    "education": (edu_f.value or "").strip(),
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
                    self.api.update_user(self.user["email"], {"profession": "manager"})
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
                                roles_f,
                                wt_dd,
                                exp_dd,
                                state_f,
                                dist_f,
                                city_f,
                                edu_f,
                                lat_f,
                                lng_f,
                                ft.FilledButton(self._t("save_profile"), icon=ft.Icons.SAVE, on_click=save_profile, width=float("inf")),
                                ft.OutlinedButton(self._t("switch_to_manager"), icon=ft.Icons.SWAP_HORIZ, on_click=switch_role, width=float("inf")),
                            ],
                            spacing=12,
                        ),
                    ),
                ],
            )
        self.page.update()
