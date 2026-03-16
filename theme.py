"""Centralized dark theme for MakeItShort — inspired by DaVinci Resolve & Photoshop."""

import tkinter as tk
from tkinter import ttk



BG_DARKEST = "#0d0d12"
BG_DARK = "#14141e"
BG_MID = "#1a1a2e"
BG_PANEL = "#1e1e30"
BG_ELEVATED = "#252540"
BG_HOVER = "#2a2a4a"

ACCENT_PRIMARY = "#4a9eff"
ACCENT_SECONDARY = "#6c63ff"
ACCENT_TEAL = "#00d2d3"

TEXT_PRIMARY = "#e0e0e8"
TEXT_SECONDARY = "#8888a0"
TEXT_MUTED = "#555570"
TEXT_ON_ACCENT = "#ffffff"

BORDER_COLOR = "#2a2a40"
BORDER_LIGHT = "#353555"

SUCCESS = "#2ecc71"
DANGER = "#e74c3c"
WARNING = "#f39c12"

TIMELINE_BG = "#12121c"
TIMELINE_REMOVE = "#c0392b"
TIMELINE_KEEP = "#27ae60"
TIMELINE_NEUTRAL = "#34344e"
TIMELINE_TOGGLED = "#e67e22"
TIMELINE_PLAYHEAD = "#00d2d3"
TIMELINE_RULER = "#3a3a55"
TIMELINE_TICK = "#4a4a65"

TRANSCRIPT_REMOVE_FG = "#e74c3c"
TRANSCRIPT_KEEP_FG = "#2ecc71"
TRANSCRIPT_TOGGLED_FG = "#e67e22"
TRANSCRIPT_TIMESTAMP_FG = "#4a9eff"
TRANSCRIPT_ACTIVE_BG = "#2a2a4a"


FONT_FAMILY = "Segoe UI"
FONT_MONO = "Consolas"
FONT_TITLE = (FONT_FAMILY, 22, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 14)
FONT_HEADING = (FONT_FAMILY, 13, "bold")
FONT_BODY = (FONT_FAMILY, 10)
FONT_BODY_BOLD = (FONT_FAMILY, 10, "bold")
FONT_SMALL = (FONT_FAMILY, 9)
FONT_TINY = (FONT_FAMILY, 8)
FONT_MONO_BODY = (FONT_MONO, 10)
FONT_MONO_SMALL = (FONT_MONO, 9)


PAD_SECTION = 20
PAD_ELEMENT = 10
PAD_INNER = 5
BORDER_WIDTH = 1


