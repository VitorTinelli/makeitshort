import json
import whisper
from pathlib import Path
from utils import validate_video_file, get_output_path, format_timestamp, format_timestamp_vtt
from config import DEFAULT_LANGUAGE, DEFAULT_MODEL_SIZE, MODEL_CACHE_DIR


class VideoTranscriber:
    def __init__(self, model_size=DEFAULT_MODEL_SIZE, language=DEFAULT_LANGUAGE):
        self.model_size = model_size
        self.language = language if language != "auto" else None
        self.model = None
        
    def load_model(self):
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Loading Whisper model '{self.model_size}' on '{device}'...")
        if device == "cpu":
            print("WARNING: CUDA is not available. PyTorch is using CPU. Ensure you have installed PyTorch with CUDA support to use your GPU.")
        print("(First run will download the model, this may take a few minutes)")
        
        if MODEL_CACHE_DIR:
            self.model = whisper.load_model(self.model_size, download_root=MODEL_CACHE_DIR, device=device)
        else:
            self.model = whisper.load_model(self.model_size, device=device)
        
        print("✓ Model loaded successfully!")
        
    def transcribe(self, video_path, task="transcribe", verbose=True):
        is_valid, error_msg = validate_video_file(video_path)
        if not is_valid:
            raise ValueError(error_msg)
        
        if self.model is None:
            self.load_model()
        
        print(f"\n{'='*60}")
        print(f"Transcribing: {Path(video_path).name}")
        print(f"Language: {self.language or 'auto-detect'}")
        print(f"Model: {self.model_size}")
        print(f"{'='*60}\n")
        
        options = {
            "task": task,
            "verbose": verbose,
        }
        
        if self.language:
            options["language"] = self.language
        
        if self.language == "pt":
            options["initial_prompt"] = "Transcrição em português brasileiro."
        
        result = self.model.transcribe(video_path, **options)
        
        print(f"\n✓ Transcription complete!")
        print(f"Detected language: {result.get('language', 'unknown')}")
        
        return result
    
    def save_txt(self, result, output_path):
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result["text"].strip())
        print(f"✓ Saved: {output_path}")
    
    def save_srt(self, result, output_path):
        with open(output_path, "w", encoding="utf-8") as f:
            for i, segment in enumerate(result["segments"], start=1):
                f.write(f"{i}\n")
                f.write(f"{format_timestamp(segment['start'])} --> {format_timestamp(segment['end'])}\n")
                f.write(f"{segment['text'].strip()}\n\n")
        print(f"✓ Saved: {output_path}")
    
    def save_vtt(self, result, output_path):
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("WEBVTT\n\n")
            for segment in result["segments"]:
                f.write(f"{format_timestamp_vtt(segment['start'])} --> {format_timestamp_vtt(segment['end'])}\n")
                f.write(f"{segment['text'].strip()}\n\n")
        print(f"✓ Saved: {output_path}")
    
    def save_json(self, result, output_path):
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"✓ Saved: {output_path}")
    
    def transcribe_and_save(self, video_path, output_format="txt", output_path=None, task="transcribe"):
        result = self.transcribe(video_path, task=task)
        
        if output_path is None:
            output_path = get_output_path(video_path, output_format)
        
        if output_format == "txt":
            self.save_txt(result, output_path)
        elif output_format == "srt":
            self.save_srt(result, output_path)
        elif output_format == "vtt":
            self.save_vtt(result, output_path)
        elif output_format == "json":
            self.save_json(result, output_path)
        else:
            raise ValueError(f"Unsupported format: {output_format}")
        
        return output_path
