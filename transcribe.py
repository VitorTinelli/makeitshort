"""Video transcription using OpenAI Whisper."""

import json
import logging
from pathlib import Path
from typing import Dict, Optional

import whisper

from config import DEFAULT_LANGUAGE, DEFAULT_MODEL_SIZE, MODEL_CACHE_DIR
from utils import format_timestamp_srt, format_timestamp_vtt, get_output_path, validate_video_file

logger = logging.getLogger(__name__)

# Maps output format names to their corresponding save methods (set after class definition).
_FORMAT_DISPATCH: Dict[str, str] = {}


class VideoTranscriber:
    """Transcribe video files and save results in multiple formats."""

    def __init__(
        self,
        model_size: str = DEFAULT_MODEL_SIZE,
        language: Optional[str] = DEFAULT_LANGUAGE,
    ):
        self.model_size = model_size
        self.language = language if language != "auto" else None
        self.model = None

    def load_model(self) -> None:
        """Load the Whisper model onto the best available device."""
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info("Loading Whisper model '%s' on '%s'…", self.model_size, device)
        if device == "cpu":
            logger.warning(
                "CUDA unavailable — running on CPU. Install PyTorch with CUDA support for GPU acceleration."
            )

        kwargs = {"device": device}
        if MODEL_CACHE_DIR:
            kwargs["download_root"] = MODEL_CACHE_DIR

        self.model = whisper.load_model(self.model_size, **kwargs)
        logger.info("Model loaded successfully.")

    def transcribe(self, video_path: str, task: str = "transcribe", verbose: bool = True) -> dict:
        """Transcribe a video file and return the Whisper result dict."""
        is_valid, error_msg = validate_video_file(video_path)
        if not is_valid:
            raise ValueError(error_msg)

        if self.model is None:
            self.load_model()

        logger.info(
            "Transcribing '%s' | model=%s | language=%s",
            Path(video_path).name,
            self.model_size,
            self.language or "auto-detect",
        )

        options: Dict = {"task": task, "verbose": verbose}
        if self.language:
            options["language"] = self.language
        if self.language == "pt":
            options["initial_prompt"] = "Transcrição em português brasileiro."

        result = self.model.transcribe(video_path, **options)

        logger.info(
            "Transcription complete — detected language: %s",
            result.get("language", "unknown"),
        )
        return result

    # ------------------------------------------------------------------
    # Save helpers
    # ------------------------------------------------------------------

    def save_txt(self, result: dict, output_path: str) -> None:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result["text"].strip())
        logger.info("Saved TXT: %s", output_path)

    def save_srt(self, result: dict, output_path: str) -> None:
        with open(output_path, "w", encoding="utf-8") as f:
            for i, segment in enumerate(result["segments"], start=1):
                start = format_timestamp_srt(segment["start"])
                end = format_timestamp_srt(segment["end"])
                f.write(f"{i}\n{start} --> {end}\n{segment['text'].strip()}\n\n")
        logger.info("Saved SRT: %s", output_path)

    def save_vtt(self, result: dict, output_path: str) -> None:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            for segment in result["segments"]:
                start = format_timestamp_vtt(segment["start"])
                end = format_timestamp_vtt(segment["end"])
                f.write(f"{start} --> {end}\n{segment['text'].strip()}\n\n")
        logger.info("Saved VTT: %s", output_path)

    def save_json(self, result: dict, output_path: str) -> None:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        logger.info("Saved JSON: %s", output_path)

    def transcribe_and_save(
        self,
        video_path: str,
        output_format: str = "txt",
        output_path: str = None,
        task: str = "transcribe",
    ) -> str:
        """Transcribe and save in a single call. Returns the output path."""
        result = self.transcribe(video_path, task=task)

        if output_path is None:
            output_path = get_output_path(video_path, output_format)

        saver = _FORMAT_DISPATCH.get(output_format)
        if saver is None:
            raise ValueError(f"Unsupported format: {output_format}")
        getattr(self, saver)(result, output_path)

        return output_path


# Dispatch table mapping format names to save method names.
_FORMAT_DISPATCH = {
    "txt": "save_txt",
    "srt": "save_srt",
    "vtt": "save_vtt",
    "json": "save_json",
}
