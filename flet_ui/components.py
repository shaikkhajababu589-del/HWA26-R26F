"""Shared constants and reusable localized Flet (Flutter App Layout) widgets for WorkConnect."""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional

import flet as ft

from backend.db_service import (
    CITY_MULTIPLIER,
    CONFIG,
    JOB_ROLES,
    LOCATIONS,
    op_wage_estimate,
)
from flet_ui.i18n import tr

PRIMARY = CONFIG["theme"]["primary"]
SECONDARY = CONFIG["theme"]["secondary"]
SURFACE = CONFIG["theme"]["surface"]
BACKGROUND = CONFIG["theme"]["background"]
TEXT_MAIN = "#1F2937"
TEXT_MUTED = "#6B7280"
SUCCESS = "#10B981"
WARNING = "#F59E0B"
DANGER = "#EF4444"
BORDER = "#FED7AA"

WORK_TYPES = ["Full Time", "Part Time", "Contract", "Daily Wage"]
EXPERIENCES = ["Fresher", "1-2 Years", "3-5 Years", "5+ Years"]
TIMINGS = ["Day Shift (9 AM - 6 PM)", "Morning (6 AM - 2 PM)", "Evening (2 PM - 10 PM)", "Night Shift", "Flexible"]
EDUCATIONS = ["Any", "10th Pass", "12th Pass", "ITI / Diploma", "Graduate"]

ALL_WAGE_CITIES: List[str] = list(
    dict.fromkeys(
        list(CITY_MULTIPLIER.keys())
        + [city for dists in LOCATIONS.values() for cities in dists.values() for city in cities]
    )
)


def show_toast(page: ft.Page, message: str, kind: str = "info") -> None:
    bgcolor = SUCCESS if kind == "success" else DANGER if kind == "error" else TEXT_MAIN
    page.show_dialog(ft.SnackBar(content=ft.Text(message, color=ft.Colors.WHITE), bgcolor=bgcolor))


def show_app_sheet(page: ft.Page, title: str, controls: List[ft.Control]) -> None:
    """Open a Flutter Material 3 BottomSheet with a drag handle and close action."""
    sheet = ft.BottomSheet(
        show_drag_handle=True,
        scrollable=True,
        bgcolor=ft.Colors.WHITE,
        content=ft.Container(
            padding=ft.Padding.only(left=20, top=4, right=20, bottom=24),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(title, size=18, weight=ft.FontWeight.W_800, expand=True),
                            ft.IconButton(ft.Icons.CLOSE, on_click=lambda _: page.pop_dialog()),
                        ]
                    ),
                    ft.Divider(height=12),
                    *controls,
                ],
                tight=True,
                spacing=10,
            ),
        ),
    )
    page.show_dialog(sheet)


def app_frame(content: ft.Control, max_width: int = 480) -> ft.Container:
    """Center app content inside a mobile-first Flutter app viewport on wider screens."""
    return ft.Container(
        expand=True,
        alignment=ft.Alignment.TOP_CENTER,
        content=ft.Container(
            width=max_width,
            expand=True,
            content=content,
        ),
    )


