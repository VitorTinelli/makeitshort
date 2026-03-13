"""Video cutting and concatenation using FFmpeg."""

import logging
import subprocess
from pathlib import Path
from typing import Callable, Dict, List, Optional

from config import AUDIO_CODEC, VIDEO_CODEC, VIDEO_EXPORT_SUFFIX

logger = logging.getLogger(__name__)


def _subprocess_creation_flags() -> int:
    """Return ``CREATE_NO_WINDOW`` on Windows to suppress console popups."""
    return subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0


class VideoCutter:
    """Handles video cutting and concatenation using FFmpeg."""

    def __init__(self, video_path: str):
        self.video_path = Path(video_path)
        self.temp_dir = self.video_path.parent / "temp_segments"

    def cut_and_export(
        self,
        segments_to_keep: List[Dict],
        output_path: str = None,
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Cut and concatenate *segments_to_keep* into a single output video.

        Returns:
            Path to the output video file.
        """
        if not output_path:
            output_path = self.video_path.with_stem(
                self.video_path.stem + VIDEO_EXPORT_SUFFIX
            )

        output_path = Path(output_path)

        try:
            self.temp_dir.mkdir(exist_ok=True)

            if progress_callback:
                progress_callback("Extraindo segmentos do vídeo…")
            segment_files = self._extract_segments(segments_to_keep, progress_callback)

            if not segment_files:
                raise ValueError("No segments to keep!")

            if progress_callback:
                progress_callback("Juntando segmentos…")
            self._concatenate_segments(segment_files, output_path)

            if progress_callback:
                progress_callback("Limpando arquivos temporários…")
            self._cleanup()

            if progress_callback:
                progress_callback("Concluído!")

            return str(output_path)

        except Exception:
            self._cleanup()
            raise

    def _extract_segments(
        self,
        segments: List[Dict],
        progress_callback: Optional[Callable[[str], None]] = None,
    ) -> List[Path]:
        """Extract individual video segments using FFmpeg."""
        segment_files: List[Path] = []
        total = len(segments)

        for i, segment in enumerate(segments):
            duration = segment["end"] - segment["start"]
            if duration < 0.5:
                continue

            segment_file = self.temp_dir / f"segment_{i:04d}.mp4"

            if progress_callback:
                progress_callback(f"Extraindo segmento {i + 1}/{total}…")

            cmd = [
                "ffmpeg", "-y",
                "-ss", str(segment["start"]),
                "-i", str(self.video_path),
                "-t", str(duration),
                "-c:v", VIDEO_CODEC,
                "-c:a", AUDIO_CODEC,
                "-avoid_negative_ts", "make_zero",
                str(segment_file),
            ]

            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=_subprocess_creation_flags(),
            )

            if result.returncode != 0:
                error_msg = result.stderr.decode("utf-8", errors="ignore")
                raise RuntimeError(f"FFmpeg error extracting segment {i}: {error_msg}")

            segment_files.append(segment_file)

        return segment_files

    def _concatenate_segments(self, segment_files: List[Path], output_path: Path) -> None:
        """Concatenate segment files using the FFmpeg concat demuxer."""
        concat_file = self.temp_dir / "concat_list.txt"

        with open(concat_file, "w", encoding="utf-8") as f:
            for segment_file in segment_files:
                # FFmpeg concat requires forward slashes even on Windows
                f.write(f"file '{str(segment_file).replace(chr(92), '/')}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-c", "copy",
            str(output_path),
        ]

        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=_subprocess_creation_flags(),
        )

        if result.returncode != 0:
            error_msg = result.stderr.decode("utf-8", errors="ignore")
            raise RuntimeError(f"FFmpeg error concatenating segments: {error_msg}")

    def _cleanup(self) -> None:
        """Remove temporary segment files and directory."""
        if not self.temp_dir.exists():
            return

        for file in self.temp_dir.iterdir():
            try:
                file.unlink()
            except OSError as exc:
                logger.warning("Could not delete temp file '%s': %s", file, exc)

        try:
            self.temp_dir.rmdir()
        except OSError as exc:
            logger.warning("Could not remove temp directory '%s': %s", self.temp_dir, exc)

    def estimate_output_duration(self, segments_to_keep: List[Dict]) -> float:
        """Estimate total duration of the output video."""
        return sum(
            seg["end"] - seg["start"]
            for seg in segments_to_keep
            if seg["end"] - seg["start"] >= 0.5
        )
