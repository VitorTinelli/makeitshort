DEFAULT_LANGUAGE = "pt"
DEFAULT_MODEL_SIZE = "large"

MODEL_SIZES = ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]

OUTPUT_FORMATS = {
    "txt": "Plain Text",
    "srt": "SubRip Subtitle",
    "vtt": "WebVTT Subtitle",
    "json": "JSON with timestamps"
}

LANGUAGES = {
    "pt": "Portuguese",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese",
    "ru": "Russian",
    "ar": "Arabic",
    "hi": "Hindi",
    "auto": "Auto-detect"
}

MODEL_CACHE_DIR = None

SUPPORTED_VIDEO_FORMATS = [
    ".mp4", ".avi", ".mkv", ".mov", ".flv", 
    ".wmv", ".webm", ".m4v", ".mpg", ".mpeg"
]

AUDIO_SAMPLE_RATE = 16000

AI_MODEL = "zai-org/glm-4.7-flash"  # Default local AI model for analysis
AI_BASE_URL = "http://localhost:1234"  # Local AI server URL (e.g., LM Studio: http://localhost:1234/v1, Ollama: http://localhost:11434)

TIMELINE_PREVIEW_WIDTH = 800
TIMELINE_PREVIEW_HEIGHT = 450
TIMELINE_SCRUBBER_HEIGHT = 100
TRANSCRIPT_PANEL_WIDTH = 400

VIDEO_EXPORT_SUFFIX = "_edited"
VIDEO_CODEC = "copy"  # Use 'copy' for fast no-reencoding, or 'libx264' for reencoding
AUDIO_CODEC = "copy"  # Use 'copy' for fast no-reencoding, or 'aac' for reencoding

COLOR_FLAGGED_REMOVE = "#c0392b"
COLOR_FLAGGED_KEEP = "#27ae60"
COLOR_NEUTRAL = "#34344e"
COLOR_MANUALLY_TOGGLED = "#e67e22"
