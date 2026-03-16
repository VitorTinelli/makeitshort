"""Mode selector — entry point that lets the user choose a workflow."""

import logging
import tkinter as tk
from tkinter import ttk

from logger import setup_logging
from theme import (
    apply_dark_theme,
    BG_DARK, BG_PANEL, BG_ELEVATED, BG_HOVER,
    ACCENT_PRIMARY, ACCENT_SECONDARY, ACCENT_TEAL,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    BORDER_COLOR, BORDER_LIGHT,
    FONT_TITLE, FONT_HEADING, FONT_BODY, FONT_SMALL,
    create_rounded_rect,
)

logger = logging.getLogger(__name__)

_CARD_WIDTH = 280
_CARD_HEIGHT = 200
_CARD_RADIUS = 14


class ModeSelector:
    """Landing screen for choosing between application modes."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MakeItShort")
        self.root.geometry("720x520")
        self.root.resizable(False, False)

        apply_dark_theme(self.root)

        self.selected_mode = None
        self._card_canvases: list[tk.Canvas] = []
        self._build_ui()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=40)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="MakeItShort", style="Title.TLabel").pack(pady=(0, 4))
        ttk.Label(
            main,
            text="Transforme vídeos longos em conteúdo incrível",
            style="Subtitle.TLabel",
        ).pack(pady=(0, 36))

        cards_frame = ttk.Frame(main)
        cards_frame.pack()

        self._build_card(
            cards_frame,
            side=tk.LEFT,
            icon="▶",
            title="Live para Vídeo",
            description="Corte automaticamente lives\nlongas com análise de IA",
            button_text="Selecionar",
            command=lambda: self._select_mode("live_to_video"),
        )

        self._build_card(
            cards_frame,
            side=tk.RIGHT,
            icon="✂",
            title="Gerar Shorts",
            description="Crie shorts virais a partir\nde vídeos longos",
            button_text="Em Breve",
            enabled=False,
        )

        ttk.Label(
            main,
            text="Powered by Whisper AI & LLM Local",
            style="Muted.TLabel",
        ).pack(side=tk.BOTTOM, pady=(30, 0))

    def _build_card(
        self,
        parent: ttk.Frame,
        *,
        side,
        icon: str,
        title: str,
        description: str,
        button_text: str,
        command=None,
        enabled: bool = True,
    ) -> None:
        """Build a single interactive card with hover effect."""
        canvas = tk.Canvas(
            parent,
            width=_CARD_WIDTH,
            height=_CARD_HEIGHT,
            bg=BG_DARK,
            highlightthickness=0,
        )
        canvas.pack(side=side, padx=14)

        fill = BG_PANEL if enabled else BG_ELEVATED
        outline = BORDER_LIGHT if enabled else BORDER_COLOR

        bg_rect = create_rounded_rect(
            canvas, 2, 2, _CARD_WIDTH - 2, _CARD_HEIGHT - 2,
            radius=_CARD_RADIUS, fill=fill, outline=outline, width=1,
        )

        icon_color = ACCENT_TEAL if enabled else TEXT_MUTED
        canvas.create_text(
            _CARD_WIDTH // 2, 40,
            text=icon, fill=icon_color, font=(FONT_TITLE[0], 24),
        )
        canvas.create_text(
            _CARD_WIDTH // 2, 80,
            text=title, fill=TEXT_PRIMARY, font=FONT_HEADING,
        )
        canvas.create_text(
            _CARD_WIDTH // 2, 118,
            text=description, fill=TEXT_SECONDARY, font=FONT_SMALL, justify="center",
        )

        btn_color = ACCENT_PRIMARY if enabled else TEXT_MUTED
        btn_text_color = "#ffffff" if enabled else TEXT_MUTED
        btn_y = 165
        btn_hw = 50
        btn_hh = 14
        btn_rect = create_rounded_rect(
            canvas,
            _CARD_WIDTH // 2 - btn_hw, btn_y - btn_hh,
            _CARD_WIDTH // 2 + btn_hw, btn_y + btn_hh,
            radius=8, fill=btn_color, outline="",
        )
        btn_label = canvas.create_text(
            _CARD_WIDTH // 2, btn_y,
            text=button_text, fill=btn_text_color, font=FONT_BODY,
        )

        if not enabled:
            return

        def on_enter(_event):
            canvas.itemconfigure(bg_rect, fill=BG_HOVER, outline=ACCENT_PRIMARY)
            canvas.itemconfigure(btn_rect, fill=ACCENT_SECONDARY)

        def on_leave(_event):
            canvas.itemconfigure(bg_rect, fill=fill, outline=outline)
            canvas.itemconfigure(btn_rect, fill=btn_color)

        canvas.bind("<Enter>", on_enter)
        canvas.bind("<Leave>", on_leave)

        if command:
            canvas.bind("<Button-1>", lambda _e: command())

        self._card_canvases.append(canvas)

    def _select_mode(self, mode: str) -> None:
        self.selected_mode = mode
        logger.info("Mode selected: %s", mode)

        if mode == "live_to_video":
            self._launch_live_to_video()

    def _launch_live_to_video(self) -> None:
        self.root.destroy()

        from live_to_video import LiveToVideoGUI

        root = tk.Tk()
        LiveToVideoGUI(root)
        root.mainloop()


def main() -> None:
    setup_logging()
    root = tk.Tk()
    ModeSelector(root)
    root.mainloop()


if __name__ == "__main__":
    main()
