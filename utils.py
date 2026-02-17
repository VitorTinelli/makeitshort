import os
import subprocess
from pathlib import Path
from config import SUPPORTED_VIDEO_FORMATS


def check_ffmpeg():
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def validate_video_file(file_path):
    path = Path(file_path)
    
    if not path.exists():
        return False, f"File not found: {file_path}"
    
    if not path.is_file():
        return False, f"Not a file: {file_path}"
    
    if path.suffix.lower() not in SUPPORTED_VIDEO_FORMATS:
        return False, f"Unsupported format: {path.suffix}. Supported formats: {', '.join(SUPPORTED_VIDEO_FORMATS)}"
    
    return True, ""


def format_timestamp(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_timestamp_vtt(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    
    return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def get_output_path(video_path, output_format, custom_output=None):
    if custom_output:
        return custom_output
    
    video_path = Path(video_path)
    return str(video_path.with_suffix(f".{output_format}"))



def estimate_file_size(video_path):
    size_bytes = Path(video_path).stat().st_size
    return size_bytes / (1024 * 1024)


def get_video_duration(video_path):
    """Get video duration in seconds using ffprobe"""
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path)
        ]
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        return float(result.stdout)
    except Exception as e:
        print(f"Error getting video duration: {e}")
        return 0.0