def quick_action_pill(icon: str, label: str, on_tap: Callable[[Any], None], color: str = PRIMARY) -> ft.Container:
    return ft.Container(
        width=84,
        padding=ft.Padding.symmetric(horizontal=6, vertical=10),
        border_radius=16,
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, BORDER),
        on_click=on_tap,
        content=ft.Column(
            [
                ft.Container(
                    width=38,
                    height=38,
                    border_radius=12,
                    bgcolor=ft.Colors.with_opacity(0.14, color),
                    alignment=ft.Alignment.CENTER,
                    content=ft.Icon(icon, size=20, color=color),
                ),
                ft.Text(label, size=11, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=6,
            tight=True,
        ),
    )


def section_header(title: str, action_label: Optional[str] = None, on_action: Optional[Callable[[Any], None]] = None) -> ft.Row:
    controls: List[ft.Control] = [ft.Text(title, size=17, weight=ft.FontWeight.W_800, color=TEXT_MAIN, expand=True)]
    if action_label and on_action:
        controls.append(ft.TextButton(action_label, on_click=on_action))
    return ft.Row(controls, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)


def time_ago(ts_ms: int) -> str:
    diff = int(time.time() * 1000) - ts_ms
    if diff < 60_000:
        return "just now"
    if diff < 3_600_000:
        return f"{diff // 60_000}m ago"
    if diff < 86_400_000:
        return f"{diff // 3_600_000}h ago"
    return f"{diff // 86_400_000}d ago"


def language_menu(lang: str, on_change: Callable[[str], None]) -> ft.PopupMenuButton:
    lbl = "తె" if lang == "te" else "हि" if lang == "hi" else "EN"
    return ft.PopupMenuButton(
        tooltip="Language",
        content=ft.Container(
            padding=ft.Padding.symmetric(horizontal=8, vertical=4),
            border_radius=12,
            bgcolor=SURFACE,
            border=ft.Border.all(1, BORDER),
            content=ft.Row(
                [ft.Icon(ft.Icons.LANGUAGE, size=16, color=SECONDARY), ft.Text(lbl, size=12, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)],
                spacing=4,
                tight=True,
            ),
        ),
        items=[
            ft.PopupMenuItem(content=ft.Text("English (EN)"), on_click=lambda _: on_change("en")),
            ft.PopupMenuItem(content=ft.Text("తెలుగు (TE)"), on_click=lambda _: on_change("te")),
            ft.PopupMenuItem(content=ft.Text("हिन्दी (HI)"), on_click=lambda _: on_change("hi")),
        ],
    )


def stat_card(label: str, value: Any, icon: str, color: str = PRIMARY, width: int = 136) -> ft.Container:
    return ft.Container(
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, BORDER),
        border_radius=16,
        padding=12,
        width=width,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            width=28,
                            height=28,
                            border_radius=8,
                            bgcolor=ft.Colors.with_opacity(0.14, color),
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, size=16, color=color),
                        ),
                        ft.Text(str(value), size=20, weight=ft.FontWeight.W_900, color=color),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Text(label, size=11, color=TEXT_MUTED, weight=ft.FontWeight.W_600, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            ],
            spacing=6,
        ),
    )


def status_chip(status: str) -> ft.Container:
    low = (status or "").lower()
    col = SUCCESS if low in ("accepted", "confirmed", "active", "paid", "checked_in", "checked_out") else DANGER if low in ("rejected", "declined") else WARNING
    label = low.replace("_", " ").upper()
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border_radius=20,
        bgcolor=ft.Colors.with_opacity(0.14, col),
        content=ft.Text(label, size=10, weight=ft.FontWeight.BOLD, color=col),
    )


def format_money(amount: Any) -> str:
    try:
        n = float(amount or 0)
    except (ValueError, TypeError):
        return "₹0"
    return f"₹{int(n)}" if n == int(n) else f"₹{n:.2f}"


def build_payments_view(
    payments: List[Dict[str, Any]],
    summary: Dict[str, Any],
    is_manager: bool = False,
    on_mark_paid: Optional[Callable[[int], None]] = None,
) -> ft.Control:
    stats = ft.Row(
        scroll=ft.ScrollMode.AUTO,
        spacing=10,
        controls=[
            stat_card("Total Paid", format_money(summary.get("totalPaid", 0)), ft.Icons.CHECK_CIRCLE, SUCCESS),  # type: ignore[arg-type]
            stat_card("Pending", format_money(summary.get("totalPending", 0)), ft.Icons.HOURGLASS_TOP, WARNING),  # type: ignore[arg-type]
            stat_card("Paid Receipts", int(summary.get("paidCount", 0)), ft.Icons.RECEIPT_LONG, PRIMARY),
        ],
    )
    cards: List[ft.Control] = []
    for p in payments:
        is_paid = p.get("status") == "paid"
        row_items: List[ft.Control] = [
            ft.Row(
                [
                    ft.Text(f"#PAY-{p['id']} · {p['jobTitle']}", weight=ft.FontWeight.BOLD, expand=True),
                    status_chip(p.get("status", "pending")),
                ]
            ),
            ft.Text(
                f"{p['workerName'] if is_manager else p['managerName']} · {format_money(p.get('amount'))}/{p.get('wageUnit', 'day')}",
                size=13,
                color=TEXT_MUTED,
            ),
        ]
        if is_paid:
            meta = f"Date: {p.get('paymentDate') or '-'} · {(p.get('paymentMethod') or '-').upper().replace('_', ' ')}"
            if p.get("referenceNote"):
                meta += f" · Ref: {p['referenceNote']}"
            row_items.append(ft.Text(meta, size=12, color=SUCCESS, weight=ft.FontWeight.W_600))
        elif is_manager and on_mark_paid:
            row_items.append(
                ft.FilledButton(
                    "Mark Paid",
                    icon=ft.Icons.CURRENCY_RUPEE,
                    bgcolor=SUCCESS,
                    on_click=lambda _, aid=int(p["appId"]): on_mark_paid(aid),
                )
            )
        cards.append(
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, SUCCESS if is_paid else BORDER),
                border_radius=14,
                padding=14,
                content=ft.Column(row_items, spacing=6),
            )
        )
    return ft.ListView(
        padding=16,
        spacing=12,
        controls=[
            ft.Text("Payments", size=20, weight=ft.FontWeight.W_800),
            stats,
            *(cards or [ft.Text("No payment records yet.", color=TEXT_MUTED)]),
        ],
    )


