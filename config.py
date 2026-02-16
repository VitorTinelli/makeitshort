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
