import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import json
from pathlib import Path
from transcribe import VideoTranscriber
from ai_analyzer import AIAnalyzer
from config import DEFAULT_MODEL_SIZE, DEFAULT_LANGUAGE
from utils import validate_video_file, estimate_file_size, get_video_duration


class LiveToVideoGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Live para Vídeo - MakeItShort")
        self.root.geometry("800x650")
        self.root.resizable(True, True)
        
        self.video_path = tk.StringVar()
        self.model_size = tk.StringVar(value=DEFAULT_MODEL_SIZE)
        self.language = tk.StringVar(value=DEFAULT_LANGUAGE)
        
        self.is_processing = False
        self.transcription_result = None
        self.analysis_result = None
        
        self.create_widgets()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title = ttk.Label(
            main_frame,
            text="🎥 Live para Vídeo",
            font=("Segoe UI", 20, "bold")
        )
        title.grid(row=0, column=0, columnspan=3, pady=(0, 10))
        
        subtitle = ttk.Label(
            main_frame,
            text="Transforme lives longas em vídeos editados automaticamente",
            font=("Segoe UI", 11)
        )
        subtitle.grid(row=1, column=0, columnspan=3, pady=(0, 20))
        
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=10
        )
        
        # Step 1: Select Video
        row = 3
        step1_label = ttk.Label(
            main_frame,
            text="📁 Passo 1: Selecione o vídeo da live",
            font=("Segoe UI", 11, "bold")
        )
        step1_label.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 5))
        
        row += 1
        ttk.Entry(main_frame, textvariable=self.video_path, width=50).grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5
        )
        
        ttk.Button(main_frame, text="Procurar...", command=self.select_video).grid(
            row=row, column=2, padx=(5, 0), pady=5
        )
        
        # Step 2: Configure
        row += 1
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=15
        )
        
        row += 1
        step2_label = ttk.Label(
            main_frame,
            text="⚙️ Passo 2: Configurações de transcrição",
            font=("Segoe UI", 11, "bold")
        )
        step2_label.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 5))
        
        row += 1
        ttk.Label(main_frame, text="Tamanho do Modelo Whisper:").grid(
            row=row, column=0, sticky=tk.W, pady=5
        )
        model_combo = ttk.Combobox(
            main_frame,
            textvariable=self.model_size,
            values=["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"],
            state="readonly",
            width=20
        )
        model_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        ttk.Label(
            main_frame,
            text="(large recomendado)",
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
            values=["pt", "en", "es", "auto"],
            state="readonly",
            width=20
        )
        lang_combo.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        # Step 3: Process
        row += 1
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=15
        )
        
        row += 1
        step3_label = ttk.Label(
            main_frame,
            text="🤖 Passo 3: Processar com IA",
            font=("Segoe UI", 11, "bold")
        )
        step3_label.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 5))
        
        row += 1
        info_text = ttk.Label(
            main_frame,
            text="A IA vai transcrever o vídeo e identificar partes para remover:\n" +
                 "• Momentos repetitivos\n" +
                 "• Partes não relacionadas à gameplay\n" +
                 "• Problemas técnicos e pausas\n" +
                 "(Mantendo momentos engraçados e interessantes)",
            font=("Segoe UI", 9),
            foreground="gray",
            justify="left"
        )
        info_text.grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(0, 10))
        
        row += 1
        self.process_btn = ttk.Button(
            main_frame,
            text="🚀 Processar Vídeo",
            command=self.start_processing
        )
        self.process_btn.grid(row=row, column=0, columnspan=3, pady=15)
        
        # Progress
        row += 1
        self.progress = ttk.Progressbar(
            main_frame,
            mode="indeterminate",
            length=400
        )
        self.progress.grid(row=row, column=0, columnspan=3, pady=5)
        
        row += 1
        self.status_label = ttk.Label(
            main_frame,
            text="Aguardando seleção de vídeo...",
            font=("Segoe UI", 9)
        )
        self.status_label.grid(row=row, column=0, columnspan=3, pady=5)
        
        # Additional info
        row += 1
        ttk.Separator(main_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=15
        )
        
        row += 1
        info_label = ttk.Label(
            main_frame,
            text="💡 Dica: Certifique-se de que o Ollama está rodando localmente\n" +
                 "Execute: ollama serve",
            font=("Segoe UI", 8),
            foreground="orange",
            justify="center"
        )
        info_label.grid(row=row, column=0, columnspan=3, pady=(5, 0))
    
    def select_video(self):
        filename = filedialog.askopenfilename(
            title="Selecione o vídeo da live",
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
    
    def start_processing(self):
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
        self.status_label.config(text="Iniciando processamento...")
        
        thread = threading.Thread(target=self.process_video, daemon=True)
        thread.start()
    
    def process_video(self):
        try:
            # Step 1: Transcribe video
            self.root.after(0, lambda: self.status_label.config(
                text=f"Transcrevendo vídeo com modelo {self.model_size.get()}... (pode levar vários minutos)"
            ))
            
            lang = self.language.get() if self.language.get() != "auto" else None
            transcriber = VideoTranscriber(
                model_size=self.model_size.get(),
                language=lang
            )
            
            result = transcriber.transcribe(
                self.video_path.get(),
                task="transcribe",
                verbose=False
            )
            
            self.transcription_result = result
            
            # Save transcription to JSON for reference
            json_path = Path(self.video_path.get()).with_suffix('.transcript.json')
            transcriber.save_json(result, str(json_path))
            
            # Step 2: AI Analysis
            self.root.after(0, lambda: self.status_label.config(
                text="Analisando transcrição com IA para identificar partes a remover..."
            ))
            
            # Get video duration for accurate gap filling
            video_duration = get_video_duration(self.video_path.get())
            
            analyzer = AIAnalyzer()
            analysis = analyzer.analyze_transcript(result['segments'], video_duration=video_duration)
            
            self.analysis_result = analysis
            
            # Save analysis results
            analysis_path = Path(self.video_path.get()).with_suffix('.analysis.json')
            with open(analysis_path, 'w', encoding='utf-8') as f:
                json.dump(analysis, f, ensure_ascii=False, indent=2)
            
            # Step 3: Launch timeline editor
            self.root.after(0, lambda: self.processing_complete())
            
        except Exception as e:
            self.root.after(0, lambda: self.processing_error(str(e)))
    
    def processing_complete(self):
        self.progress.stop()
        self.process_btn.config(state="normal")
        self.is_processing = False
        
        self.status_label.config(text="✓ Análise concluída! Abrindo editor de timeline...")
        
        # Calculate statistics
        total_segments = len(self.analysis_result)
        flagged_remove = sum(1 for seg in self.analysis_result if seg['should_remove'])
        
        messagebox.showinfo(
            "Análise Concluída",
            f"Transcrição e análise completadas!\n\n" +
            f"Total de segmentos: {total_segments}\n" +
            f"Segmentos marcados para remoção: {flagged_remove}\n\n" +
            f"Abrindo editor de timeline para revisão..."
        )
        
        # Launch timeline editor
        self.launch_timeline_editor()
    
    def processing_error(self, error_msg):
        self.progress.stop()
        self.process_btn.config(state="normal")
        self.is_processing = False
        
        self.status_label.config(text="❌ Erro durante processamento")
        
        messagebox.showerror("Erro", f"Erro durante processamento:\n\n{error_msg}")
    
    def launch_timeline_editor(self):
        # Close current window
        self.root.destroy()
        
        # Launch timeline editor
        from timeline_editor import TimelineEditorGUI
        root = tk.Tk()
        app = TimelineEditorGUI(
            root,
            video_path=self.video_path.get(),
            analysis_result=self.analysis_result
        )
        root.mainloop()


if __name__ == "__main__":
    root = tk.Tk()
    app = LiveToVideoGUI(root)
    root.mainloop()
