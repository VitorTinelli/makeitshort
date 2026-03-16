"""Timeline editor for reviewing and adjusting AI-analysed video segments.

Provides a professional NLE-style dark interface with:
- Zoomable, scrollable timeline with time ruler
- Segment hover tooltips and right-click context menu
- Keyboard shortcuts (Space, Left/Right, Delete)
- Active-segment highlighting in the transcript panel
"""

import logging
import platform
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
from pathlib import Path
from typing import Dict, List, Optional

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
    COLOR_MANUALLY_TOGGLED,
)
from utils import format_timestamp_hms, get_video_duration
from video_cutter import VideoCutter
from theme import (
    apply_dark_theme,
    BG_DARK, BG_DARKEST, BG_PANEL, BG_ELEVATED, ACCENT_PRIMARY, ACCENT_TEAL,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    TIMELINE_BG, TIMELINE_PLAYHEAD, TIMELINE_RULER, TIMELINE_TICK,
    TRANSCRIPT_REMOVE_FG, TRANSCRIPT_KEEP_FG, TRANSCRIPT_TOGGLED_FG,
    TRANSCRIPT_TIMESTAMP_FG, TRANSCRIPT_ACTIVE_BG,
    FONT_BODY, FONT_SMALL, FONT_TINY,
    FONT_MONO_SMALL, PAD_SECTION, PAD_ELEMENT,
)

logger = logging.getLogger(__name__)

_MIN_ZOOM = 1.0
_MAX_ZOOM = 50.0
_ZOOM_STEP = 1.15
_TIMELINE_BAR_HEIGHT = 42
_TIMELINE_RULER_HEIGHT = 22
_TIMELINE_CANVAS_HEIGHT = _TIMELINE_BAR_HEIGHT + _TIMELINE_RULER_HEIGHT + 20


