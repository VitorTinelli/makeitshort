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

# Live to Video Feature Settings
OLLAMA_MODEL = "zai-org/glm-4.7-flash"  # Default Ollama model for AI analysis
OLLAMA_BASE_URL = "http://localhost:11434"  # Ollama server URL

# Timeline Editor Settings
TIMELINE_PREVIEW_WIDTH = 800
TIMELINE_PREVIEW_HEIGHT = 450
TIMELINE_SCRUBBER_HEIGHT = 100
TRANSCRIPT_PANEL_WIDTH = 400

# Video Export Settings
VIDEO_EXPORT_SUFFIX = "_edited"
VIDEO_CODEC = "copy"  # Use 'copy' for fast no-reencoding, or 'libx264' for reencoding
AUDIO_CODEC = "copy"  # Use 'copy' for fast no-reencoding, or 'aac' for reencoding

# Color Scheme for Timeline
COLOR_FLAGGED_REMOVE = "#ff4444"  # Red for AI flagged to remove
COLOR_FLAGGED_KEEP = "#44ff44"    # Green for AI flagged to keep
COLOR_NEUTRAL = "#ffffff"          # White for neutral
COLOR_MANUALLY_TOGGLED = "#ffaa00" # Orange for manually toggled
