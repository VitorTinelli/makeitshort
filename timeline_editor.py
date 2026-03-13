"""Timeline editor for reviewing and adjusting AI-analysed video segments."""

import logging
import platform
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from pathlib import Path
from typing import Dict, List

try:
    import vlc
    VLC_AVAILABLE = True
except ImportError:
    VLC_AVAILABLE = False

from config import (
    TIMELINE_PREVIEW_WIDTH,
    TIMELINE_PREVIEW_HEIGHT,
    COLOR_FLAGGED_REMOVE,
    COLOR_FLAGGED_KEEP,
    COLOR_NEUTRAL,
    COLOR_MANUALLY_TOGGLED,
)
from utils import format_timestamp_hms, get_video_duration
from video_cutter import VideoCutter

logger = logging.getLogger(__name__)


class TimelineEditorGUI:
    """Interactive timeline editor for reviewing AI segment flags."""

    def __init__(self, root: tk.Tk, video_path: str, analysis_result: List[Dict]):
        self.root = root
        self.root.title("Editor de Timeline - MakeItShort")

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = min(1400, screen_width - 100)
        window_height = min(900, screen_height - 100)
        self.root.geometry(f"{window_width}x{window_height}")

        self.video_path = video_path
        self.analysis_result = analysis_result

        self.vlc_instance = None
        self.vlc_player = None

        self.video_duration = get_video_duration(video_path)
        if self.video_duration <= 0 and self.analysis_result:
            self.video_duration = self.analysis_result[-1]["end"] + 1.0

        self.is_playing = False
        self.current_time = 0.0

        self.pre_tail = tk.DoubleVar(value=0.0)
        self.post_tail = tk.DoubleVar(value=0.0)
        self.pre_tail.trace_add("write", lambda *_: self._draw_timeline())
        self.post_tail.trace_add("write", lambda *_: self._draw_timeline())

        self.segment_states: Dict[int, str] = {}
        self._init_segment_states()

        self._build_ui()
        self._load_video()
        self._update_position()



    def _init_segment_states(self) -> None:
        for i, seg in enumerate(self.analysis_result):
            self.segment_states[i] = "remove" if seg["should_remove"] else "keep"



    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        title_frame = ttk.Frame(main_frame, padding="10")
        title_frame.pack(fill=tk.X)

        ttk.Label(title_frame, text="Editor de Timeline", font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)
        ttk.Label(
            title_frame,
            text=f"{Path(self.video_path).name}",
            font=("Segoe UI", 10),
            foreground="gray",
        ).pack(side=tk.LEFT, padx=(20, 0))

        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self._build_transcript_panel(content_frame)
        self._build_video_panel(content_frame)

        self._build_timeline(main_frame)
        self._build_action_bar(main_frame)

        self.root.after(100, self._draw_timeline)

    def _build_transcript_panel(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent,
            text="Transcrição (Clique para navegar, Duplo-clique para alternar)",
            padding="10",
        )
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 5))

        self.transcript_text = scrolledtext.ScrolledText(
            frame, width=50, wrap=tk.WORD, font=("Consolas", 9), cursor="hand2"
        )
        self.transcript_text.pack(fill=tk.BOTH, expand=True)
        self.transcript_text.bind("<Button-1>", self._on_transcript_click)
        self.transcript_text.bind("<Double-Button-1>", self._on_transcript_double_click)

        self._populate_transcript()

    def _build_video_panel(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="Vídeo", padding="10")
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        if VLC_AVAILABLE:
            bg_color = "black"
            if platform.system() == "Windows":
                self.video_panel = tk.Frame(
                    frame, bg=bg_color, width=TIMELINE_PREVIEW_WIDTH, height=TIMELINE_PREVIEW_HEIGHT
                )
            else:
                self.video_panel = tk.Frame(frame, bg=bg_color)
            self.video_panel.pack(fill=tk.BOTH, expand=True)
        else:
            ttk.Label(
                frame,
                text="python-vlc não instalado\nInstale com: pip install python-vlc",
                font=("Segoe UI", 12),
                foreground="red",
            ).pack(fill=tk.BOTH, expand=True)

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, pady=(10, 0))

        self.play_btn = ttk.Button(controls, text="Play", command=self._toggle_play)
        self.play_btn.pack(side=tk.LEFT, padx=2)
        ttk.Button(controls, text="-10s", command=lambda: self._seek_relative(-10)).pack(side=tk.LEFT, padx=2)
        ttk.Button(controls, text="+10s", command=lambda: self._seek_relative(10)).pack(side=tk.LEFT, padx=2)

        self.time_label = ttk.Label(controls, text="00:00:00 / 00:00:00")
        self.time_label.pack(side=tk.LEFT, padx=10)

    def _build_timeline(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="Timeline", padding="10")
        frame.pack(fill=tk.X, padx=10, pady=5)

        self.timeline_canvas = tk.Canvas(frame, height=80, bg="white")
        self.timeline_canvas.pack(fill=tk.X)
        self.timeline_canvas.bind("<Button-1>", self._on_timeline_click)

    def _build_action_bar(self, parent: ttk.Frame) -> None:
        action_frame = ttk.Frame(parent, padding="10")
        action_frame.pack(fill=tk.X)

        stats_text = self._calculate_statistics()
        self.stats_label = ttk.Label(action_frame, text=stats_text, font=("Segoe UI", 9))
        self.stats_label.pack(side=tk.LEFT)

        ttk.Button(action_frame, text="Renderizar Vídeo Final", command=self._render_video).pack(
            side=tk.RIGHT, padx=5
        )

        legend_frame = ttk.Frame(action_frame)
        legend_frame.pack(side=tk.RIGHT, padx=20)
        self._build_legend(legend_frame)

        tail_frame = ttk.LabelFrame(action_frame, text="Ajuste Fino (Cortes)", padding="5")
        tail_frame.pack(side=tk.RIGHT, padx=10)
        ttk.Label(tail_frame, text="Pré (s):").pack(side=tk.LEFT, padx=2)
        ttk.Entry(tail_frame, textvariable=self.pre_tail, width=5).pack(side=tk.LEFT, padx=2)
        ttk.Label(tail_frame, text="Pós (s):").pack(side=tk.LEFT, padx=(10, 2))
        ttk.Entry(tail_frame, textvariable=self.post_tail, width=5).pack(side=tk.LEFT, padx=2)

    @staticmethod
    def _build_legend(parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Legenda: ", font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
        for color, label in [(COLOR_FLAGGED_REMOVE, "Remover"), (COLOR_FLAGGED_KEEP, "Manter")]:
            tk.Canvas(parent, width=15, height=15, bg=color, highlightthickness=1).pack(side=tk.LEFT, padx=(5, 2))
            ttk.Label(parent, text=label, font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(0, 10))



    def _populate_transcript(self) -> None:
        self.transcript_text.config(state=tk.NORMAL)
        self.transcript_text.delete(1.0, tk.END)

        self.transcript_text.tag_configure("remove", foreground=COLOR_FLAGGED_REMOVE, font=("Consolas", 9, "bold"))
        self.transcript_text.tag_configure("keep", foreground=COLOR_FLAGGED_KEEP)
        self.transcript_text.tag_configure(
            "manually_toggled", foreground=COLOR_MANUALLY_TOGGLED, font=("Consolas", 9, "bold")
        )
        self.transcript_text.tag_configure("timestamp", foreground="blue", font=("Consolas", 8))

        for i, seg in enumerate(self.analysis_result):
            timestamp = format_timestamp_hms(seg["start"])
            self.transcript_text.insert(tk.END, f"[{timestamp}] ", "timestamp")

            state = self.segment_states[i]
            seg_tag = f"seg_{i}"
            self.transcript_text.insert(tk.END, f"{seg['text'].strip()}\n\n", (state, seg_tag))

        self.transcript_text.config(state=tk.DISABLED)

    def _find_segment_at_position(self, index: str) -> int | None:
        """Return the segment index at the text widget *index*, or None."""
        for i in range(len(self.analysis_result)):
            ranges = self.transcript_text.tag_ranges(f"seg_{i}")
            for j in range(0, len(ranges), 2):
                if (
                    self.transcript_text.compare(ranges[j], "<=", index)
                    and self.transcript_text.compare(index, "<=", ranges[j + 1])
                ):
                    return i
        return None

    def _on_transcript_click(self, event: tk.Event) -> None:
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        seg_index = self._find_segment_at_position(index)
        if seg_index is not None:
            self._seek_to(self.analysis_result[seg_index]["start"])

    def _on_transcript_double_click(self, event: tk.Event) -> str:
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        seg_index = self._find_segment_at_position(index)
        if seg_index is not None:
            self._toggle_segment_state(seg_index)
        return "break"

    def _toggle_segment_state(self, segment_index: int) -> None:
        current = self.segment_states[segment_index]
        self.segment_states[segment_index] = "keep" if current == "remove" else "remove"

        scroll_pos = self.transcript_text.yview()
        self._populate_transcript()
        self.transcript_text.yview_moveto(scroll_pos[0])

        self.stats_label.config(text=self._calculate_statistics())
        self._draw_timeline()



    def _calculate_statistics(self) -> str:
        total = len(self.analysis_result)
        remove_count = sum(1 for s in self.segment_states.values() if s == "remove")

        final_segments = self._get_adjusted_segments()
        keep_duration = sum(seg["end"] - seg["start"] for seg in final_segments)
        remove_pct = (remove_count / total * 100) if total else 0

        return (
            f"Total: {total} segmentos | "
            f"Final: {len(final_segments)} clips ({self._format_duration(keep_duration)}) | "
            f"Remover: {remove_count} ({remove_pct:.1f}%)"
        )

    def _get_adjusted_segments(self) -> List[Dict]:
        """Collect keep-segments with tail offsets applied, then merge overlaps."""
        try:
            pre = float(self.pre_tail.get())
        except ValueError:
            pre = 0.0
        try:
            post = float(self.post_tail.get())
        except ValueError:
            post = 0.0

        raw: List[Dict] = []
        for i, seg in enumerate(self.analysis_result):
            if self.segment_states[i] == "remove":
                continue
            start = max(0.0, seg["start"] - pre)
            end = min(self.video_duration, seg["end"] + post)
            if end > start:
                raw.append({"start": start, "end": end})

        if not raw:
            return []

        raw.sort(key=lambda s: s["start"])

        merged: List[Dict] = [raw[0]]
        for seg in raw[1:]:
            if seg["start"] <= merged[-1]["end"] + 0.001:
                merged[-1]["end"] = max(merged[-1]["end"], seg["end"])
            else:
                merged.append(seg)

        return merged

    @staticmethod
    def _format_duration(seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        if hours > 0:
            return f"{hours}h{minutes:02d}m"
        if minutes > 0:
            return f"{minutes}m{secs:02d}s"
        return f"{secs}s"



    def _load_video(self) -> None:
        if not VLC_AVAILABLE:
            return

        try:
            self.vlc_instance = vlc.Instance("--no-xlib")
            self.vlc_player = self.vlc_instance.media_player_new()
            media = self.vlc_instance.media_new(self.video_path)
            self.vlc_player.set_media(media)

            system = platform.system()
            if system == "Windows":
                self.vlc_player.set_hwnd(self.video_panel.winfo_id())
            elif system == "Linux":
                self.vlc_player.set_xwindow(self.video_panel.winfo_id())
            else:
                self.vlc_player.set_nsobject(self.video_panel.winfo_id())

            self.vlc_player.play()
            self.root.after(500, self._sync_duration_and_pause)

        except Exception as exc:
            logger.error("Failed to load video: %s", exc)
            messagebox.showerror("Erro", f"Erro ao carregar vídeo:\n{exc}")

    def _sync_duration_and_pause(self) -> None:
        """Retrieve the real duration from VLC, then pause."""
        if self.vlc_player:
            self.video_duration = self.vlc_player.get_length() / 1000.0
            self.vlc_player.pause()
            self.is_playing = False
            self._draw_timeline()

    def _toggle_play(self) -> None:
        if not self.vlc_player:
            return
        if self.is_playing:
            self.vlc_player.pause()
            self.play_btn.config(text="Play")
        else:
            self.vlc_player.play()
            self.play_btn.config(text="Pause")
        self.is_playing = not self.is_playing

    def _seek_to(self, time_seconds: float) -> None:
        if self.vlc_player:
            self.vlc_player.set_time(int(time_seconds * 1000))

    def _seek_relative(self, delta_seconds: float) -> None:
        if not self.vlc_player:
            return
        current_ms = self.vlc_player.get_time()
        self.vlc_player.set_time(max(0, current_ms + int(delta_seconds * 1000)))

    def _update_position(self) -> None:
        if self.vlc_player:
            current_ms = self.vlc_player.get_time()
            if current_ms >= 0:
                self.current_time = current_ms / 1000.0
                self.time_label.config(
                    text=f"{format_timestamp_hms(self.current_time)} / {format_timestamp_hms(self.video_duration)}"
                )
                self._draw_timeline()

        self.root.after(100, self._update_position)



    def _draw_timeline(self) -> None:
        self.timeline_canvas.delete("all")

        canvas_width = self.timeline_canvas.winfo_width()
        if canvas_width <= 1:
            canvas_width = 1000

        timeline_height = 40
        timeline_y = 20
        canvas_height = 80

        if self.video_duration <= 0:
            return


        for i, seg in enumerate(self.analysis_result):
            if self.segment_states[i] != "remove":
                continue
            x0 = (seg["start"] / self.video_duration) * canvas_width
            x1 = (seg["end"] / self.video_duration) * canvas_width
            self.timeline_canvas.create_rectangle(
                x0, timeline_y, x1, timeline_y + timeline_height,
                fill=COLOR_FLAGGED_REMOVE, outline="", width=0,
            )

        try:
            pre = float(self.pre_tail.get())
        except ValueError:
            pre = 0.0
        try:
            post = float(self.post_tail.get())
        except ValueError:
            post = 0.0


        for i, seg in enumerate(self.analysis_result):
            state = self.segment_states[i]
            if state == "remove":
                continue

            color = COLOR_MANUALLY_TOGGLED if state == "manually_toggled" else COLOR_FLAGGED_KEEP
            seg_start = max(0.0, seg["start"] - pre)
            seg_end = min(self.video_duration, seg["end"] + post)

            x0 = (seg_start / self.video_duration) * canvas_width
            x1 = (seg_end / self.video_duration) * canvas_width
            self.timeline_canvas.create_rectangle(
                x0, timeline_y, x1, timeline_y + timeline_height,
                fill=color, outline="", width=0,
            )

        cursor_x = (self.current_time / self.video_duration) * canvas_width
        self.timeline_canvas.create_line(cursor_x, 0, cursor_x, canvas_height, fill="yellow", width=3)

    def _on_timeline_click(self, event: tk.Event) -> None:
        if self.video_duration <= 0:
            return
        ratio = event.x / self.timeline_canvas.winfo_width()
        self._seek_to(ratio * self.video_duration)



    def _render_video(self) -> None:
        stats = self._calculate_statistics()
        if not messagebox.askyesno(
            "Renderizar Vídeo",
            f"Renderizar vídeo final?\n\n{stats}\n\n"
            "Isso pode levar algum tempo dependendo do tamanho do vídeo.\n"
            "O vídeo original será preservado.",
        ):
            return

        if self.is_playing:
            self._toggle_play()

        segments_to_keep = self._get_adjusted_segments()
        if not segments_to_keep:
            messagebox.showerror("Erro", "Nenhum segmento selecionado para manter!")
            return

        self._show_render_progress(segments_to_keep)

    def _show_render_progress(self, segments_to_keep: List[Dict]) -> None:
        progress_window = tk.Toplevel(self.root)
        progress_window.title("Renderizando...")
        progress_window.geometry("500x200")
        progress_window.resizable(False, False)
        progress_window.transient(self.root)
        progress_window.grab_set()

        ttk.Label(
            progress_window, text="Renderizando Vídeo Final", font=("Segoe UI", 14, "bold")
        ).pack(pady=20)

        status_label = ttk.Label(progress_window, text="Iniciando…", font=("Segoe UI", 10))
        status_label.pack(pady=10)

        progress_bar = ttk.Progressbar(progress_window, mode="indeterminate", length=400)
        progress_bar.pack(pady=10)
        progress_bar.start(10)

        def update_status(text: str) -> None:
            status_label.config(text=text)

        def render_thread() -> None:
            try:
                cutter = VideoCutter(self.video_path)
                output_path = cutter.cut_and_export(
                    segments_to_keep,
                    progress_callback=lambda msg: progress_window.after(0, lambda: update_status(msg)),
                )
                progress_window.after(0, lambda: self._on_render_complete(progress_window, output_path))
            except Exception as exc:
                logger.error("Render failed: %s", exc)
                progress_window.after(0, lambda: self._on_render_error(progress_window, str(exc)))

        threading.Thread(target=render_thread, daemon=True).start()

    @staticmethod
    def _on_render_complete(progress_window: tk.Toplevel, output_path: str) -> None:
        progress_window.destroy()
        messagebox.showinfo("Sucesso!", f"Vídeo renderizado com sucesso!\n\nSalvo em:\n{output_path}")

    @staticmethod
    def _on_render_error(progress_window: tk.Toplevel, error_msg: str) -> None:
        progress_window.destroy()
        messagebox.showerror("Erro", f"Erro ao renderizar vídeo:\n\n{error_msg}")


if __name__ == "__main__":
    dummy_analysis = [
        {"start": 0, "end": 30, "text": "Intro do vídeo", "should_remove": False, "reason": "", "confidence": 0.9},
        {"start": 30, "end": 60, "text": "Gameplay legal", "should_remove": False, "reason": "", "confidence": 0.9},
        {"start": 60, "end": 90, "text": "Parte repetitiva", "should_remove": True, "reason": "repetitive", "confidence": 0.8},
    ]

    root = tk.Tk()
    TimelineEditorGUI(root, "test.mp4", dummy_analysis)
    root.mainloop()
