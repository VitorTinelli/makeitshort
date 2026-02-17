import tkinter as tk
from tkinter import ttk


class ModeSelector:
    def __init__(self, root):
        self.root = root
        self.root.title("MakeItShort - Selecione o Modo")
        self.root.geometry("700x500")
        self.root.resizable(False, False)
        
        self.selected_mode = None
        
        self.create_widgets()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="40")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title = ttk.Label(
            main_frame,
            text="🎬 MakeItShort",
            font=("Segoe UI", 28, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, pady=(0, 10))
        
        subtitle = ttk.Label(
            main_frame,
            text="Transforme vídeos longos em conteúdo incrível",
            font=("Segoe UI", 12)
        )
        subtitle.grid(row=1, column=0, columnspan=2, pady=(0, 40))
        
        # Mode buttons
        mode_frame = ttk.Frame(main_frame)
        mode_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E))
        mode_frame.columnconfigure(0, weight=1)
        mode_frame.columnconfigure(1, weight=1)
        
        # Live to Video button
        live_frame = ttk.Frame(mode_frame, relief="raised", borderwidth=2, padding="20")
        live_frame.grid(row=0, column=0, padx=10, pady=10, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        ttk.Label(
            live_frame,
            text="🎥",
            font=("Segoe UI", 48)
        ).pack(pady=(0, 10))
        
        ttk.Label(
            live_frame,
            text="Live para Vídeo",
            font=("Segoe UI", 16, "bold")
        ).pack()
        
        ttk.Label(
            live_frame,
            text="Corte automaticamente lives longas\ncom análise de IA",
            font=("Segoe UI", 10),
            justify="center"
        ).pack(pady=(5, 15))
        
        live_btn = ttk.Button(
            live_frame,
            text="Selecionar",
            command=lambda: self.select_mode("live_to_video")
        )
        live_btn.pack()
        
        # Generate Shorts button
        shorts_frame = ttk.Frame(mode_frame, relief="raised", borderwidth=2, padding="20")
        shorts_frame.grid(row=0, column=1, padx=10, pady=10, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        ttk.Label(
            shorts_frame,
            text="✂️",
            font=("Segoe UI", 48)
        ).pack(pady=(0, 10))
        
        ttk.Label(
            shorts_frame,
            text="Gerar Shorts",
            font=("Segoe UI", 16, "bold")
        ).pack()
        
        ttk.Label(
            shorts_frame,
            text="Crie shorts virais a partir\nde vídeos longos",
            font=("Segoe UI", 10),
            justify="center"
        ).pack(pady=(5, 15))
        
        shorts_btn = ttk.Button(
            shorts_frame,
            text="Em Breve",
            state="disabled"
        )
        shorts_btn.pack()
        
        # Footer
        footer = ttk.Label(
            main_frame,
            text="Powered by Whisper AI & Ollama",
            font=("Segoe UI", 9),
            foreground="gray"
        )
        footer.grid(row=3, column=0, columnspan=2, pady=(40, 0))
    
    def select_mode(self, mode):
        self.selected_mode = mode
        if mode == "live_to_video":
            self.launch_live_to_video()
    
    def launch_live_to_video(self):
        # Close mode selector
        self.root.destroy()
        
        # Launch Live to Video interface
        from live_to_video import LiveToVideoGUI
        root = tk.Tk()
        app = LiveToVideoGUI(root)
        root.mainloop()


def main():
    root = tk.Tk()
    app = ModeSelector(root)
    root.mainloop()


if __name__ == "__main__":
    main()
