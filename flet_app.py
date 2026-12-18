#!/usr/bin/env python3
"""
WorkConnect Flutter UI powered by Python Flet (zero Dart) with Mobile App Layout.
Language selection persists across all pages (Home, Worker/Manager Sign Up, Login,
Forgot Password, Worker Portal, Manager Portal) until changed by the user.
"""

from __future__ import annotations

import argparse
from typing import Any, Dict, Optional

import flet as ft

from backend.db_service import JOB_ROLES, LOCATIONS
from flet_ui.api_client import WorkConnectApi
from flet_ui.components import (
    BORDER,
    EXPERIENCES,
    PRIMARY,
    SECONDARY,
    SURFACE,
    TEXT_MAIN,
    TEXT_MUTED,
    TIMINGS,
    WORK_TYPES,
    app_frame,
    language_menu,
    show_toast,
)
from flet_ui.i18n import load_saved_lang, save_saved_lang, tr
from flet_ui.manager_portal import ManagerPortal
from flet_ui.worker_portal import WorkerPortal


def main(page: ft.Page) -> None:
    page.title = "WorkConnect — Connect. Work. Succeed."
    page.bgcolor = SURFACE
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed=PRIMARY)
    page.theme_mode = ft.ThemeMode.LIGHT
    if hasattr(page, "window") and page.window is not None:
        page.window.width = 430
        page.window.height = 860
        page.window.min_width = 360
        page.window.min_height = 640

    api = WorkConnectApi()
    api.ensure_server_running()
    state: Dict[str, Any] = {
        "user": None,
        "lang": load_saved_lang(),
        "screen": "home",  # home | worker_reg | manager_reg | login | forgot | dashboard
        "prefill_login_id": "",
        "otp_sent": False,
        "demo_otp": None,
        "forgot_email": "",
    }

    def set_lang(lang: str) -> None:
        state["lang"] = lang
        save_saved_lang(lang)
        try:
            api.set_prefs(lang)
        except Exception:
            pass
        render()

    def logout() -> None:
        state["user"] = None
        state["screen"] = "home"
        render()

    def on_user_updated(u: Dict[str, Any]) -> None:
        state["user"] = u

    def go_screen(name: str) -> None:
        state["screen"] = name
        if name == "forgot":
            state["otp_sent"] = False
            state["demo_otp"] = None
        render()

    def render_home() -> None:
        """Show Welcome + Logo, Worker & Manager Register buttons, and Login button below."""
        lang = state["lang"]
        page.appbar = ft.AppBar(
            title=ft.Row([ft.Icon(ft.Icons.BOLT, color=PRIMARY), ft.Text("WorkConnect", weight=ft.FontWeight.W_900)], spacing=6),
            bgcolor=ft.Colors.WHITE,
            actions=[language_menu(lang, set_lang)],
        )
        page.drawer = None
        page.navigation_bar = None
        page.floating_action_button = None

        def role_button(icon: str, title: str, subtitle: str, target: str, accent: str) -> ft.Container:
            return ft.Container(
                expand=True,
                bgcolor=SURFACE,
                border=ft.Border.all(1.5, BORDER),
                border_radius=16,
                padding=ft.Padding.symmetric(horizontal=12, vertical=22),
                on_click=lambda _: go_screen(target),
                content=ft.Column(
                    [
                        ft.Container(
                            width=52,
                            height=52,
                            border_radius=16,
                            bgcolor=ft.Colors.with_opacity(0.14, accent),
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, size=28, color=accent),
                        ),
                        ft.Text(title, size=16, weight=ft.FontWeight.W_800, color=TEXT_MAIN),
                        ft.Text(subtitle, size=11, color=TEXT_MUTED, text_align=ft.TextAlign.CENTER),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
            )

        register_card = ft.Container(
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, BORDER),
            border_radius=18,
            padding=20,
            content=ft.Column(
                [
                    ft.Text(tr(lang, "register"), size=22, weight=ft.FontWeight.W_900, color=TEXT_MAIN),
                    ft.Text(tr(lang, "choose_role"), size=13, color=TEXT_MUTED),
                    ft.Row(
                        [
                            role_button(ft.Icons.ENGINEERING, tr(lang, "worker"), tr(lang, "worker_sub"), "worker_reg", PRIMARY),
                            role_button(ft.Icons.BUSINESS_CENTER, tr(lang, "manager"), tr(lang, "manager_sub"), "manager_reg", SECONDARY),
                        ],
                        spacing=12,
                    ),
                ],
                spacing=12,
            ),
        )

        login_prompt_card = ft.Container(
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1.5, PRIMARY),
            border_radius=18,
            padding=20,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.LOGIN, color=PRIMARY),
                            ft.Text(tr(lang, "already_acc"), size=17, weight=ft.FontWeight.W_800, color=TEXT_MAIN),
                        ],
                        spacing=8,
                    ),
                    ft.Text(tr(lang, "sign_in_sub"), size=12, color=TEXT_MUTED),
                    ft.FilledButton(
                        tr(lang, "login"),
                        icon=ft.Icons.ARROW_FORWARD,
                        on_click=lambda _: go_screen("login"),
                        width=float("inf"),
                    ),
                ],
                spacing=10,
            ),
        )

        welcome_card = ft.Container(
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, BORDER),
            border_radius=18,
            padding=ft.Padding.symmetric(horizontal=18, vertical=20),
            content=ft.Row(
                [
                    ft.Container(
                        width=62,
                        height=62,
                        border_radius=18,
                        bgcolor=PRIMARY,
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.BOLT, size=34, color=ft.Colors.WHITE),
                    ),
                    ft.Column(
                        [
                            ft.Container(
                                bgcolor=ft.Colors.with_opacity(0.14, PRIMARY),
                                border_radius=12,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=3),
                                content=ft.Text(tr(lang, "hero_badge"), size=10, weight=ft.FontWeight.BOLD, color=SECONDARY),
                            ),
                            ft.Text(tr(lang, "welcome_to"), size=19, weight=ft.FontWeight.W_900, color=TEXT_MAIN),
                            ft.Text(tr(lang, "tagline"), size=12, weight=ft.FontWeight.W_600, color=TEXT_MUTED),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                ],
                spacing=14,
            ),
        )

        page.controls = [
            app_frame(
                ft.ListView(
                    expand=True,
                    padding=16,
                    spacing=14,
                    controls=[
                        welcome_card,
                        register_card,
                        login_prompt_card,
                    ],
                )
            )
        ]
        page.update()

    def render_auth_page() -> None:
        lang = state["lang"]
        scr = state["screen"]
        back_target = "login" if scr == "forgot" else "home"
        title_map = {
            "worker_reg": tr(lang, "worker_signup"),
            "manager_reg": tr(lang, "manager_signup"),
            "login": tr(lang, "login"),
            "forgot": tr(lang, "forgot_h"),
        }

        page.appbar = ft.AppBar(
            leading=ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: go_screen(back_target)),
            title=ft.Text(title_map.get(scr, "WorkConnect"), weight=ft.FontWeight.W_900),
            bgcolor=ft.Colors.WHITE,
            actions=[language_menu(lang, set_lang)],
        )
        page.drawer = None
        page.navigation_bar = None
        page.floating_action_button = None

        card_controls: list[ft.Control] = []
        if scr == "login":
            id_f = ft.TextField(
                label=tr(lang, "lbl_email_phone"),
                value=state.get("prefill_login_id", ""),
                prefix_icon=ft.Icons.PERSON_OUTLINE,
                border=ft.InputBorder.OUTLINE,
            )
            pw_f = ft.TextField(
                label=tr(lang, "lbl_password"),
                prefix_icon=ft.Icons.LOCK_OUTLINE,
                password=True,
                can_reveal_password=True,
                border=ft.InputBorder.OUTLINE,
            )

            def do_login(_=None) -> None:
                try:
                    res = api.login((id_f.value or "").strip(), pw_f.value or "")
                    state["user"] = res["user"]
                    state["screen"] = "dashboard"
                    show_toast(page, "Login successful!", "success")
                    render()
                except Exception as exc:
                    show_toast(page, str(exc), "error")

            pw_f.on_submit = do_login
            card_controls = [
                ft.Row([ft.Icon(ft.Icons.LOGIN, color=PRIMARY), ft.Text(tr(lang, "login"), size=22, weight=ft.FontWeight.W_900)], spacing=8),
                ft.Text(tr(lang, "login_sub"), size=12, color=TEXT_MUTED),
                id_f,
                pw_f,
                ft.Row([ft.TextButton(tr(lang, "forgot"), on_click=lambda _: go_screen("forgot"))], alignment=ft.MainAxisAlignment.END),
                ft.FilledButton(tr(lang, "login"), icon=ft.Icons.ARROW_FORWARD, on_click=do_login, width=float("inf")),
                ft.TextButton(tr(lang, "no_acc_register"), on_click=lambda _: go_screen("home")),
            ]
        elif scr in ("worker_reg", "manager_reg"):
            is_worker = scr == "worker_reg"
            name_f = ft.TextField(label=tr(lang, "lbl_fullname"), prefix_icon=ft.Icons.PERSON_OUTLINE, border=ft.InputBorder.OUTLINE)
            mob_f = ft.TextField(label=tr(lang, "lbl_mobile"), prefix_icon=ft.Icons.PHONE_OUTLINED, keyboard_type=ft.KeyboardType.PHONE, border=ft.InputBorder.OUTLINE)
            email_f = ft.TextField(label=tr(lang, "lbl_email"), prefix_icon=ft.Icons.EMAIL_OUTLINED, border=ft.InputBorder.OUTLINE)
            pw_f = ft.TextField(label=tr(lang, "lbl_password_min"), prefix_icon=ft.Icons.LOCK_OUTLINE, password=True, can_reveal_password=True, border=ft.InputBorder.OUTLINE)

            role_dd = ft.Dropdown(label=tr(lang, "lbl_jobrole"), value=JOB_ROLES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(r) for r in JOB_ROLES])
            wt_dd = ft.Dropdown(label=tr(lang, "lbl_worktype"), value=WORK_TYPES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(w) for w in WORK_TYPES])
            exp_dd = ft.Dropdown(label=tr(lang, "lbl_experience"), value=EXPERIENCES[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(e) for e in EXPERIENCES])
            timing_dd = ft.Dropdown(label=tr(lang, "lbl_timing"), value=TIMINGS[0], border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(t) for t in TIMINGS])

            state_dd = ft.Dropdown(label=tr(lang, "lbl_state"), border=ft.InputBorder.OUTLINE, options=[ft.dropdown.Option(s) for s in LOCATIONS.keys()])
            dist_dd = ft.Dropdown(label=tr(lang, "lbl_district"), border=ft.InputBorder.OUTLINE, options=[])
            city_dd = ft.Dropdown(label=tr(lang, "lbl_city"), border=ft.InputBorder.OUTLINE, options=[])

            def on_state_select(e: ft.ControlEvent) -> None:
                st = e.control.value
                dist_dd.options = [ft.dropdown.Option(d) for d in LOCATIONS.get(st, {}).keys()]
                dist_dd.value = None
                city_dd.options = []
                city_dd.value = None
                page.update()

            def on_dist_select(e: ft.ControlEvent) -> None:
                st = state_dd.value
                dt = e.control.value
                city_dd.options = [ft.dropdown.Option(c) for c in LOCATIONS.get(st or "", {}).get(dt or "", [])]
                city_dd.value = None
                page.update()

            state_dd.on_select = on_state_select
            dist_dd.on_select = on_dist_select

            def register(_: ft.ControlEvent) -> None:
                email_val = (email_f.value or "").strip()
                payload: Dict[str, Any] = {
                    "profession": "worker" if is_worker else "manager",
                    "name": (name_f.value or "").strip(),
                    "mobile": (mob_f.value or "").strip(),
                    "email": email_val,
                    "password": pw_f.value or "",
                    "state": state_dd.value or "",
                    "district": dist_dd.value or "",
                }
                if is_worker:
                    payload.update({"jobRole": role_dd.value, "workType": wt_dd.value, "experience": exp_dd.value, "timing": timing_dd.value})
                else:
                    payload["city"] = city_dd.value or ""
                try:
                    res = api.register(payload)
                    state["prefill_login_id"] = email_val
                    show_toast(page, res.get("message", "Account created! Please login."), "success")
                    go_screen("login")
                except Exception as exc:
                    show_toast(page, str(exc), "error")

            card_controls = [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.ENGINEERING if is_worker else ft.Icons.BUSINESS_CENTER, color=PRIMARY if is_worker else SECONDARY),
                        ft.Text(tr(lang, "worker_signup") if is_worker else tr(lang, "manager_signup"), size=22, weight=ft.FontWeight.W_900),
                    ],
                    spacing=8,
                ),
                ft.Text(tr(lang, "wr_sub") if is_worker else tr(lang, "mr_sub"), size=12, color=TEXT_MUTED),
                name_f,
                mob_f,
                email_f,
                pw_f,
                *([role_dd, wt_dd, exp_dd, timing_dd] if is_worker else []),
                state_dd,
                dist_dd,
                *([city_dd] if not is_worker else []),
                ft.FilledButton(
                    tr(lang, "btn_create_worker") if is_worker else tr(lang, "btn_create_manager"),
                    icon=ft.Icons.PERSON_ADD,
                    on_click=register,
                    width=float("inf"),
                ),
                ft.TextButton(tr(lang, "have_acc_login"), on_click=lambda _: go_screen("login")),
            ]
        elif scr == "forgot":
            email_f = ft.TextField(label=tr(lang, "lbl_reg_email"), prefix_icon=ft.Icons.EMAIL_OUTLINED, value=state["forgot_email"], border=ft.InputBorder.OUTLINE)
            otp_f = ft.TextField(label=tr(lang, "lbl_otp"), prefix_icon=ft.Icons.PIN, max_length=6, border=ft.InputBorder.OUTLINE)
            new_pw_f = ft.TextField(label=tr(lang, "lbl_newpass"), prefix_icon=ft.Icons.LOCK_RESET, password=True, can_reveal_password=True, border=ft.InputBorder.OUTLINE)

            def send_otp(_: ft.ControlEvent) -> None:
                em = (email_f.value or "").strip()
                try:
                    res = api.send_forgot_otp(em)
                    state["otp_sent"] = True
                    state["forgot_email"] = res["email"]
                    state["demo_otp"] = res.get("demoOtp")
                    show_toast(page, res.get("message", "OTP sent!"), "success")
                    render()
                except Exception as exc:
                    show_toast(page, str(exc), "error")

            def reset_pw(_: ft.ControlEvent) -> None:
                try:
                    res = api.reset_password(state["forgot_email"], (otp_f.value or "").strip(), new_pw_f.value or "")
                    state["otp_sent"] = False
                    state["demo_otp"] = None
                    state["prefill_login_id"] = state["forgot_email"]
                    show_toast(page, res.get("message", "Password reset successful!"), "success")
                    go_screen("login")
                except Exception as exc:
                    show_toast(page, str(exc), "error")

            card_controls = [
                ft.Text(tr(lang, "forgot_h"), size=22, weight=ft.FontWeight.W_800),
                ft.Text(tr(lang, "forgot_sub"), color=TEXT_MUTED),
            ]
            if not state["otp_sent"]:
                card_controls.extend([email_f, ft.FilledButton(tr(lang, "btn_send_otp"), on_click=send_otp, width=float("inf"))])
            else:
                if state["demo_otp"]:
                    card_controls.append(
                        ft.Container(
                            bgcolor=SURFACE,
                            border=ft.Border.all(1, BORDER),
                            border_radius=10,
                            padding=12,
                            content=ft.Text(f"Demo Email Inbox OTP: {state['demo_otp']} (valid 5 min)", weight=ft.FontWeight.BOLD, color=SECONDARY),
                        )
                    )
                card_controls.extend(
                    [
                        otp_f,
                        new_pw_f,
                        ft.FilledButton(tr(lang, "btn_reset"), on_click=reset_pw, width=float("inf")),
                        ft.TextButton(tr(lang, "btn_resend_otp"), on_click=send_otp),
                    ]
                )
            card_controls.append(ft.TextButton(tr(lang, "back_login"), on_click=lambda _: go_screen("login")))

        page.controls = [
            app_frame(
                ft.ListView(
                    expand=True,
                    padding=16,
                    controls=[
                        ft.Container(
                            bgcolor=ft.Colors.WHITE,
                            border=ft.Border.all(1.5, PRIMARY if scr == "login" else BORDER),
                            border_radius=18,
                            padding=20,
                            content=ft.Column(card_controls, spacing=12),
                        )
                    ],
                )
            )
        ]
        page.update()

    def render() -> None:
        user: Optional[Dict[str, Any]] = state.get("user")
        if user is not None and state["screen"] == "dashboard":
            if user.get("profession") == "manager":
                ManagerPortal(page, api, user, state["lang"], set_lang, on_user_updated, logout).render()
            else:
                WorkerPortal(page, api, user, state["lang"], set_lang, on_user_updated, logout).render()
        elif state["screen"] == "home":
            render_home()
        else:
            render_auth_page()

    render()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="WorkConnect Flet (Python Flutter) App")
    parser.add_argument("--web", action="store_true", help="Launch Flutter UI in web browser mode")
    parser.add_argument("--port", type=int, default=8550, help="Port when running in --web mode")
    args = parser.parse_args()

    if args.web:
        ft.run(main, view=ft.AppView.WEB_BROWSER, port=args.port)
    else:
        ft.run(main)
