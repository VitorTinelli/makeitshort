"""Shared utility functions for MakeItShort."""

import logging
import subprocess
from pathlib import Path
from typing import Tuple

from config import SUPPORTED_VIDEO_FORMATS

logger = logging.getLogger(__name__)


def check_ffmpeg() -> bool:
    """Return True if FFmpeg is available on the system PATH."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def validate_video_file(file_path: str) -> Tuple[bool, str]:
    """Validate that *file_path* points to a supported video file.

    Returns:
        (is_valid, error_message) tuple.
    """
    path = Path(file_path)

    if not path.exists():
        return False, f"File not found: {file_path}"

    if not path.is_file():
        return False, f"Not a file: {file_path}"

    if path.suffix.lower() not in SUPPORTED_VIDEO_FORMATS:
        supported = ", ".join(SUPPORTED_VIDEO_FORMATS)
        return False, f"Unsupported format: {path.suffix}. Supported: {supported}"

    return True, ""


def format_timestamp_hms(seconds: float) -> str:
    """Convert *seconds* to ``HH:MM:SS`` string (no milliseconds).

    This is the single source of truth for the HH:MM:SS format used in
    the AI analyzer, timeline editor, and logging.
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def format_timestamp_srt(seconds: float) -> str:
    """Convert *seconds* to SRT timestamp ``HH:MM:SS,mmm``."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_timestamp_vtt(seconds: float) -> str:
    """Convert *seconds* to WebVTT timestamp ``HH:MM:SS.mmm``."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def get_output_path(video_path: str, output_format: str, custom_output: str = None) -> str:
    """Build the output path for a transcription file."""
    if custom_output:
        return custom_output
    return str(Path(video_path).with_suffix(f".{output_format}"))


def estimate_file_size(video_path: str) -> float:
    """Return file size in megabytes."""
    size_bytes = Path(video_path).stat().st_size
    return size_bytes / (1024 * 1024)


def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using ffprobe.

    Uses ``CREATE_NO_WINDOW`` flag on Windows to prevent a console
    window from flashing during the subprocess call.
    """
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ]
        creation_flags = (
            subprocess.CREATE_NO_WINDOW
            if hasattr(subprocess, "CREATE_NO_WINDOW")
            else 0
        )
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            creationflags=creation_flags,
        )
        return float(result.stdout)
    except Exception as exc:
        logger.error("Failed to get video duration for '%s': %s", video_path, exc)
        return 0.0
