import subprocess
import json
from pathlib import Path
from typing import List, Dict
from config import VIDEO_EXPORT_SUFFIX, VIDEO_CODEC, AUDIO_CODEC


class VideoCutter:
    """Handles video cutting and concatenation using FFmpeg"""
    
    def __init__(self, video_path: str):
        self.video_path = Path(video_path)
        self.temp_dir = self.video_path.parent / "temp_segments"
    
    def cut_and_export(self, segments_to_keep: List[Dict], output_path: str = None, progress_callback=None):
        """
        Cut video based on segments to keep and export final video
        
        Args:
            segments_to_keep: List of dicts with 'start' and 'end' times
            output_path: Optional output path, defaults to video_name_edited.mp4
            progress_callback: Optional callback for progress updates
        
        Returns:
            Path to output video
        """
        if not output_path:
            output_path = self.video_path.with_stem(
                self.video_path.stem + VIDEO_EXPORT_SUFFIX
            )
        
        output_path = Path(output_path)
        
        try:
            # Create temp directory
            self.temp_dir.mkdir(exist_ok=True)
            
            # Step 1: Extract segments
            if progress_callback:
                progress_callback("Extraindo segmentos do vídeo...")
            
            segment_files = self._extract_segments(segments_to_keep, progress_callback)
            
            if not segment_files:
                raise ValueError("No segments to keep!")
            
            # Step 2: Concatenate segments
            if progress_callback:
                progress_callback("Juntando segmentos...")
            
            self._concatenate_segments(segment_files, output_path)
            
            # Step 3: Cleanup
            if progress_callback:
                progress_callback("Limpando arquivos temporários...")
            
            self._cleanup()
            
            if progress_callback:
                progress_callback("Concluído!")
            
            return str(output_path)
            
        except Exception as e:
            self._cleanup()
            raise e
    
    def _extract_segments(self, segments: List[Dict], progress_callback=None) -> List[Path]:
        """Extract video segments using FFmpeg"""
        segment_files = []
        
        total_segments = len(segments)
        
        for i, segment in enumerate(segments):
            start_time = segment['start']
            end_time = segment['end']
            duration = end_time - start_time
            
            # Skip very short segments (< 0.5 seconds)
            if duration < 0.5:
                continue
            
            segment_file = self.temp_dir / f"segment_{i:04d}.mp4"
            
            if progress_callback:
                progress_callback(f"Extraindo segmento {i+1}/{total_segments}...")
            
            # FFmpeg command to extract segment without re-encoding
            cmd = [
                'ffmpeg',
                '-y',  # Overwrite output files
                '-ss', str(start_time),  # Start time
                '-i', str(self.video_path),  # Input file
                '-t', str(duration),  # Duration
                '-c:v', VIDEO_CODEC,  # Video codec
                '-c:a', AUDIO_CODEC,  # Audio codec
                '-avoid_negative_ts', 'make_zero',  # Fix timestamp issues
                str(segment_file)
            ]
            
            # Run FFmpeg
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
            )
            
            if result.returncode != 0:
                error_msg = result.stderr.decode('utf-8', errors='ignore')
                raise RuntimeError(f"FFmpeg error extracting segment {i}: {error_msg}")
            
            segment_files.append(segment_file)
        
        return segment_files
    
    def _concatenate_segments(self, segment_files: List[Path], output_path: Path):
        """Concatenate video segments using FFmpeg concat demuxer"""
        
        # Create concat file list
        concat_file = self.temp_dir / "concat_list.txt"
        
        with open(concat_file, 'w', encoding='utf-8') as f:
            for segment_file in segment_files:
                # FFmpeg concat requires forward slashes even on Windows
                file_path = str(segment_file).replace('\\', '/')
                f.write(f"file '{file_path}'\n")
        
        # FFmpeg command to concatenate
        cmd = [
            'ffmpeg',
            '-y',  # Overwrite output files
            '-f', 'concat',  # Use concat demuxer
            '-safe', '0',  # Allow absolute paths
            '-i', str(concat_file),  # Input concat file
            '-c', 'copy',  # Copy streams without re-encoding
            str(output_path)
        ]
        
        # Run FFmpeg
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        
        if result.returncode != 0:
            error_msg = result.stderr.decode('utf-8', errors='ignore')
            raise RuntimeError(f"FFmpeg error concatenating segments: {error_msg}")
    
    def _cleanup(self):
        """Remove temporary files and directory"""
        if self.temp_dir.exists():
            for file in self.temp_dir.iterdir():
                try:
                    file.unlink()
                except:
                    pass
            
            try:
                self.temp_dir.rmdir()
            except:
                pass
    
    def estimate_output_duration(self, segments_to_keep: List[Dict]) -> float:
        """Estimate total duration of output video"""
        total_duration = 0.0
        
        for segment in segments_to_keep:
            duration = segment['end'] - segment['start']
            if duration >= 0.5:  # Only count segments we'll actually include
                total_duration += duration
        
        return total_duration