def apply_dark_theme(root: tk.Tk) -> None:
    """Apply the dark DaVinci/Photoshop theme to the entire application."""
    root.configure(bg=BG_DARK)

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        ".",
        background=BG_DARK,
        foreground=TEXT_PRIMARY,
        fieldbackground=BG_PANEL,
        bordercolor=BORDER_COLOR,
        darkcolor=BG_DARKEST,
        lightcolor=BG_ELEVATED,
        troughcolor=BG_DARKEST,
        selectbackground=ACCENT_PRIMARY,
        selectforeground=TEXT_ON_ACCENT,
        font=FONT_BODY,
    )

    style.configure("TFrame", background=BG_DARK)
    style.configure("Panel.TFrame", background=BG_PANEL)
    style.configure("Elevated.TFrame", background=BG_ELEVATED)
    style.configure("Card.TFrame", background=BG_PANEL, relief="flat")

    style.configure("TLabel", background=BG_DARK, foreground=TEXT_PRIMARY)
    style.configure("Title.TLabel", font=FONT_TITLE, foreground=TEXT_PRIMARY)
    style.configure("Subtitle.TLabel", font=FONT_SUBTITLE, foreground=TEXT_SECONDARY)
    style.configure("Heading.TLabel", font=FONT_HEADING, foreground=TEXT_PRIMARY)
    style.configure("Muted.TLabel", font=FONT_SMALL, foreground=TEXT_MUTED)
    style.configure("Success.TLabel", foreground=SUCCESS)
    style.configure("Danger.TLabel", foreground=DANGER)
    style.configure("Warning.TLabel", foreground=WARNING)
    style.configure("Accent.TLabel", foreground=ACCENT_PRIMARY)
    style.configure("Panel.TLabel", background=BG_PANEL)

    style.configure(
        "TButton",
        background=BG_ELEVATED,
        foreground=TEXT_PRIMARY,
        bordercolor=BORDER_COLOR,
        padding=(12, 6),
        font=FONT_BODY,
    )
    style.map(
        "TButton",
        background=[("active", BG_HOVER), ("disabled", BG_DARKEST)],
        foreground=[("disabled", TEXT_MUTED)],
    )

    style.configure(
        "Accent.TButton",
        background=ACCENT_PRIMARY,
        foreground=TEXT_ON_ACCENT,
        bordercolor=ACCENT_PRIMARY,
        padding=(16, 8),
        font=FONT_BODY_BOLD,
    )
    style.map(
        "Accent.TButton",
        background=[("active", ACCENT_SECONDARY), ("disabled", BG_DARKEST)],
    )

    style.configure(
        "Danger.TButton",
        background=DANGER,
        foreground=TEXT_ON_ACCENT,
        bordercolor=DANGER,
        padding=(12, 6),
        font=FONT_BODY_BOLD,
    )
    style.map("Danger.TButton", background=[("active", "#c0392b")])

    style.configure(
        "Success.TButton",
        background=SUCCESS,
        foreground=TEXT_ON_ACCENT,
        bordercolor=SUCCESS,
        padding=(16, 8),
        font=FONT_BODY_BOLD,
    )
    style.map("Success.TButton", background=[("active", "#27ae60")])

    style.configure(
        "TEntry",
        fieldbackground=BG_DARKEST,
        foreground=TEXT_PRIMARY,
        insertcolor=TEXT_PRIMARY,
        bordercolor=BORDER_COLOR,
        padding=6,
    )
    style.map("TEntry", bordercolor=[("focus", ACCENT_PRIMARY)])

    style.configure(
        "TCombobox",
        fieldbackground=BG_DARKEST,
        foreground=TEXT_PRIMARY,
        selectbackground=ACCENT_PRIMARY,
        bordercolor=BORDER_COLOR,
        arrowcolor=TEXT_SECONDARY,
        padding=4,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", BG_DARKEST)],
        bordercolor=[("focus", ACCENT_PRIMARY)],
    )
    root.option_add("*TCombobox*Listbox.background", BG_PANEL)
    root.option_add("*TCombobox*Listbox.foreground", TEXT_PRIMARY)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_PRIMARY)

    style.configure(
        "TProgressbar",
        background=ACCENT_PRIMARY,
        troughcolor=BG_DARKEST,
        bordercolor=BORDER_COLOR,
        thickness=8,
    )
    style.configure(
        "Success.Horizontal.TProgressbar",
        background=SUCCESS,
        troughcolor=BG_DARKEST,
    )

    style.configure(
        "TScrollbar",
        background=BG_ELEVATED,
        troughcolor=BG_DARK,
        bordercolor=BG_DARK,
        arrowcolor=TEXT_SECONDARY,
    )
    style.map("TScrollbar", background=[("active", BG_HOVER)])

    style.configure("TSeparator", background=BORDER_COLOR)

    style.configure(
        "TLabelframe",
        background=BG_DARK,
        foreground=TEXT_PRIMARY,
        bordercolor=BORDER_COLOR,
    )
    style.configure(
        "TLabelframe.Label",
        background=BG_DARK,
        foreground=TEXT_SECONDARY,
        font=FONT_SMALL,
    )

    style.configure(
        "TRadiobutton",
        background=BG_DARK,
        foreground=TEXT_PRIMARY,
        indicatorcolor=BG_DARKEST,
    )
    style.map(
        "TRadiobutton",
        indicatorcolor=[("selected", ACCENT_PRIMARY)],
        background=[("active", BG_DARK)],
    )

    style.configure(
        "TNotebook",
        background=BG_DARK,
        bordercolor=BORDER_COLOR,
    )
    style.configure(
        "TNotebook.Tab",
        background=BG_ELEVATED,
        foreground=TEXT_SECONDARY,
        padding=(12, 6),
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", BG_DARK)],
        foreground=[("selected", TEXT_PRIMARY)],
    )


def create_rounded_rect(
    canvas: tk.Canvas,
    x0: float, y0: float, x1: float, y1: float,
    radius: int = 8,
    **kwargs,
) -> int:
    """Draw a rounded rectangle on a canvas. Returns the canvas item ID."""
    points = [
        x0 + radius, y0,
        x1 - radius, y0,
        x1, y0, x1, y0 + radius,
        x1, y1 - radius,
        x1, y1, x1 - radius, y1,
        x0 + radius, y1,
        x0, y1, x0, y1 - radius,
        x0, y0 + radius,
        x0, y0, x0 + radius, y0,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)