def show_masked_call_sheet(page: ft.Page, call_info: Dict[str, Any], on_open_chat: Callable[[], None]) -> None:
    show_app_sheet(
        page,
        "Masked Relay Call",
        [
            ft.Container(
                bgcolor=SURFACE,
                border=ft.Border.all(1.5, SUCCESS),
                border_radius=14,
                padding=16,
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.PHONE_IN_TALK, size=36, color=SUCCESS),
                        ft.Text(f"Calling {call_info.get('calleeName', 'Contact')}", weight=ft.FontWeight.BOLD),
                        ft.Text(call_info.get("maskedNumber", ""), size=22, weight=ft.FontWeight.W_900, color=SECONDARY, selectable=True),
                        ft.Text(f"Extension: {call_info.get('callSessionCode', '')}", weight=ft.FontWeight.W_600),
                        ft.Text(
                            call_info.get("note", "Both personal phone numbers remain hidden."),
                            size=12,
                            color=TEXT_MUTED,
                            text_align=ft.TextAlign.CENTER,
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=6,
                ),
            ),
            ft.FilledButton(
                "Switch to In-App Chat",
                icon=ft.Icons.CHAT,
                width=float("inf"),
                on_click=lambda _: (page.pop_dialog(), on_open_chat()),
            ),
        ],
    )


def match_badge(score: int) -> ft.Container:
    col = SUCCESS if score >= 80 else WARNING if score >= 50 else TEXT_MUTED
    icon = ft.Icons.STAR if score >= 80 else ft.Icons.CHECK_CIRCLE
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
        border_radius=20,
        bgcolor=ft.Colors.with_opacity(0.14, col),
        content=ft.Row(
            [
                ft.Icon(icon, size=13, color=col),
                ft.Text(f"{score}% Match", size=11, weight=ft.FontWeight.BOLD, color=col),
            ],
            spacing=4,
            tight=True,
        ),
    )


def trust_score_card(user: Dict[str, Any], lang: str = "en") -> ft.Container:
    score = int(user.get("trustScore", 0))
    label = tr(lang, "highly_trusted") if score >= 80 else tr(lang, "trusted") if score >= 50 else tr(lang, "new_member")
    col = SUCCESS if score >= 80 else WARNING if score >= 50 else DANGER
    passed = user.get("skillTestPassed") or []
    chips = [
        ft.Chip(
            leading=ft.Icon(ft.Icons.CHECK_CIRCLE, size=15, color=SUCCESS),
            label=ft.Text(f"Verified {r}", size=11),
            bgcolor=ft.Colors.with_opacity(0.1, SUCCESS),
        )
        for r in passed
    ]
    controls: List[ft.Control] = [
        ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(tr(lang, "trust_score"), size=12, color=TEXT_MUTED, weight=ft.FontWeight.W_600),
                        ft.Row([ft.Icon(ft.Icons.VERIFIED_USER, size=16, color=col), ft.Text(label, weight=ft.FontWeight.BOLD, color=col)], spacing=5),
                    ],
                    spacing=3,
                    expand=True,
                ),
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    border_radius=14,
                    bgcolor=ft.Colors.with_opacity(0.12, col),
                    content=ft.Text(f"{score}/100", size=20, weight=ft.FontWeight.W_900, color=col),
                ),
            ]
        )
    ]
    if chips:
        controls.append(ft.Row(chips, wrap=True))
    return ft.Container(
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, BORDER),
        border_radius=16,
        padding=14,
        content=ft.Column(controls, spacing=8),
    )


