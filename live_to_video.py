"""Live-to-Video workflow — transcription + AI analysis pipeline."""

import json
import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from pathlib import Path

from transcribe import VideoTranscriber
from ai_analyzer import AIAnalyzer
from config import DEFAULT_MODEL_SIZE, DEFAULT_LANGUAGE, MODEL_SIZES, LANGUAGES
from utils import validate_video_file, estimate_file_size, get_video_duration
from theme import (
    apply_dark_theme,
    BG_DARK, BG_ELEVATED,
    ACCENT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    BORDER_COLOR,
    SUCCESS, DANGER, WARNING,
    FONT_BODY, FONT_TINY,
    PAD_SECTION, PAD_ELEMENT,
)

logger = logging.getLogger(__name__)

_STEP_RADIUS = 16
_STEP_SPACING = 200


class LiveToVideoGUI:
    """GUI for the Live-to-Video pipeline (transcribe, AI analysis, timeline editor)."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Live para Vídeo — MakeItShort")
        self.root.geometry("820x680")
        self.root.resizable(True, True)

        apply_dark_theme(self.root)

        self.video_path = tk.StringVar()
        self.model_size = tk.StringVar(value=DEFAULT_MODEL_SIZE)
        self.language = tk.StringVar(value=DEFAULT_LANGUAGE)

        self.is_processing = False
        self.transcription_result = None
        self.analysis_result = None

        self._current_step = 0
        self._build_ui()


    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=PAD_SECTION)
        outer.pack(fill=tk.BOTH, expand=True)

        ttk.Label(outer, text="Live para Vídeo", style="Title.TLabel").pack(pady=(0, 4))
        ttk.Label(
            outer,
            text="Transforme lives longas em vídeos editados automaticamente",
            style="Subtitle.TLabel",
        ).pack(pady=(0, 16))

        self._build_stepper(outer)
        ttk.Separator(outer).pack(fill=tk.X, pady=12)

        body = ttk.Frame(outer)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(1, weight=1)

        self._build_step1(body, row=0)
        self._build_step2(body, row=3)
        self._build_step3(body, row=7)

        bottom = ttk.Frame(outer)
        bottom.pack(fill=tk.X, pady=(12, 0))

        self.progress = ttk.Progressbar(bottom, mode="indeterminate", length=500)
        self.progress.pack(pady=4)

        self.status_label = ttk.Label(
            bottom, text="Aguardando seleção de vídeo…", style="Muted.TLabel",
        )
        self.status_label.pack(pady=4)

        ttk.Label(
            bottom,
            text="Dica: Certifique-se de que sua API de IA (ex: LM Studio) está rodando localmente",
            style="Warning.TLabel",
            font=FONT_TINY,
        ).pack(pady=(8, 0))


    def _build_stepper(self, parent: ttk.Frame) -> None:
        self.stepper_canvas = tk.Canvas(
            parent, height=48, bg=BG_DARK, highlightthickness=0,
        )
        self.stepper_canvas.pack(fill=tk.X, pady=(0, 4))
        self.stepper_canvas.bind("<Configure>", lambda _e: self._draw_stepper())

    def _draw_stepper(self) -> None:
        c = self.stepper_canvas
        c.delete("all")
        w = c.winfo_width()

        labels = ["Selecionar Vídeo", "Configurar", "Processar com IA"]
        total = len(labels)
        spacing = min(_STEP_SPACING, (w - 60) / max(total - 1, 1))
        start_x = (w - spacing * (total - 1)) / 2

        for i, label in enumerate(labels):
            cx = start_x + i * spacing
            cy = 20

            if i > 0:
                prev_x = start_x + (i - 1) * spacing
                line_color = ACCENT_PRIMARY if i <= self._current_step else BORDER_COLOR
                c.create_line(prev_x + _STEP_RADIUS + 2, cy, cx - _STEP_RADIUS - 2, cy,
                              fill=line_color, width=2)

            is_active = i <= self._current_step
            fill = ACCENT_PRIMARY if is_active else BG_ELEVATED
            outline = ACCENT_PRIMARY if is_active else BORDER_COLOR
            c.create_oval(
                cx - _STEP_RADIUS, cy - _STEP_RADIUS,
                cx + _STEP_RADIUS, cy + _STEP_RADIUS,
                fill=fill, outline=outline, width=2,
            )
            num_color = "#ffffff" if is_active else TEXT_MUTED
            c.create_text(cx, cy, text=str(i + 1), fill=num_color, font=FONT_BODY)
            c.create_text(cx, cy + 26, text=label, fill=TEXT_SECONDARY if is_active else TEXT_MUTED,
                          font=FONT_TINY)

    def _set_step(self, step: int) -> None:
        self._current_step = step
        self._draw_stepper()


    def _build_step1(self, parent: ttk.Frame, row: int) -> None:
        ttk.Label(parent, text="Passo 1 — Vídeo da Live", style="Heading.TLabel").grid(
            row=row, column=0, columnspan=3, sticky=tk.W, pady=(PAD_ELEMENT, 4),
        )
        ttk.Entry(parent, textvariable=self.video_path, width=60).grid(
            row=row + 1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=4,
        )
        ttk.Button(parent, text="Procurar…", command=self._select_video).grid(
            row=row + 1, column=2, padx=(6, 0), pady=4,
        )

        ttk.Separator(parent).grid(
            row=row + 2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10,
        )

    def _build_step2(self, parent: ttk.Frame, row: int) -> None:
        ttk.Label(parent, text="Passo 2 — Configurações", style="Heading.TLabel").grid(
            row=row, column=0, columnspan=3, sticky=tk.W, pady=(PAD_ELEMENT, 4),
        )

        ttk.Label(parent, text="Modelo Whisper:").grid(row=row + 1, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(
            parent, textvariable=self.model_size, values=MODEL_SIZES,
            state="readonly", width=20,
        ).grid(row=row + 1, column=1, sticky=tk.W, pady=4)
        ttk.Label(parent, text="(large recomendado)", style="Muted.TLabel").grid(
            row=row + 1, column=2, sticky=tk.W, padx=(6, 0),
        )

        ttk.Label(parent, text="Idioma:").grid(row=row + 2, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(
            parent, textvariable=self.language,
            values=list(LANGUAGES.keys()), state="readonly", width=20,
        ).grid(row=row + 2, column=1, sticky=tk.W, pady=4)

        ttk.Separator(parent).grid(
            row=row + 3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10,
        )

    def _build_step3(self, parent: ttk.Frame, row: int) -> None:
        ttk.Label(parent, text="Passo 3 — Processar com IA", style="Heading.TLabel").grid(
            row=row, column=0, columnspan=3, sticky=tk.W, pady=(PAD_ELEMENT, 4),
        )
        ttk.Label(
            parent,
            text=(
                "A IA transcreve o vídeo e identifica partes para remover:\n"
                "  •  Momentos repetitivos   •  Pausas e problemas técnicos\n"
                "  (Mantendo momentos engraçados e interessantes)"
            ),
            style="Muted.TLabel",
            justify="left",
        ).grid(row=row + 1, column=0, columnspan=3, sticky=tk.W, pady=(0, 8))

        self.process_btn = ttk.Button(
            parent, text="Processar Vídeo", command=self._start_processing,
            style="Accent.TButton",
        )
        self.process_btn.grid(row=row + 2, column=0, columnspan=3, pady=8)


    def _select_video(self) -> None:
        filename = filedialog.askopenfilename(
            title="Selecione o vídeo da live",
            filetypes=[
                ("Arquivos de Vídeo", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm *.m4v"),
                ("Todos os Arquivos", "*.*"),
            ],
        )
        if filename:
            self.video_path.set(filename)
            size_mb = estimate_file_size(filename)
            self.status_label.config(text=f"Vídeo selecionado: {Path(filename).name} ({size_mb:.1f} MB)")
            self._set_step(1)

    def _start_processing(self) -> None:
        if not self.video_path.get():
            messagebox.showerror("Erro", "Por favor, selecione um vídeo!")
            return

        is_valid, error_msg = validate_video_file(self.video_path.get())
        if not is_valid:
            messagebox.showerror("Erro", error_msg)
            return

        self.is_processing = True
        self.process_btn.config(state="disabled")
        self.progress.start(10)
        self._update_status("Iniciando processamento…", WARNING)
        self._set_step(2)

        threading.Thread(target=self._process_video, daemon=True).start()

    def _process_video(self) -> None:
        try:
            self._update_status(
                f"Transcrevendo com modelo {self.model_size.get()}… (pode levar vários minutos)",
                WARNING,
            )

            lang = self.language.get() if self.language.get() != "auto" else None
            transcriber = VideoTranscriber(model_size=self.model_size.get(), language=lang)
            result = transcriber.transcribe(self.video_path.get(), task="transcribe", verbose=False)
            self.transcription_result = result

            json_path = Path(self.video_path.get()).with_suffix(".transcript.json")
            transcriber.save_json(result, str(json_path))

            self._update_status("Analisando transcrição com IA…", WARNING)

            video_duration = get_video_duration(self.video_path.get())
            analyzer = AIAnalyzer()
            self.analysis_result = analyzer.analyze_transcript(result["segments"], video_duration=video_duration)

            analysis_path = Path(self.video_path.get()).with_suffix(".analysis.json")
            with open(analysis_path, "w", encoding="utf-8") as f:
                json.dump(self.analysis_result, f, ensure_ascii=False, indent=2)

            self.root.after(0, self._on_processing_complete)

        except Exception as exc:
            err_msg = str(exc)
            logger.error("Video processing failed: %s", err_msg)
            self.root.after(0, lambda e=err_msg: self._on_processing_error(e))

    def _on_processing_complete(self) -> None:
        self.progress.stop()
        self.process_btn.config(state="normal")
        self.is_processing = False

        self._update_status("Análise concluída! Abrindo editor…", SUCCESS)

        total = len(self.analysis_result)
        flagged = sum(1 for s in self.analysis_result if s["should_remove"])

        messagebox.showinfo(
            "Análise Concluída",
            f"Transcrição e análise completadas!\n\n"
            f"Total de segmentos: {total}\n"
            f"Marcados para remoção: {flagged}\n\n"
            f"Abrindo editor de timeline para revisão.",
        )
        self._launch_timeline_editor()

    def _on_processing_error(self, error_msg: str) -> None:
        self.progress.stop()
        self.process_btn.config(state="normal")
        self.is_processing = False
        self._update_status("Erro durante processamento", DANGER)
        messagebox.showerror("Erro", f"Erro durante processamento:\n\n{error_msg}")

    def _update_status(self, text: str, color: str = TEXT_SECONDARY) -> None:
        def _apply():
            self.status_label.config(text=text, foreground=color)
        self.root.after(0, _apply)

    def _launch_timeline_editor(self) -> None:
        self.root.destroy()

        from timeline_editor import TimelineEditorGUI

        root = tk.Tk()
        TimelineEditorGUI(root, video_path=self.video_path.get(), analysis_result=self.analysis_result)
        root.mainloop()


if __name__ == "__main__":
    from logger import setup_logging

    setup_logging()
    root = tk.Tk()
    LiveToVideoGUI(root)
    root.mainloop()
