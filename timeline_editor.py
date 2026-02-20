import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from pathlib import Path
from typing import List, Dict
import platform

# VLC imports
try:
    import vlc
    VLC_AVAILABLE = True
except ImportError:
    VLC_AVAILABLE = False

from config import (
    TIMELINE_PREVIEW_WIDTH, TIMELINE_PREVIEW_HEIGHT,
    COLOR_FLAGGED_REMOVE, COLOR_FLAGGED_KEEP, COLOR_NEUTRAL, COLOR_MANUALLY_TOGGLED
)
from video_cutter import VideoCutter
from utils import get_video_duration


class TimelineEditorGUI:
    def __init__(self, root, video_path: str, analysis_result: List[Dict]):
        self.root = root
        self.root.title("Editor de Timeline - MakeItShort")
        
        # Set window size based on screen
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(1400, screen_width - 100)
        window_height = min(900, screen_height - 100)
        self.root.geometry(f"{window_width}x{window_height}")
        
        self.video_path = video_path
        self.analysis_result = analysis_result
        
        # Video player
        self.vlc_instance = None
        self.vlc_player = None
        
        self.video_duration = get_video_duration(video_path)
        if self.video_duration <= 0 and self.analysis_result:
            self.video_duration = self.analysis_result[-1]['end'] + 1.0
                    
        # UI state
        self.is_playing = False
        self.current_time = 0
        self.update_timer_active = False
        
        # Tail adjustments
        self.pre_tail = tk.DoubleVar(value=0.0)
        self.post_tail = tk.DoubleVar(value=0.0)
        
        # Add trace to update timeline when values change
        self.pre_tail.trace_add("write", lambda *args: self.draw_timeline())
        self.post_tail.trace_add("write", lambda *args: self.draw_timeline())
        
        # Segment states (index -> current state)
        # States: 'remove' (red), 'keep' (neutral), 'manually_toggled' (orange)
        self.segment_states = {}
        self._init_segment_states()
        
        self.create_widgets()
        self.load_video()
        
        # Start position update loop
        self.update_position()
    
    def _init_segment_states(self):
        """Initialize segment states based on AI analysis"""
        for i, seg in enumerate(self.analysis_result):
            if seg['should_remove']:
                self.segment_states[i] = 'remove'
            else:
                self.segment_states[i] = 'keep'
    
    def create_widgets(self):
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Top: Title
        title_frame = ttk.Frame(main_frame, padding="10")
        title_frame.pack(fill=tk.X)
        
        ttk.Label(
            title_frame,
            text="✂️ Editor de Timeline",
            font=("Segoe UI", 16, "bold")
        ).pack(side=tk.LEFT)
        
        ttk.Label(
            title_frame,
            text=f"📁 {Path(self.video_path).name}",
            font=("Segoe UI", 10),
            foreground="gray"
        ).pack(side=tk.LEFT, padx=(20, 0))
        
        # Middle: Video + Transcript
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Left: Transcript panel
        transcript_frame = ttk.LabelFrame(content_frame, text="📝 Transcrição (Clique para navegar, Duplo-clique para alternar)", padding="10")
        transcript_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 5))
        
        # Transcript with scrollbar
        self.transcript_text = scrolledtext.ScrolledText(
            transcript_frame,
            width=50,
            wrap=tk.WORD,
            font=("Consolas", 9),
            cursor="hand2"
        )
        self.transcript_text.pack(fill=tk.BOTH, expand=True)
        
        # Bind click events
        self.transcript_text.bind("<Button-1>", self.on_transcript_click)
        self.transcript_text.bind("<Double-Button-1>", self.on_transcript_double_click)
        
        # Populate transcript
        self._populate_transcript()
        
        # Right: Video player
        video_frame = ttk.LabelFrame(content_frame, text="🎬 Vídeo", padding="10")
        video_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Video display
        if VLC_AVAILABLE:
            if platform.system() == "Windows":
                self.video_panel = tk.Frame(video_frame, bg="black", width=TIMELINE_PREVIEW_WIDTH, height=TIMELINE_PREVIEW_HEIGHT)
            else:
                self.video_panel = tk.Frame(video_frame, bg="black")
            self.video_panel.pack(fill=tk.BOTH, expand=True)
        else:
            ttk.Label(
                video_frame,
                text="⚠️ python-vlc não instalado\nInstale com: pip install python-vlc",
                font=("Segoe UI", 12),
                foreground="red"
            ).pack(fill=tk.BOTH, expand=True)
        
        # Video controls
        controls_frame = ttk.Frame(video_frame)
        controls_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.play_btn = ttk.Button(controls_frame, text="▶️ Play", command=self.toggle_play)
        self.play_btn.pack(side=tk.LEFT, padx=2)
        
        ttk.Button(controls_frame, text="⏮️ -10s", command=lambda: self.seek_relative(-10)).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls_frame, text="⏭️ +10s", command=lambda: self.seek_relative(10)).pack(side=tk.LEFT, padx=2)
        
        self.time_label = ttk.Label(controls_frame, text="00:00:00 / 00:00:00")
        self.time_label.pack(side=tk.LEFT, padx=10)
        
        # Timeline scrubber
        timeline_frame = ttk.LabelFrame(main_frame, text="⏱️ Timeline", padding="10")
        timeline_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.timeline_canvas = tk.Canvas(timeline_frame, height=80, bg="white")
        self.timeline_canvas.pack(fill=tk.X)
        self.timeline_canvas.bind("<Button-1>", self.on_timeline_click)
        
        # Bottom: Actions
        action_frame = ttk.Frame(main_frame, padding="10")
        action_frame.pack(fill=tk.X)
        
        # Statistics
        stats_text = self._calculate_statistics()
        self.stats_label = ttk.Label(
            action_frame,
            text=stats_text,
            font=("Segoe UI", 9)
        )
        self.stats_label.pack(side=tk.LEFT)
        
        # Render button
        render_btn = ttk.Button(
            action_frame,
            text="🎬 Renderizar Vídeo Final",
            command=self.render_video
        )
        render_btn.pack(side=tk.RIGHT, padx=5)
        
        # Legend
        legend_frame = ttk.Frame(action_frame)
        legend_frame.pack(side=tk.RIGHT, padx=20)
        
        self._create_legend(legend_frame)
        
        # Tail controls
        tail_frame = ttk.LabelFrame(action_frame, text="Ajuste Fino (Cortes)", padding="5")
        tail_frame.pack(side=tk.RIGHT, padx=10)
        
        ttk.Label(tail_frame, text="Pré (s):").pack(side=tk.LEFT, padx=2)
        ttk.Entry(tail_frame, textvariable=self.pre_tail, width=5).pack(side=tk.LEFT, padx=2)
        
        ttk.Label(tail_frame, text="Pós (s):").pack(side=tk.LEFT, padx=(10, 2))
        ttk.Entry(tail_frame, textvariable=self.post_tail, width=5).pack(side=tk.LEFT, padx=2)
        
        # Draw initial timeline
        self.root.after(100, self.draw_timeline)
    
    def _create_legend(self, parent):
        """Create color legend"""
        ttk.Label(parent, text="Legenda: ", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        
        canvas = tk.Canvas(parent, width=15, height=15, bg=COLOR_FLAGGED_REMOVE, highlightthickness=1)
        canvas.pack(side=tk.LEFT, padx=(5, 2))
        ttk.Label(parent, text="Remover", font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(0, 10))
        
        canvas = tk.Canvas(parent, width=15, height=15, bg=COLOR_FLAGGED_KEEP, highlightthickness=1)
        canvas.pack(side=tk.LEFT, padx=(5, 2))
        ttk.Label(parent, text="Manter", font=("Segoe UI", 8)).pack(side=tk.LEFT)
    
    def _populate_transcript(self):
        """Populate transcript with color-coded segments"""
        self.transcript_text.config(state=tk.NORMAL)
        self.transcript_text.delete(1.0, tk.END)
        
        # Configure tags for colors
        self.transcript_text.tag_configure("remove", foreground=COLOR_FLAGGED_REMOVE, font=("Consolas", 9, "bold"))
        self.transcript_text.tag_configure("keep", foreground=COLOR_FLAGGED_KEEP)
        self.transcript_text.tag_configure("manually_toggled", foreground=COLOR_MANUALLY_TOGGLED, font=("Consolas", 9, "bold"))
        self.transcript_text.tag_configure("timestamp", foreground="blue", font=("Consolas", 8))
        
        for i, seg in enumerate(self.analysis_result):
            # Timestamp
            timestamp = self._format_timestamp(seg['start'])
            self.transcript_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
            
            # Text with appropriate color
            state = self.segment_states[i]
            tag = state
            
            text = seg['text'].strip()
            # Add segment index as tag for click handling
            seg_tag = f"seg_{i}"
            self.transcript_text.insert(tk.END, f"{text}\n\n", (tag, seg_tag))
        
        self.transcript_text.config(state=tk.DISABLED)
    
    def _format_timestamp(self, seconds: float) -> str:
        """Convert seconds to HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def on_transcript_click(self, event):
        """Handle single click on transcript - seek to that position"""
        # Get clicked position
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        
        # Find which segment was clicked
        for i in range(len(self.analysis_result)):
            seg_tag = f"seg_{i}"
            ranges = self.transcript_text.tag_ranges(seg_tag)
            
            for j in range(0, len(ranges), 2):
                start_idx = ranges[j]
                end_idx = ranges[j + 1]
                
                if self.transcript_text.compare(start_idx, "<=", index) and \
                   self.transcript_text.compare(index, "<=", end_idx):
                    # Seek to this segment
                    self.seek_to(self.analysis_result[i]['start'])
                    return
    
    def on_transcript_double_click(self, event):
        """Handle double click on transcript - toggle keep/remove"""
        # Get clicked position
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        
        # Find which segment was clicked
        for i in range(len(self.analysis_result)):
            seg_tag = f"seg_{i}"
            ranges = self.transcript_text.tag_ranges(seg_tag)
            
            for j in range(0, len(ranges), 2):
                start_idx = ranges[j]
                end_idx = ranges[j + 1]
                
                if self.transcript_text.compare(start_idx, "<=", index) and \
                   self.transcript_text.compare(index, "<=", end_idx):
                    # Toggle state
                    self.toggle_segment_state(i)
                    return "break"  # Prevent default selection behavior
        
        return "break"  # Prevent default selection behavior

    def toggle_segment_state(self, segment_index: int):
        """Toggle segment between keep and remove"""
        current_state = self.segment_states[segment_index]
        
        # Toggle: remove <-> keep
        if current_state == 'remove':
            new_state = 'keep'
        else:
            new_state = 'remove'
        
        self.segment_states[segment_index] = new_state
        
        # Save scroll position
        scroll_pos = self.transcript_text.yview()
        
        # Update transcript display
        self._populate_transcript()
        
        # Restore scroll position
        self.transcript_text.yview_moveto(scroll_pos[0])
        
        # Update statistics
        stats_text = self._calculate_statistics()
        self.stats_label.config(text=stats_text)
        
        # Redraw timeline
        self.draw_timeline()
    
    def _calculate_statistics(self) -> str:
        """Calculate and format statistics"""
        total_segments = len(self.analysis_result)
        remove_count = sum(1 for state in self.segment_states.values() if state == 'remove')
        
        # Calculate duration based on actual export segments (merged with tails)
        final_segments = self._get_adjusted_segments()
        keep_duration = sum(seg['end'] - seg['start'] for seg in final_segments)
        
        remove_percentage = (remove_count / total_segments * 100) if total_segments > 0 else 0
        
        return (
            f"📊 Total: {total_segments} segmentos | "
            f"✅ Final: {len(final_segments)} clips ({self._format_duration(keep_duration)}) | "
            f"❌ Remover: {remove_count} ({remove_percentage:.1f}%)"
        )
    
    def _get_adjusted_segments(self) -> List[Dict]:
        """Get list of segments to keep with tails applied and overlaps merged"""
        try:
            pre_tail = float(self.pre_tail.get())
        except ValueError:
            pre_tail = 0.0
            
        try:
            post_tail = float(self.post_tail.get())
        except ValueError:
            post_tail = 0.0
            
        # 1. Collect all keep segments with tails applied
        raw_segments = []
        for i, seg in enumerate(self.analysis_result):
            if self.segment_states[i] != 'remove':
                start = max(0, seg['start'] - pre_tail)
                end = min(self.video_duration, seg['end'] + post_tail)
                if end > start:
                    raw_segments.append({'start': start, 'end': end})
        
        if not raw_segments:
            return []
            
        # 2. Sort by start time
        raw_segments.sort(key=lambda x: x['start'])
        
        # 3. Merge overlaps
        merged_segments = []
        current_seg = raw_segments[0]
        
        for next_seg in raw_segments[1:]:
            # If next segment starts before (or at) current segment ends (plus small epsilon for float precision)
            if next_seg['start'] <= current_seg['end'] + 0.001:
                # Merge them
                current_seg['end'] = max(current_seg['end'], next_seg['end'])
            else:
                # No overlap
                merged_segments.append(current_seg)
                current_seg = next_seg
                
        merged_segments.append(current_seg)
        
        return merged_segments

    def _format_duration(self, seconds: float) -> str:
        """Format duration in human readable format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}h{minutes:02d}m"
        elif minutes > 0:
            return f"{minutes}m{secs:02d}s"
        else:
            return f"{secs}s"
    
    def load_video(self):
        """Load video with VLC"""
        if not VLC_AVAILABLE:
            return
        
        try:
            self.vlc_instance = vlc.Instance('--no-xlib')
            self.vlc_player = self.vlc_instance.media_player_new()
            
            media = self.vlc_instance.media_new(self.video_path)
            self.vlc_player.set_media(media)
            
            # Set video output to our panel
            if platform.system() == "Windows":
                self.vlc_player.set_hwnd(self.video_panel.winfo_id())
            elif platform.system() == "Linux":
                self.vlc_player.set_xwindow(self.video_panel.winfo_id())
            else:  # macOS
                self.vlc_player.set_nsobject(self.video_panel.winfo_id())
            
            # Play briefly to get duration, then pause
            self.vlc_player.play()
            self.root.after(500, self._get_duration_and_pause)
            
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao carregar vídeo:\n{e}")
    
    def _get_duration_and_pause(self):
        """Get video duration and pause"""
        if self.vlc_player:
            self.video_duration = self.vlc_player.get_length() / 1000.0  # Convert ms to seconds
            self.vlc_player.pause()
            self.is_playing = False
            self.draw_timeline()
    
    def toggle_play(self):
        """Toggle play/pause"""
        if not self.vlc_player:
            return
        
        if self.is_playing:
            self.vlc_player.pause()
            self.play_btn.config(text="▶️ Play")
            self.is_playing = False
        else:
            self.vlc_player.play()
            self.play_btn.config(text="⏸️ Pause")
            self.is_playing = True
    
    def seek_to(self, time_seconds: float):
        """Seek to specific time"""
        if not self.vlc_player:
            return
        
        time_ms = int(time_seconds * 1000)
        self.vlc_player.set_time(time_ms)
    
    def seek_relative(self, delta_seconds: float):
        """Seek relative to current position"""
        if not self.vlc_player:
            return
        
        current_ms = self.vlc_player.get_time()
        new_ms = max(0, current_ms + int(delta_seconds * 1000))
        self.vlc_player.set_time(new_ms)
    
    def update_position(self):
        """Update current position display"""
        if self.vlc_player:
            current_ms = self.vlc_player.get_time()
            if current_ms >= 0:
                self.current_time = current_ms / 1000.0
                
                current_str = self._format_timestamp(self.current_time)
                duration_str = self._format_timestamp(self.video_duration)
                self.time_label.config(text=f"{current_str} / {duration_str}")
                
                # Update timeline cursor
                self.draw_timeline()
        
        # Schedule next update
        self.root.after(100, self.update_position)
    
    def draw_timeline(self):
        """Draw timeline with segments"""
        self.timeline_canvas.delete("all")
        
        canvas_width = self.timeline_canvas.winfo_width()
        if canvas_width <= 1:
            canvas_width = 1000  # Default before window is shown
        
        canvas_height = 80
        timeline_height = 40
        timeline_y = 20
        
        if self.video_duration <= 0:
            return
        
        # Draw segments
        for i, seg in enumerate(self.analysis_result):
            start_x = (seg['start'] / self.video_duration) * canvas_width
            end_x = (seg['end'] / self.video_duration) * canvas_width
            
            # Color based on state
            state = self.segment_states[i]
            if state == 'remove':
                # Draw remove segments first (background)
                self.timeline_canvas.create_rectangle(
                    start_x, timeline_y,
                    end_x, timeline_y + timeline_height,
                    fill=COLOR_FLAGGED_REMOVE,
                    outline="",
                    width=0
                )
            
        # Draw Keep segments on top with tails
        try:
            pre_tail = float(self.pre_tail.get())
        except ValueError:
            pre_tail = 0.0
            
        try:
            post_tail = float(self.post_tail.get())
        except ValueError:
            post_tail = 0.0
            
        for i, seg in enumerate(self.analysis_result):
            state = self.segment_states[i]
            if state == 'remove':
                continue
                
            # It's a keep segment (manual or auto)
            if state == 'manually_toggled':
                color = COLOR_MANUALLY_TOGGLED
            else:
                color = COLOR_FLAGGED_KEEP
            
            # Apply tails
            seg_start = max(0, seg['start'] - pre_tail)
            seg_end = min(self.video_duration, seg['end'] + post_tail)
            
            start_x = (seg_start / self.video_duration) * canvas_width
            end_x = (seg_end / self.video_duration) * canvas_width
            
            # Draw rectangle
            self.timeline_canvas.create_rectangle(
                start_x, timeline_y,
                end_x, timeline_y + timeline_height,
                fill=color,
                outline="",
                width=0
            )
        
        # Draw current position cursor
        cursor_x = (self.current_time / self.video_duration) * canvas_width
        self.timeline_canvas.create_line(
            cursor_x, 0,
            cursor_x, canvas_height,
            fill="yellow",
            width=3
        )
    
    def on_timeline_click(self, event):
        """Seek when clicking on timeline"""
        if self.video_duration <= 0:
            return
        
        canvas_width = self.timeline_canvas.winfo_width()
        click_ratio = event.x / canvas_width
        seek_time = click_ratio * self.video_duration
        
        self.seek_to(seek_time)
    
    def render_video(self):
        """Render final video with selected segments"""
        # Confirm with user
        stats = self._calculate_statistics()
        response = messagebox.askyesno(
            "Renderizar Vídeo",
            f"Renderizar vídeo final?\n\n{stats}\n\n" +
            f"Isso pode levar algum tempo dependendo do tamanho do vídeo.\n" +
            f"O vídeo original será preservado."
        )
        
        if not response:
            return
        
        # Pause video
        if self.is_playing:
            self.toggle_play()
        
        # Get processed segments
        segments_to_keep = self._get_adjusted_segments()
        
        if not segments_to_keep:
            messagebox.showerror("Erro", "Nenhum segmento selecionado para manter!")
            return
        
        # Show progress window
        self.show_render_progress(segments_to_keep)
    
    def show_render_progress(self, segments_to_keep):
        """Show rendering progress dialog"""
        progress_window = tk.Toplevel(self.root)
        progress_window.title("Renderizando...")
        progress_window.geometry("500x200")
        progress_window.resizable(False, False)
        progress_window.transient(self.root)
        progress_window.grab_set()
        
        ttk.Label(
            progress_window,
            text="🎬 Renderizando Vídeo Final",
            font=("Segoe UI", 14, "bold")
        ).pack(pady=20)
        
        status_label = ttk.Label(
            progress_window,
            text="Iniciando...",
            font=("Segoe UI", 10)
        )
        status_label.pack(pady=10)
        
        progress_bar = ttk.Progressbar(
            progress_window,
            mode="indeterminate",
            length=400
        )
        progress_bar.pack(pady=10)
        progress_bar.start(10)
        
        def update_status(text):
            status_label.config(text=text)
        
        def render_thread():
            try:
                cutter = VideoCutter(self.video_path)
                output_path = cutter.cut_and_export(
                    segments_to_keep,
                    progress_callback=lambda msg: progress_window.after(0, lambda: update_status(msg))
                )
                
                progress_window.after(0, lambda: self.render_complete(progress_window, output_path))
                
            except Exception as e:
                progress_window.after(0, lambda: self.render_error(progress_window, str(e)))
        
        thread = threading.Thread(target=render_thread, daemon=True)
        thread.start()
    
    def render_complete(self, progress_window, output_path):
        """Handle successful render"""
        progress_window.destroy()
        
        messagebox.showinfo(
            "Sucesso!",
            f"Vídeo renderizado com sucesso!\n\n" +
            f"Salvo em:\n{output_path}"
        )
    
    def render_error(self, progress_window, error_msg):
        """Handle render error"""
        progress_window.destroy()
        
        messagebox.showerror(
            "Erro",
            f"Erro ao renderizar vídeo:\n\n{error_msg}"
        )


if __name__ == "__main__":
    # Test with dummy data
    dummy_analysis = [
        {'start': 0, 'end': 30, 'text': 'Intro do vídeo', 'should_remove': False, 'reason': '', 'confidence': 0.9},
        {'start': 30, 'end': 60, 'text': 'Gameplay legal', 'should_remove': False, 'reason': '', 'confidence': 0.9},
        {'start': 60, 'end': 90, 'text': 'Parte repetitiva', 'should_remove': True, 'reason': 'repetitive', 'confidence': 0.8},
    ]
    
    root = tk.Tk()
    app = TimelineEditorGUI(root, "test.mp4", dummy_analysis)
    root.mainloop()