def build_wage_estimator_view(lang: str = "en") -> ft.Control:
    role_dd = ft.Dropdown(
        label=tr(lang, "lbl_jobrole").replace(" *", ""),
        value=JOB_ROLES[0],
        border=ft.InputBorder.OUTLINE,
        options=[ft.dropdown.Option(r) for r in JOB_ROLES],
    )
    city_dd = ft.Dropdown(
        label=tr(lang, "lbl_city").replace(" *", ""),
        value=ALL_WAGE_CITIES[0],
        border=ft.InputBorder.OUTLINE,
        options=[ft.dropdown.Option(c) for c in ALL_WAGE_CITIES],
    )
    range_txt = ft.Text("", size=28, weight=ft.FontWeight.W_900, color=SECONDARY)

    def recalc(_=None) -> None:
        _, est = op_wage_estimate(role_dd.value or JOB_ROLES[0], city_dd.value or ALL_WAGE_CITIES[0])
        range_txt.value = f"₹{est['min']} - ₹{est['max']}"
        range_txt.update()

    _, init_est = op_wage_estimate(JOB_ROLES[0], ALL_WAGE_CITIES[0])
    range_txt.value = f"₹{init_est['min']} - ₹{init_est['max']}"
    role_dd.on_select = recalc
    city_dd.on_select = recalc

    return ft.ListView(
        padding=16,
        spacing=12,
        controls=[
            ft.Text(tr(lang, "daily_wage_est"), size=20, weight=ft.FontWeight.W_800),
            ft.Text(tr(lang, "wage_sub"), size=13, color=TEXT_MUTED),
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, BORDER),
                border_radius=16,
                padding=16,
                content=ft.Column(
                    [
                        role_dd,
                        city_dd,
                        ft.Container(
                            bgcolor=SURFACE,
                            border=ft.Border.all(1, BORDER),
                            border_radius=14,
                            padding=18,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Column(
                                [range_txt, ft.Text(tr(lang, "wage_range_lbl"), size=12, color=TEXT_MUTED)],
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                        ),
                    ],
                    spacing=14,
                ),
            ),
        ],
    )


def build_referral_view(
    page: ft.Page,
    api: Any,
    user: Dict[str, Any],
    on_user_updated: Callable[[Dict[str, Any]], None],
    lang: str = "en",
) -> ft.Control:
    code_input = ft.TextField(
        label=tr(lang, "have_ref_code"),
        hint_text=tr(lang, "enter_ref_code"),
        prefix_icon=ft.Icons.CARD_GIFTCARD,
        border=ft.InputBorder.OUTLINE,
    )

    def apply_code(_: ft.ControlEvent) -> None:
        code = (code_input.value or "").strip().upper()
        if not code:
            show_toast(page, tr(lang, "enter_ref_code"), "error")
            return
        try:
            res = api.apply_referral(user["email"], code)
            show_toast(page, res.get("message", "Referral applied!"), "success")
            on_user_updated(res["user"])
        except Exception as exc:
            show_toast(page, str(exc), "error")

    return ft.ListView(
        padding=16,
        spacing=12,
        controls=[
            ft.Text(tr(lang, "referral_program"), size=20, weight=ft.FontWeight.W_800),
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, BORDER),
                border_radius=16,
                padding=18,
                content=ft.Column(
                    [
                        ft.Text(tr(lang, "your_ref_code"), size=15, weight=ft.FontWeight.BOLD),
                        ft.Text(tr(lang, "ref_sub"), size=12, color=TEXT_MUTED, text_align=ft.TextAlign.CENTER),
                        ft.Container(
                            bgcolor=SURFACE,
                            border=ft.Border.all(1, PRIMARY),
                            border_radius=12,
                            padding=ft.Padding.symmetric(horizontal=24, vertical=12),
                            content=ft.Text(
                                user.get("referralCode") or "------",
                                size=24,
                                weight=ft.FontWeight.W_900,
                                color=SECONDARY,
                                selectable=True,
                            ),
                        ),
                        ft.Text(tr(lang, "total_ref_points"), size=12, color=TEXT_MUTED),
                        ft.Text(str(user.get("referralPoints", 0)), size=30, weight=ft.FontWeight.W_900, color=PRIMARY),
                        ft.Divider(),
                        code_input,
                        ft.FilledButton(tr(lang, "apply_ref_code"), on_click=apply_code, width=float("inf")),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=10,
                ),
            ),
        ],
    )


