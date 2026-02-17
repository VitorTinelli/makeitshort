import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
from pathlib import Path
from transcribe import VideoTranscriber
from config import MODEL_SIZES, OUTPUT_FORMATS, LANGUAGES, DEFAULT_LANGUAGE, DEFAULT_MODEL_SIZE
from utils import check_ffmpeg, validate_video_file, estimate_file_size


class TranscriptionGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Transcrição de Vídeo - Whisper AI")
        self.root.geometry("800x700")
        self.root.resizable(True, True)
        
        self.video_path = tk.StringVar()
        self.model_size = tk.StringVar(value=DEFAULT_MODEL_SIZE)
        self.language = tk.StringVar(value=DEFAULT_LANGUAGE)
        self.output_format = tk.StringVar(value="txt")
        self.task_type = tk.StringVar(value="transcribe")
        self.is_transcribing = False
        
        self.create_widgets()
        self.root.after(100, self.check_dependencies)
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        title = ttk.Label(
            main_frame,
            text="🎥 Transcrição de Vídeo com IA",
            font=("Segoe UI", 18, "bold")
        )
        title.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        subtitle = ttk.Label(
            main_frame,
            text="Powered by OpenAI Whisper - Otimizado para Português 🇧🇷",
            font=("Segoe UI", 10)
        )
        subtitle.grid(row=1, column=0, columnspan=3, pady=(0, 20))
        
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10
        )
        
        row = 3
        ttk.Label(main_frame, text="Arquivo de Vídeo:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(10, 5)
        )
        
        ttk.Entry(main_frame, textvariable=self.video_path, width=50).grid(
            row=row+1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5
        )
        
        ttk.Button(main_frame, text="Selecionar...", command=self.select_video).grid(
            row=row+1, column=2, padx=(5, 0), pady=5
        )
        
        row += 2
        ttk.Label(main_frame, text="Configurações:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(20, 5), columnspan=3
        )
        
        row += 1
        ttk.Label(main_frame, text="Tamanho do Modelo:").grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        model_combo = ttk.Combobox(
            main_frame,
            textvariable=self.model_size,
            values=MODEL_SIZES,
            state="readonly",
            width=20
        )
        model_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(
            main_frame,
            text="(large recomendado para GPU)",
            font=("Segoe UI", 8),
            foreground="gray"
        ).grid(row=row, column=2, sticky=tk.W, padx=(5, 0))
        
        row += 1
        ttk.Label(main_frame, text="Idioma:").grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        
        lang_combo = ttk.Combobox(
            main_frame,
            textvariable=self.language,
            values=list(LANGUAGES.keys()),
            state="readonly",
            width=20
        )
        lang_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        row += 1
        ttk.Label(main_frame, text="Formato de Saída:").grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        
        format_combo = ttk.Combobox(
            main_frame,
            textvariable=self.output_format,
            values=list(OUTPUT_FORMATS.keys()),
            state="readonly",
            width=20
        )
        format_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        row += 1
        ttk.Label(main_frame, text="Tarefa:").grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        
        task_frame = ttk.Frame(main_frame)
        task_frame.grid(row=row, column=1, sticky=tk.W, pady=5, columnspan=2)
        
        ttk.Radiobutton(
            task_frame,
            text="Transcrever",
            variable=self.task_type,
            value="transcribe"
        ).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Radiobutton(
            task_frame,
            text="Traduzir para Inglês",
            variable=self.task_type,
            value="translate"
        ).pack(side=tk.LEFT)
        
        row += 1
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=20
        )
        
        row += 1
        self.transcribe_btn = ttk.Button(
            main_frame,
            text="🎬 Iniciar Transcrição",
            command=self.start_transcription,
            style="Accent.TButton"
        )
        self.transcribe_btn.grid(row=row, column=0, columnspan=3, pady=10)
        
        row += 1
        self.progress = ttk.Progressbar(
            main_frame,
            mode="indeterminate",
            length=400
        )
        self.progress.grid(row=row, column=0, columnspan=3, pady=10)
        
        row += 1
        self.status_label = ttk.Label(
            main_frame,
            text="Pronto para transcrever",
            font=("Segoe UI", 9)
        )
        self.status_label.grid(row=row, column=0, columnspan=3, pady=5)
        
        row += 1
        ttk.Label(main_frame, text="Prévia da Transcrição:", font=("Segoe UI", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(20, 5), columnspan=3
        )
        
        row += 1
        self.output_text = scrolledtext.ScrolledText(
            main_frame,
            height=10,
            width=70,
            wrap=tk.WORD,
            font=("Consolas", 9)
        )
        self.output_text.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        main_frame.rowconfigure(row, weight=1)
    
    def check_dependencies(self):
        if not check_ffmpeg():
            messagebox.showwarning(
                "Dependência Faltando",
                "FFmpeg não está instalado!\n\n"
                "Para usar esta aplicação, você precisa instalar o FFmpeg:\n"
                "1. Baixe de: https://ffmpeg.org/download.html\n"
                "2. Adicione ao PATH do sistema\n"
                "3. Ou use: winget install ffmpeg\n\n"
                "Reinicie a aplicação após a instalação."
            )
    
    def select_video(self):
        filename = filedialog.askopenfilename(
            title="Selecione um arquivo de vídeo",
            filetypes=[
                ("Arquivos de Vídeo", "*.mp4 *.avi *.mkv *.mov *.flv *.wmv *.webm *.m4v"),
                ("Todos os Arquivos", "*.*")
            ]
        )
        if filename:
            self.video_path.set(filename)
            file_size = estimate_file_size(filename)
            self.status_label.config(
                text=f"Vídeo selecionado: {Path(filename).name} ({file_size:.1f} MB)"
            )
    
    def start_transcription(self):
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
        self.status_label.config(text="Transcrevendo... (isso pode levar alguns minutos)")
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, "Processando...\n")
        
        thread = threading.Thread(target=self.transcribe_video, daemon=True)
        thread.start()
    
    def transcribe_video(self):
        try:
            lang = self.language.get() if self.language.get() != "auto" else None
            transcriber = VideoTranscriber(
                model_size=self.model_size.get(),
                language=lang
            )
            
            self.root.after(0, lambda: self.status_label.config(
                text=f"Carregando modelo {self.model_size.get()}..."
            ))
            
            result = transcriber.transcribe(
                self.video_path.get(),
                task=self.task_type.get(),
                verbose=False
            )
            
            output_path = Path(self.video_path.get()).with_suffix(f".{self.output_format.get()}")
            
            self.root.after(0, lambda: self.status_label.config(text="Salvando resultado..."))
            
            if self.output_format.get() == "txt":
                transcriber.save_txt(result, str(output_path))
            elif self.output_format.get() == "srt":
                transcriber.save_srt(result, str(output_path))
            elif self.output_format.get() == "vtt":
                transcriber.save_vtt(result, str(output_path))
            elif self.output_format.get() == "json":
                transcriber.save_json(result, str(output_path))
            
            preview_text = result["text"][:1000]
            if len(result["text"]) > 1000:
                preview_text += "\n\n... (visualização truncada)"
            
            self.root.after(0, lambda: self.transcription_complete(output_path, preview_text))
            
        except Exception as e:
            self.root.after(0, lambda: self.transcription_error(str(e)))
    
    def transcription_complete(self, output_path, preview_text):
        self.progress.stop()
        self.transcribe_btn.config(state="normal")
        self.is_transcribing = False
        
        self.status_label.config(text=f"✓ Concluído! Arquivo salvo: {output_path.name}")
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, preview_text)
        
        messagebox.showinfo(
            "Sucesso!",
            f"Transcrição concluída!\n\nArquivo salvo em:\n{output_path}"
        )
    
    def transcription_error(self, error_msg):
        self.progress.stop()
        self.transcribe_btn.config(state="normal")
        self.is_transcribing = False
        
        self.status_label.config(text="❌ Erro durante a transcrição")
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(1.0, f"ERRO:\n{error_msg}")
        
        messagebox.showerror("Erro", f"Erro durante a transcrição:\n\n{error_msg}")


if __name__ == "__main__":
    # Launch mode selector to choose between features
    from mode_selector import main as mode_selector_main
    mode_selector_main()

