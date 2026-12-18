from __future__ import annotations

import sys
import tkinter as tk
from tkinter import ttk

BG = "#f3f0e8"
SIDEBAR = "#111827"
SIDEBAR_HOVER = "#1f2937"
SIDEBAR_ACTIVE = "#1f2937"
SIDEBAR_TEXT = "#cbd5e1"
ACCENT = "#2563eb"
ACCENT_DARK = "#1d4ed8"
GOLD = "#fbbf24"
INK = "#1f2937"
MUTED = "#6b7280"
BORDER = "#ddd5c6"
CARD = "#fffdf8"
CARD_HEAD = "#f8f4ea"
SUCCESS = "#059669"
DANGER = "#b91c1c"
DANGER_DARK = "#991b1b"


def ui_font(size: int, bold: bool = False) -> tuple[str, int, str] | tuple[str, int]:
    family = "PingFang SC" if sys.platform == "darwin" else "Microsoft YaHei UI"
    return (family, size, "bold") if bold else (family, size)


def mono_font(size: int) -> tuple[str, int]:
    return ("Menlo", size) if sys.platform == "darwin" else ("Consolas", size)


def apply_style(root: tk.Tk) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(".", background=BG, foreground=INK, font=ui_font(10))
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=INK)
    style.configure("Card.TLabel", background=CARD, foreground=INK)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=ui_font(9))
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED, font=ui_font(9))
    style.configure("PageTitle.TLabel", background=BG, foreground=INK, font=ui_font(18, True))
    style.configure("PageSub.TLabel", background=BG, foreground=MUTED, font=ui_font(10))
    style.configure("Section.TLabel", background=BG, foreground=INK, font=ui_font(11, True))

    def button_style(
        name: str, bg: str, fg: str, border: str, active: str, disabled_bg: str
    ) -> None:
        style.configure(
            name,
            background=bg,
            foreground=fg,
            bordercolor=border,
            focuscolor=border,
            lightcolor=bg,
            darkcolor=bg,
            padding=(14, 7),
            font=ui_font(10),
        )
        style.map(
            name,
            background=[("disabled", disabled_bg), ("active", active)],
            foreground=[("disabled", "#a8a29e")],
        )

    button_style("Primary.TButton", ACCENT, "#ffffff", ACCENT, ACCENT_DARK, "#a8c0f5")
    button_style("Secondary.TButton", "#ffffff", INK, BORDER, "#f7f2e8", "#efe9dc")
    button_style("Danger.TButton", DANGER, "#ffffff", DANGER, DANGER_DARK, "#dcb4b4")
    style.configure("TCheckbutton", background=BG, foreground=INK, font=ui_font(10))
    style.map("TCheckbutton", background=[("active", BG)])
    style.configure("Card.TCheckbutton", background=CARD, foreground=INK, font=ui_font(10))
    style.map("Card.TCheckbutton", background=[("active", CARD)])
    style.configure(
        "TCombobox",
        fieldbackground="#ffffff",
        background="#ffffff",
        foreground=INK,
        arrowcolor=INK,
        bordercolor=BORDER,
        lightcolor="#ffffff",
        darkcolor="#ffffff",
        padding=(8, 3),
    )
    style.map("TCombobox", fieldbackground=[("readonly", "#ffffff")])
    style.configure("TEntry", fieldbackground="#ffffff", foreground=INK, padding=(6, 4))
    style.configure(
        "TSpinbox",
        fieldbackground="#ffffff",
        foreground=INK,
        arrowcolor=INK,
        bordercolor=BORDER,
        padding=(6, 3),
    )
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
    style.configure(
        "TNotebook.Tab",
        background="#e9e3d5",
        foreground=INK,
        padding=(14, 7),
        font=ui_font(10),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", CARD)],
        foreground=[("selected", ACCENT_DARK)],
        expand=[("selected", (0, 0, 0, 0))],
    )
    style.configure(
        "Treeview",
        background="#ffffff",
        fieldbackground="#ffffff",
        foreground=INK,
        rowheight=30,
        font=ui_font(10),
        bordercolor=BORDER,
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        background=CARD_HEAD,
        foreground=INK,
        font=ui_font(10, True),
        relief="flat",
        padding=(8, 6),
    )
    style.configure(
        "Accent.Horizontal.TProgressbar",
        background=ACCENT,
        troughcolor="#e7e0d2",
        bordercolor="#e7e0d2",
        lightcolor=ACCENT,
        darkcolor=ACCENT,
    )
    style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", INK)])
    style.configure("TScrollbar", background="#ddd5c6", troughcolor=BG, arrowcolor=INK)