def build_messages_view(
    page: ft.Page,
    api: Any,
    current_user: Dict[str, Any],
    messages: List[Dict[str, Any]],
    active_peer: Optional[Dict[str, str]],
    on_select_peer: Callable[[Optional[Dict[str, str]]], None],
    on_refresh: Callable[[], None],
    lang: str = "en",
) -> ft.Control:
    me = current_user["email"].lower()
    if not active_peer:
        contacts: Dict[str, Dict[str, Any]] = {}
        for m in messages:
            is_mine = m["from"].lower() == me
            other = m["to"] if is_mine else m["from"]
            name = (m["toName"] if is_mine else m["fromName"]) or other
            k = other.lower()
            if k not in contacts:
                contacts[k] = {"email": other, "name": name, "lastMsg": m["text"], "lastDate": m["date"], "unread": 0}
            if m["date"] >= contacts[k]["lastDate"]:
                contacts[k]["lastMsg"] = m["text"]
                contacts[k]["lastDate"] = m["date"]
            if not is_mine and not m.get("read"):
                contacts[k]["unread"] += 1

        ordered = sorted(contacts.values(), key=lambda c: c["lastDate"], reverse=True)
        if not ordered:
            return ft.Container(
                alignment=ft.Alignment.CENTER,
                expand=True,
                content=ft.Column(
                    [ft.Icon(ft.Icons.CHAT_BUBBLE_OUTLINE, size=48, color=TEXT_MUTED), ft.Text(tr(lang, "no_messages"), color=TEXT_MUTED)],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
            )
        items = []
        for c in ordered:
            def open_chat(_, contact=c) -> None:
                try:
                    api.mark_messages_read(current_user["email"], contact["email"])
                except Exception:
                    pass
                on_select_peer({"email": contact["email"], "name": contact["name"]})

            trailing = (
                ft.CircleAvatar(radius=12, bgcolor=DANGER, content=ft.Text(str(c["unread"]), size=11, color=ft.Colors.WHITE))
                if c["unread"] > 0
                else ft.Icon(ft.Icons.CHEVRON_RIGHT)
            )
            items.append(
                ft.Container(
                    bgcolor=ft.Colors.WHITE,
                    border=ft.Border.all(1, BORDER),
                    border_radius=14,
                    content=ft.ListTile(
                        leading=ft.CircleAvatar(bgcolor=ft.Colors.with_opacity(0.15, PRIMARY), content=ft.Text(c["name"][:1].upper(), color=SECONDARY, weight=ft.FontWeight.BOLD)),
                        title=ft.Text(c["name"], weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(c["lastMsg"], max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                        trailing=trailing,
                        on_click=open_chat,
                    ),
                )
            )
        return ft.ListView(padding=16, spacing=8, controls=items)

    peer_email = active_peer["email"].lower()
    thread = sorted(
        [m for m in messages if (m["from"].lower() == me and m["to"].lower() == peer_email) or (m["from"].lower() == peer_email and m["to"].lower() == me)],
        key=lambda m: m["date"],
    )
    msg_ctrl = ft.TextField(hint_text=tr(lang, "type_message"), border=ft.InputBorder.OUTLINE, expand=True, dense=True)

    def send(_=None) -> None:
        text = (msg_ctrl.value or "").strip()
        if not text:
            return
        try:
            api.send_message(
                {
                    "from": current_user["email"],
                    "fromName": current_user["name"],
                    "to": active_peer["email"],
                    "toName": active_peer["name"],
                    "text": text,
                }
            )
            msg_ctrl.value = ""
            on_refresh()
        except Exception as exc:
            show_toast(page, str(exc), "error")

    msg_ctrl.on_submit = send

    bubbles: List[ft.Control] = []
    for m in thread:
        mine = m["from"].lower() == me
        bubbles.append(
            ft.Row(
                [
                    ft.Container(
                        bgcolor=PRIMARY if mine else ft.Colors.WHITE,
                        border=None if mine else ft.Border.all(1, BORDER),
                        border_radius=14,
                        padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                        content=ft.Text(m["text"], color=ft.Colors.WHITE if mine else TEXT_MAIN),
                    )
                ],
                alignment=ft.MainAxisAlignment.END if mine else ft.MainAxisAlignment.START,
            )
        )

    return ft.Column(
        [
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                padding=8,
                border=ft.Border(bottom=ft.BorderSide(1, BORDER)),
                content=ft.Row(
                    [
                        ft.IconButton(ft.Icons.ARROW_BACK, on_click=lambda _: on_select_peer(None)),
                        ft.CircleAvatar(radius=16, bgcolor=PRIMARY, content=ft.Text(active_peer["name"][:1].upper(), color=ft.Colors.WHITE, size=13)),
                        ft.Text(active_peer["name"], size=16, weight=ft.FontWeight.BOLD, expand=True),
                    ],
                    spacing=8,
                ),
            ),
            ft.ListView(expand=True, padding=16, spacing=8, controls=bubbles or [ft.Text(tr(lang, "start_conv"), color=TEXT_MUTED)]),
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border=ft.Border(top=ft.BorderSide(1, BORDER)),
                padding=10,
                content=ft.Row([msg_ctrl, ft.IconButton(ft.Icons.SEND, icon_color=PRIMARY, on_click=send)]),
            ),
        ],
        expand=True,
    )
