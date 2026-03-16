"""Transcription GUI — Whisper-based video transcription interface."""

import logging
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from pathlib import Path

from transcribe import VideoTranscriber
from config import MODEL_SIZES, OUTPUT_FORMATS, LANGUAGES, DEFAULT_LANGUAGE, DEFAULT_MODEL_SIZE
from utils import check_ffmpeg, validate_video_file, estimate_file_size
from theme import (
    apply_dark_theme,
    BG_DARKEST,
    TEXT_PRIMARY, TEXT_SECONDARY,
    SUCCESS, DANGER, WARNING,
    FONT_MONO_SMALL,
    PAD_SECTION,
)

logger = logging.getLogger(__name__)


class TranscriptionGUI:
    """Main GUI for simple video transcription with Whisper AI."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Transcrição de Vídeo — MakeItShort")
        self.root.geometry("820x720")
        self.root.resizable(True, True)

        apply_dark_theme(self.root)

        self.video_path = tk.StringVar()
        self.model_size = tk.StringVar(value=DEFAULT_MODEL_SIZE)
        self.language = tk.StringVar(value=DEFAULT_LANGUAGE)
        self.output_format = tk.StringVar(value="txt")
        self.task_type = tk.StringVar(value="transcribe")
        self.is_transcribing = False

        self._build_ui()
        self.root.after(100, self._check_dependencies)

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root, padding=PAD_SECTION)
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        ttk.Label(
            main_frame, text="Transcrição de Vídeo com IA", style="Title.TLabel",
        ).grid(row=0, column=0, columnspan=3, pady=(0, 4))
        ttk.Label(
            main_frame,
            text="Powered by OpenAI Whisper — Otimizado para Português",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, columnspan=3, pady=(0, 16))

        ttk.Separator(main_frame).grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=8)

        row = 3
        ttk.Label(main_frame, text="Arquivo de Vídeo:", style="Heading.TLabel").grid(
            row=row, column=0, sticky=tk.W, pady=(8, 4),
        )
        ttk.Entry(main_frame, textvariable=self.video_path, width=60).grid(
            row=row + 1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=4,
        )
        ttk.Button(main_frame, text="Selecionar…", command=self._select_video).grid(
            row=row + 1, column=2, padx=(6, 0), pady=4,
        )

        row += 2
        ttk.Label(main_frame, text="Configurações:", style="Heading.TLabel").grid(
            row=row, column=0, sticky=tk.W, pady=(16, 4), columnspan=3,
        )

        row += 1
        ttk.Label(main_frame, text="Modelo:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(
            main_frame, textvariable=self.model_size, values=MODEL_SIZES, state="readonly", width=20,
        ).grid(row=row, column=1, sticky=tk.W, pady=4)
        ttk.Label(main_frame, text="(large recomendado para GPU)", style="Muted.TLabel").grid(
            row=row, column=2, sticky=tk.W, padx=(6, 0),
        )

        row += 1
        ttk.Label(main_frame, text="Idioma:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(
            main_frame, textvariable=self.language, values=list(LANGUAGES.keys()),
            state="readonly", width=20,
        ).grid(row=row, column=1, sticky=tk.W, pady=4)

        row += 1
        ttk.Label(main_frame, text="Formato de Saída:").grid(row=row, column=0, sticky=tk.W, pady=4)
        ttk.Combobox(
            main_frame, textvariable=self.output_format, values=list(OUTPUT_FORMATS.keys()),
            state="readonly", width=20,
        ).grid(row=row, column=1, sticky=tk.W, pady=4)

        row += 1
        ttk.Label(main_frame, text="Tarefa:").grid(row=row, column=0, sticky=tk.W, pady=4)
        task_frame = ttk.Frame(main_frame)
        task_frame.grid(row=row, column=1, sticky=tk.W, pady=4, columnspan=2)
        ttk.Radiobutton(task_frame, text="Transcrever", variable=self.task_type, value="transcribe").pack(
            side=tk.LEFT, padx=(0, 10),
        )
        ttk.Radiobutton(task_frame, text="Traduzir para Inglês", variable=self.task_type, value="translate").pack(
            side=tk.LEFT,
        )

        row += 1
        ttk.Separator(main_frame).grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=16)

        row += 1
        self.transcribe_btn = ttk.Button(
            main_frame, text="Iniciar Transcrição", command=self._start_transcription,
            style="Accent.TButton",
        )
        self.transcribe_btn.grid(row=row, column=0, columnspan=3, pady=8)

        row += 1
        self.progress = ttk.Progressbar(main_frame, mode="indeterminate", length=500)
        self.progress.grid(row=row, column=0, columnspan=3, pady=8)

        row += 1
        self.status_label = ttk.Label(main_frame, text="Pronto para transcrever", style="Muted.TLabel")
        self.status_label.grid(row=row, column=0, columnspan=3, pady=4)

        row += 1
        ttk.Label(main_frame, text="Prévia da Transcrição:", style="Heading.TLabel").grid(
            row=row, column=0, sticky=tk.W, pady=(16, 4), columnspan=3,
        )

        row += 1
        self.output_text = scrolledtext.ScrolledText(
            main_frame, height=10, width=70, wrap=tk.WORD,
            font=FONT_MONO_SMALL,
            bg=BG_DARKEST, fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            selectbackground="#4a9eff",
            relief="flat", borderwidth=1,
        )
        self.output_text.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=4)
        main_frame.rowconfigure(row, weight=1)

    def _check_dependencies(self) -> None:
        if not check_ffmpeg():
            messagebox.showwarning(
                "Dependência Faltando",
                "FFmpeg não está instalado!\n\n"
                "Para usar esta aplicação, você precisa instalar o FFmpeg:\n"
                "1. Baixe de: https://ffmpeg.org/download.html\n"
                "2. Adicione ao PATH do sistema\n"
                "3. Ou use: winget install ffmpeg\n\n"
                "Reinicie a aplicação após a instalação.",
            )

    def _select_video(self) -> None:
        filename = filedialog.askopenfilename(
            title="Selecione um arquivo de vídeo",
            filetypes=[
                ("Arquivos de Vídeo", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm *.m4v"),
                ("Todos os Arquivos", "*.*"),
            ],
        )
        if filename:
            self.video_path.set(filename)
            size_mb = estimate_file_size(filename)
            self.status_label.config(
                text=f"Vídeo selecionado: {Path(filename).name} ({size_mb:.1f} MB)",
                foreground=TEXT_SECONDARY,
            )

    def _start_transcription(self) -> None:
        if not self.video_path.get():
            messagebox.showerror("Erro", "Por favor, selecione um arquivo de vídeo!")
            return

        is_valid, error_msg = validate_video_file(self.video_path.get())
        if not is_valid:
            messagebox.showerror("Erro", error_msg)
            return

        self.is_transcribing = True
        self.transcribe_btn.config(state="disabled")
        self.progress.start(10)
        self.status_label.config(text="Transcrevendo… (isso pode levar alguns minutos)", foreground=WARNING)
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, "Processando…\n")

        threading.Thread(target=self._run_transcription, daemon=True).start()

    def _run_transcription(self) -> None:
        try:
            lang = self.language.get() if self.language.get() != "auto" else None
            transcriber = VideoTranscriber(model_size=self.model_size.get(), language=lang)

            self.root.after(0, lambda: self.status_label.config(
                text=f"Carregando modelo {self.model_size.get()}…", foreground=WARNING,
            ))

            result = transcriber.transcribe(self.video_path.get(), task=self.task_type.get(), verbose=False)
            output_path = Path(self.video_path.get()).with_suffix(f".{self.output_format.get()}")

            self.root.after(0, lambda: self.status_label.config(text="Salvando resultado…", foreground=WARNING))

            saver = getattr(transcriber, f"save_{self.output_format.get()}")
            saver(result, str(output_path))

            preview_text = result["text"][:1000]
            if len(result["text"]) > 1000:
                preview_text += "\n\n… (visualização truncada)"

            self.root.after(0, lambda: self._on_transcription_complete(output_path, preview_text))

        except Exception as exc:
            err_msg = str(exc)
            logger.error("Transcription failed: %s", err_msg)
            self.root.after(0, lambda e=err_msg: self._on_transcription_error(e))

    def _on_transcription_complete(self, output_path: Path, preview_text: str) -> None:
        self.progress.stop()
        self.transcribe_btn.config(state="normal")
        self.is_transcribing = False

        self.status_label.config(
            text=f"Concluído! Arquivo salvo: {output_path.name}", foreground=SUCCESS,
        )
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, preview_text)

        messagebox.showinfo("Sucesso!", f"Transcrição concluída!\n\nArquivo salvo em:\n{output_path}")

    def _on_transcription_error(self, error_msg: str) -> None:
        self.progress.stop()
        self.transcribe_btn.config(state="normal")
        self.is_transcribing = False

        self.status_label.config(text="Erro durante a transcrição", foreground=DANGER)
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, f"ERRO:\n{error_msg}")

        messagebox.showerror("Erro", f"Erro durante a transcrição:\n\n{error_msg}")


if __name__ == "__main__":
    from mode_selector import main as mode_selector_main

    mode_selector_main()