class TimelineEditorGUI:
    """Interactive timeline editor for reviewing AI segment flags."""

    def __init__(self, root: tk.Tk, video_path: str, analysis_result: List[Dict]):
        self.root = root
        self.root.title("Editor de Timeline — MakeItShort")

        apply_dark_theme(self.root)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(1440, screen_w - 80)
        win_h = min(920, screen_h - 80)
        self.root.geometry(f"{win_w}x{win_h}")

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

        self._zoom = 1.0
        self._scroll_offset = 0.0
        self._is_dragging_playhead = False
        self._hovered_segment: Optional[int] = None
        self._selected_segment: Optional[int] = None

        self._tooltip: Optional[tk.Toplevel] = None

        self._build_ui()
        self._load_video()
        self._update_position()
        self._bind_shortcuts()

    def _init_segment_states(self) -> None:
        for i, seg in enumerate(self.analysis_result):
            self.segment_states[i] = "remove" if seg["should_remove"] else "keep"


    def _build_ui(self) -> None:
        main = ttk.Frame(self.root)
        main.pack(fill=tk.BOTH, expand=True)

        title_bar = ttk.Frame(main, padding=(PAD_SECTION, PAD_ELEMENT))
        title_bar.pack(fill=tk.X)

        ttk.Label(title_bar, text="Editor de Timeline", style="Heading.TLabel").pack(side=tk.LEFT)
        ttk.Label(
            title_bar,
            text=Path(self.video_path).name,
            style="Muted.TLabel",
        ).pack(side=tk.LEFT, padx=(16, 0))

        content = ttk.Frame(main)
        content.pack(fill=tk.BOTH, expand=True, padx=PAD_ELEMENT, pady=(0, 4))

        self._build_transcript_panel(content)
        self._build_video_panel(content)

        self._build_timeline(main)

        self._build_action_bar(main)

        self.root.after(100, self._draw_timeline)


    def _build_transcript_panel(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(
            parent,
            text="  Transcrição  ·  Clique → navegar  ·  Duplo-clique → alternar  ·  Botão direito → menu  ",
            padding=PAD_ELEMENT,
        )
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 6))

        self.transcript_text = scrolledtext.ScrolledText(
            frame, width=48, wrap=tk.WORD,
            font=FONT_MONO_SMALL, cursor="hand2",
            bg=BG_DARKEST, fg=TEXT_PRIMARY,
            insertbackground=TEXT_PRIMARY,
            selectbackground=ACCENT_PRIMARY,
            relief="flat", borderwidth=0,
        )
        self.transcript_text.pack(fill=tk.BOTH, expand=True)
        self.transcript_text.bind("<Button-1>", self._on_transcript_click)
        self.transcript_text.bind("<Double-Button-1>", self._on_transcript_double_click)
        self.transcript_text.bind("<Button-3>", self._on_transcript_right_click)

        self._populate_transcript()


    def _build_video_panel(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="  Vídeo  ", padding=PAD_ELEMENT)
        frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        if VLC_AVAILABLE:
            self.video_panel = tk.Frame(
                frame, bg="black",
                width=TIMELINE_PREVIEW_WIDTH, height=TIMELINE_PREVIEW_HEIGHT,
            )
            self.video_panel.pack(fill=tk.BOTH, expand=True)
        else:
            ttk.Label(
                frame,
                text="python-vlc não instalado\nInstale com: pip install python-vlc",
                style="Danger.TLabel",
                font=FONT_BODY,
            ).pack(fill=tk.BOTH, expand=True)

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, pady=(8, 0))

        self.play_btn = ttk.Button(controls, text="▶  Play", command=self._toggle_play, width=10)
        self.play_btn.pack(side=tk.LEFT, padx=2)

        ttk.Button(controls, text="⏪ -10s", command=lambda: self._seek_relative(-10), width=8).pack(
            side=tk.LEFT, padx=2,
        )
        ttk.Button(controls, text="+10s ⏩", command=lambda: self._seek_relative(10), width=8).pack(
            side=tk.LEFT, padx=2,
        )

        self.time_label = ttk.Label(controls, text="00:00:00 / 00:00:00", style="Accent.TLabel")
        self.time_label.pack(side=tk.LEFT, padx=12)

        self.zoom_label = ttk.Label(controls, text="Zoom: 1.0×", style="Muted.TLabel")
        self.zoom_label.pack(side=tk.RIGHT, padx=6)


    def _build_timeline(self, parent: ttk.Frame) -> None:
        frame = ttk.LabelFrame(parent, text="  Timeline  ·  Scroll para mover  ·  Ctrl+Scroll para zoom  ", padding=6)
        frame.pack(fill=tk.X, padx=PAD_ELEMENT, pady=4)

        self.timeline_canvas = tk.Canvas(
            frame, height=_TIMELINE_CANVAS_HEIGHT,
            bg=TIMELINE_BG, highlightthickness=0,
        )
        self.timeline_canvas.pack(fill=tk.X)

        self.timeline_canvas.bind("<Button-1>", self._on_timeline_click)
        self.timeline_canvas.bind("<B1-Motion>", self._on_timeline_drag)
        self.timeline_canvas.bind("<ButtonRelease-1>", self._on_timeline_release)
        self.timeline_canvas.bind("<Motion>", self._on_timeline_hover)
        self.timeline_canvas.bind("<Leave>", self._on_timeline_leave)

        self.timeline_canvas.bind("<MouseWheel>", self._on_timeline_scroll)
        self.timeline_canvas.bind("<Control-MouseWheel>", self._on_timeline_zoom)


    def _build_action_bar(self, parent: ttk.Frame) -> None:
        bar = ttk.Frame(parent, padding=(PAD_ELEMENT, 6))
        bar.pack(fill=tk.X)

        stats_text = self._calculate_statistics()
        self.stats_label = ttk.Label(bar, text=stats_text, style="Muted.TLabel")
        self.stats_label.pack(side=tk.LEFT)

        ttk.Button(
            bar, text="Renderizar Vídeo Final",
            command=self._render_video, style="Success.TButton",
        ).pack(side=tk.RIGHT, padx=6)

        legend = ttk.Frame(bar)
        legend.pack(side=tk.RIGHT, padx=16)
        self._build_legend(legend)

        tail_frame = ttk.LabelFrame(bar, text="  Ajuste Fino (s)  ", padding=4)
        tail_frame.pack(side=tk.RIGHT, padx=8)
        ttk.Label(tail_frame, text="Pré:").pack(side=tk.LEFT, padx=2)
        pre_entry = ttk.Entry(tail_frame, textvariable=self.pre_tail, width=5)
        pre_entry.pack(side=tk.LEFT, padx=2)
        ttk.Label(tail_frame, text="Pós:").pack(side=tk.LEFT, padx=(8, 2))
        post_entry = ttk.Entry(tail_frame, textvariable=self.post_tail, width=5)
        post_entry.pack(side=tk.LEFT, padx=2)

    @staticmethod
    def _build_legend(parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Legenda:", style="Muted.TLabel").pack(side=tk.LEFT, padx=(0, 4))
        for color, label in [
            (COLOR_FLAGGED_REMOVE, "Remover"),
            (COLOR_FLAGGED_KEEP, "Manter"),
            (COLOR_MANUALLY_TOGGLED, "Alterado"),
        ]:
            swatch = tk.Canvas(parent, width=12, height=12, bg=color, highlightthickness=0)
            swatch.pack(side=tk.LEFT, padx=(4, 1))
            ttk.Label(parent, text=label, style="Muted.TLabel").pack(side=tk.LEFT, padx=(0, 8))


    def _populate_transcript(self) -> None:
        self.transcript_text.config(state=tk.NORMAL)
        self.transcript_text.delete(1.0, tk.END)

        self.transcript_text.tag_configure(
            "remove",
            foreground=TRANSCRIPT_REMOVE_FG,
            overstrike=True,
            font=FONT_MONO_SMALL,
        )
        self.transcript_text.tag_configure(
            "keep",
            foreground=TRANSCRIPT_KEEP_FG,
            font=FONT_MONO_SMALL,
        )
        self.transcript_text.tag_configure(
            "manually_toggled",
            foreground=TRANSCRIPT_TOGGLED_FG,
            font=(FONT_MONO_SMALL[0], FONT_MONO_SMALL[1], "bold"),
        )
        self.transcript_text.tag_configure(
            "timestamp",
            foreground=TRANSCRIPT_TIMESTAMP_FG,
            font=(FONT_MONO_SMALL[0], 8),
        )
        self.transcript_text.tag_configure(
            "active_segment",
            background=TRANSCRIPT_ACTIVE_BG,
        )

        for i, seg in enumerate(self.analysis_result):
            timestamp = format_timestamp_hms(seg["start"])
            self.transcript_text.insert(tk.END, f"[{timestamp}] ", "timestamp")

            state = self.segment_states[i]
            seg_tag = f"seg_{i}"
            self.transcript_text.insert(tk.END, f"{seg['text'].strip()}\n\n", (state, seg_tag))

        self.transcript_text.config(state=tk.DISABLED)

    def _highlight_active_segment(self) -> None:
        """Highlight the transcript segment that contains the current playhead."""
        self.transcript_text.tag_remove("active_segment", "1.0", tk.END)

        active_idx = self._find_segment_at_time(self.current_time)
        if active_idx is None:
            return

        tag = f"seg_{active_idx}"
        ranges = self.transcript_text.tag_ranges(tag)
        if len(ranges) >= 2:
            self.transcript_text.tag_add("active_segment", ranges[0], ranges[1])
            self.transcript_text.see(ranges[0])

    def _find_segment_at_time(self, time_sec: float) -> Optional[int]:
        """Return the segment index that contains *time_sec*, or None."""
        for i, seg in enumerate(self.analysis_result):
            if seg["start"] <= time_sec <= seg["end"]:
                return i
        return None

    def _find_segment_at_position(self, index: str) -> Optional[int]:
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
        seg_idx = self._find_segment_at_position(index)
        if seg_idx is not None:
            self._selected_segment = seg_idx
            self._seek_to(self.analysis_result[seg_idx]["start"])

    def _on_transcript_double_click(self, event: tk.Event) -> str:
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        seg_idx = self._find_segment_at_position(index)
        if seg_idx is not None:
            self._toggle_segment_state(seg_idx)
        return "break"

    def _on_transcript_right_click(self, event: tk.Event) -> None:
        index = self.transcript_text.index(f"@{event.x},{event.y}")
        seg_idx = self._find_segment_at_position(index)
        if seg_idx is None:
            return

        self._selected_segment = seg_idx
        menu = tk.Menu(self.root, tearoff=0, bg=BG_PANEL, fg=TEXT_PRIMARY,
                       activebackground=ACCENT_PRIMARY, activeforeground="#ffffff",
                       font=FONT_SMALL)

        current = self.segment_states[seg_idx]
        if current == "remove":
            menu.add_command(label="✓  Manter este segmento", command=lambda: self._set_segment_state(seg_idx, "keep"))
        else:
            menu.add_command(label="✗  Remover este segmento", command=lambda: self._set_segment_state(seg_idx, "remove"))

        menu.add_separator()
        menu.add_command(label="▶  Ir para este segmento", command=lambda: self._seek_to(self.analysis_result[seg_idx]["start"]))

        menu.tk_popup(event.x_root, event.y_root)

    def _set_segment_state(self, seg_idx: int, state: str) -> None:
        self.segment_states[seg_idx] = state
        self._refresh_after_toggle()

    def _toggle_segment_state(self, seg_idx: int) -> None:
        current = self.segment_states[seg_idx]
        self.segment_states[seg_idx] = "keep" if current == "remove" else "remove"
        self._refresh_after_toggle()

    def _refresh_after_toggle(self) -> None:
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
            f"Total: {total} segmentos  ·  "
            f"Final: {len(final_segments)} clips ({self._format_duration(keep_duration)})  ·  "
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
            self.play_btn.config(text="▶  Play")
        else:
            self.vlc_player.play()
            self.play_btn.config(text="⏸  Pause")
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
                    text=f"{format_timestamp_hms(self.current_time)} / {format_timestamp_hms(self.video_duration)}",
                )
                self._draw_timeline()
                self._highlight_active_segment()

        self.root.after(150, self._update_position)


    def _bind_shortcuts(self) -> None:
        self.root.bind("<space>", lambda _e: self._toggle_play())
        self.root.bind("<Left>", lambda _e: self._seek_relative(-5))
        self.root.bind("<Right>", lambda _e: self._seek_relative(5))
        self.root.bind("<Delete>", lambda _e: self._delete_selected())
        self.root.bind("<Escape>", lambda _e: self._deselect())

    def _delete_selected(self) -> None:
        if self._selected_segment is not None:
            self._toggle_segment_state(self._selected_segment)

    def _deselect(self) -> None:
        self._selected_segment = None


    def _time_to_x(self, time_sec: float, canvas_width: int) -> float:
        """Convert a time value to an x-pixel on the canvas considering zoom/scroll."""
        total_width = canvas_width * self._zoom
        return (time_sec / self.video_duration) * total_width - self._scroll_offset

    def _x_to_time(self, x: float, canvas_width: int) -> float:
        """Convert an x-pixel on the canvas back to a time value."""
        total_width = canvas_width * self._zoom
        return ((x + self._scroll_offset) / total_width) * self.video_duration

    def _draw_timeline(self) -> None:
        c = self.timeline_canvas
        c.delete("all")

        canvas_width = c.winfo_width()
        if canvas_width <= 1:
            canvas_width = 1200

        if self.video_duration <= 0:
            return

        bar_y = _TIMELINE_RULER_HEIGHT + 4
        bar_h = _TIMELINE_BAR_HEIGHT

        self._draw_ruler(c, canvas_width)

        x_start = self._time_to_x(0, canvas_width)
        x_end = self._time_to_x(self.video_duration, canvas_width)
        c.create_rectangle(
            max(0, x_start), bar_y, min(canvas_width, x_end), bar_y + bar_h,
            fill=TIMELINE_RULER, outline="",
        )

        for i, seg in enumerate(self.analysis_result):
            if self.segment_states[i] != "remove":
                continue
            x0 = self._time_to_x(seg["start"], canvas_width)
            x1 = self._time_to_x(seg["end"], canvas_width)
            if x1 < 0 or x0 > canvas_width:
                continue
            c.create_rectangle(
                max(0, x0), bar_y, min(canvas_width, x1), bar_y + bar_h,
                fill=COLOR_FLAGGED_REMOVE, outline="",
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

            x0 = self._time_to_x(seg_start, canvas_width)
            x1 = self._time_to_x(seg_end, canvas_width)
            if x1 < 0 or x0 > canvas_width:
                continue

            if i == self._hovered_segment:
                c.create_rectangle(
                    max(0, x0) - 1, bar_y - 2, min(canvas_width, x1) + 1, bar_y + bar_h + 2,
                    fill="", outline=ACCENT_TEAL, width=2,
                )

            c.create_rectangle(
                max(0, x0), bar_y, min(canvas_width, x1), bar_y + bar_h,
                fill=color, outline="",
            )

        cursor_x = self._time_to_x(self.current_time, canvas_width)
        if 0 <= cursor_x <= canvas_width:
            c.create_line(
                cursor_x, 0, cursor_x, bar_y + bar_h + 8,
                fill=TIMELINE_PLAYHEAD, width=2,
            )
            c.create_polygon(
                cursor_x - 6, 0,
                cursor_x + 6, 0,
                cursor_x, 10,
                fill=TIMELINE_PLAYHEAD, outline="",
            )

    def _draw_ruler(self, canvas: tk.Canvas, canvas_width: int) -> None:
        """Draw time tick marks along the top of the timeline."""
        visible_duration = self.video_duration / self._zoom
        if visible_duration > 3600:
            tick_interval = 600
        elif visible_duration > 600:
            tick_interval = 120
        elif visible_duration > 120:
            tick_interval = 30
        elif visible_duration > 30:
            tick_interval = 10
        else:
            tick_interval = 2

        t = 0.0
        while t <= self.video_duration:
            x = self._time_to_x(t, canvas_width)
            if 0 <= x <= canvas_width:
                is_major = int(t) % (tick_interval * 5) == 0 if tick_interval <= 10 else int(t) % (tick_interval * 2) == 0
                tick_h = _TIMELINE_RULER_HEIGHT if is_major else _TIMELINE_RULER_HEIGHT // 2
                color = TEXT_SECONDARY if is_major else TIMELINE_TICK

                canvas.create_line(x, _TIMELINE_RULER_HEIGHT - tick_h, x, _TIMELINE_RULER_HEIGHT, fill=color, width=1)

                if is_major:
                    canvas.create_text(
                        x, _TIMELINE_RULER_HEIGHT - tick_h - 2,
                        text=format_timestamp_hms(t), fill=TEXT_MUTED,
                        font=FONT_TINY, anchor="s",
                    )
            t += tick_interval


    def _on_timeline_click(self, event: tk.Event) -> None:
        if self.video_duration <= 0:
            return
        canvas_width = self.timeline_canvas.winfo_width()
        time_sec = self._x_to_time(event.x, canvas_width)
        time_sec = max(0, min(time_sec, self.video_duration))
        self._seek_to(time_sec)
        self._is_dragging_playhead = True

    def _on_timeline_drag(self, event: tk.Event) -> None:
        if not self._is_dragging_playhead or self.video_duration <= 0:
            return
        canvas_width = self.timeline_canvas.winfo_width()
        time_sec = self._x_to_time(event.x, canvas_width)
        time_sec = max(0, min(time_sec, self.video_duration))
        self._seek_to(time_sec)

    def _on_timeline_release(self, _event: tk.Event) -> None:
        self._is_dragging_playhead = False

    def _on_timeline_hover(self, event: tk.Event) -> None:
        if self.video_duration <= 0:
            return
        canvas_width = self.timeline_canvas.winfo_width()
        time_sec = self._x_to_time(event.x, canvas_width)

        hovered = self._find_segment_at_time(time_sec)
        if hovered != self._hovered_segment:
            self._hovered_segment = hovered
            self._draw_timeline()

        if hovered is not None:
            seg = self.analysis_result[hovered]
            state_label = "REMOVER" if self.segment_states[hovered] == "remove" else "MANTER"
            text = (
                f"{format_timestamp_hms(seg['start'])} → {format_timestamp_hms(seg['end'])}  [{state_label}]\n"
                f"{seg['text'][:80].strip()}"
            )
            self._show_tooltip(event, text)
        else:
            self._hide_tooltip()

    def _on_timeline_leave(self, _event: tk.Event) -> None:
        self._hovered_segment = None
        self._hide_tooltip()
        self._draw_timeline()

    def _on_timeline_scroll(self, event: tk.Event) -> None:
        """Pan the timeline left/right."""
        canvas_width = self.timeline_canvas.winfo_width()
        total_width = canvas_width * self._zoom
        scroll_amount = 40

        if event.delta > 0:
            self._scroll_offset = max(0, self._scroll_offset - scroll_amount)
        else:
            max_offset = total_width - canvas_width
            self._scroll_offset = min(max(0, max_offset), self._scroll_offset + scroll_amount)

        self._draw_timeline()

    def _on_timeline_zoom(self, event: tk.Event) -> None:
        """Zoom the timeline centered on the mouse cursor."""
        canvas_width = self.timeline_canvas.winfo_width()
        mouse_time = self._x_to_time(event.x, canvas_width)

        if event.delta > 0:
            self._zoom = min(_MAX_ZOOM, self._zoom * _ZOOM_STEP)
        else:
            self._zoom = max(_MIN_ZOOM, self._zoom / _ZOOM_STEP)

        total_width = canvas_width * self._zoom
        new_x = (mouse_time / self.video_duration) * total_width
        self._scroll_offset = max(0, new_x - event.x)

        max_offset = total_width - canvas_width
        self._scroll_offset = min(max(0, max_offset), self._scroll_offset)

        self.zoom_label.config(text=f"Zoom: {self._zoom:.1f}×")
        self._draw_timeline()


    def _show_tooltip(self, event: tk.Event, text: str) -> None:
        self._hide_tooltip()
        self._tooltip = tk.Toplevel(self.root)
        self._tooltip.wm_overrideredirect(True)
        self._tooltip.configure(bg=BG_ELEVATED)

        label = tk.Label(
            self._tooltip, text=text,
            bg=BG_ELEVATED, fg=TEXT_PRIMARY,
            font=FONT_TINY, justify="left",
            padx=8, pady=4,
        )
        label.pack()

        x = event.x_root + 12
        y = event.y_root - 40
        self._tooltip.wm_geometry(f"+{x}+{y}")

    def _hide_tooltip(self) -> None:
        if self._tooltip:
            self._tooltip.destroy()
            self._tooltip = None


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
        pw = tk.Toplevel(self.root)
        pw.title("Renderizando…")
        pw.geometry("520x220")
        pw.resizable(False, False)
        pw.transient(self.root)
        pw.grab_set()
        pw.configure(bg=BG_DARK)

        ttk.Label(pw, text="Renderizando Vídeo Final", style="Heading.TLabel").pack(pady=20)

        status_label = ttk.Label(pw, text="Iniciando…", style="Muted.TLabel")
        status_label.pack(pady=8)

        progress_bar = ttk.Progressbar(pw, mode="indeterminate", length=420)
        progress_bar.pack(pady=8)
        progress_bar.start(10)

        def update_status(text: str) -> None:
            status_label.config(text=text)

        def render_thread() -> None:
            try:
                cutter = VideoCutter(self.video_path)
                output_path = cutter.cut_and_export(
                    segments_to_keep,
                    progress_callback=lambda msg: pw.after(0, lambda: update_status(msg)),
                )
                pw.after(0, lambda: self._on_render_complete(pw, output_path))
            except Exception as exc:
                err_msg = str(exc)
                logger.error("Render failed: %s", err_msg)
                pw.after(0, lambda e=err_msg: self._on_render_error(pw, e))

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
        {"start": 0, "end": 30, "text": "Intro do vídeo com gameplay", "should_remove": False, "reason": "", "confidence": 0.9},
        {"start": 30, "end": 60, "text": "Gameplay legal com comentários", "should_remove": False, "reason": "", "confidence": 0.9},
        {"start": 60, "end": 90, "text": "Parte repetitiva sem ação", "should_remove": True, "reason": "repetitive", "confidence": 0.8},
        {"start": 90, "end": 130, "text": "Boss fight épica com reação", "should_remove": False, "reason": "", "confidence": 0.95},
        {"start": 130, "end": 160, "text": "[Silêncio]", "should_remove": True, "reason": "silence", "confidence": 1.0},
        {"start": 160, "end": 200, "text": "Comentários sobre o jogo muito engraçados", "should_remove": False, "reason": "", "confidence": 0.9},
        {"start": 200, "end": 250, "text": "Conversando com chat sobre estratégia", "should_remove": False, "reason": "", "confidence": 0.85},
        {"start": 250, "end": 300, "text": "Intervalo técnico do jogador", "should_remove": True, "reason": "away", "confidence": 0.9},
    ]

    root = tk.Tk()
    TimelineEditorGUI(root, "test.mp4", dummy_analysis)
    root.mainloop()
