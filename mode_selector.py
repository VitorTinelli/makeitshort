"""Mode selector — entry point that lets the user choose a workflow."""

import logging
import tkinter as tk
from tkinter import ttk

from logger import setup_logging

logger = logging.getLogger(__name__)


class ModeSelector:
    """Landing screen for choosing between application modes."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MakeItShort - Selecione o Modo")
        self.root.geometry("700x500")
        self.root.resizable(False, False)

        self.selected_mode = None
        self._build_ui()

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding="40")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        ttk.Label(
            main_frame, text="MakeItShort", font=("Segoe UI", 28, "bold")
        ).grid(row=0, column=0, columnspan=2, pady=(0, 10))

        ttk.Label(
            main_frame,
            text="Transforme vídeos longos em conteúdo incrível",
            font=("Segoe UI", 12),
        ).grid(row=1, column=0, columnspan=2, pady=(0, 40))

        mode_frame = ttk.Frame(main_frame)
        mode_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))
        mode_frame.columnconfigure(0, weight=1)
        mode_frame.columnconfigure(1, weight=1)

        self._build_mode_card(
            mode_frame,
            column=0,
            title="Live para Vídeo",
            description="Corte automaticamente lives longas\ncom análise de IA",
            button_text="Selecionar",
            command=lambda: self._select_mode("live_to_video"),
        )

        self._build_mode_card(
            mode_frame,
            column=1,
            title="Gerar Shorts",
            description="Crie shorts virais a partir\nde vídeos longos",
            button_text="Em Breve",
            enabled=False,
        )

        ttk.Label(
            main_frame,
            text="Powered by Whisper AI & Ollama",
            font=("Segoe UI", 9),
            foreground="gray",
        ).grid(row=3, column=0, columnspan=2, pady=(40, 0))

    @staticmethod
    def _build_mode_card(
        parent: ttk.Frame,
        column: int,
        title: str,
        description: str,
        button_text: str,
        command=None,
        enabled: bool = True,
    ) -> None:
        """Build a single mode-selection card widget."""
        card = ttk.Frame(parent, relief="raised", borderwidth=2, padding="20")
        card.grid(row=0, column=column, padx=10, pady=10, sticky=(tk.W, tk.E, tk.N, tk.S))
        ttk.Label(card, text=title, font=("Segoe UI", 16, "bold")).pack()
        ttk.Label(card, text=description, font=("Segoe UI", 10), justify="center").pack(pady=(5, 15))

        btn = ttk.Button(card, text=button_text, command=command, state="normal" if enabled else "disabled")
        btn.pack()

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
