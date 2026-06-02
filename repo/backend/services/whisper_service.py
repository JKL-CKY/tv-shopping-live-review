import os
import tempfile
from typing import List, Dict, Any
import whisper
from ..config import settings


class WhisperService:
    def __init__(self):
        self.model = None
        self.model_name = settings.WHISPER_MODEL

    def _load_model(self):
        if self.model is None:
            self.model = whisper.load_model(self.model_name)
        return self.model

    def transcribe_audio(self, audio_path: str) -> List[Dict[str, Any]]:
        model = self._load_model()
        result = model.transcribe(
            audio_path,
            word_timestamps=True,
            verbose=False
        )

        segments = []
        for segment in result["segments"]:
            segments.append({
                "id": segment["id"],
                "start": segment["start"],
                "end": segment["end"],
                "text": segment["text"].strip(),
                "words": [
                    {
                        "word": word["word"],
                        "start": word["start"],
                        "end": word["end"]
                    }
                    for word in segment.get("words", [])
                ]
            })

        return segments

    def extract_audio_from_video(self, video_path: str) -> str:
        import subprocess
        temp_dir = tempfile.gettempdir()
        audio_path = os.path.join(temp_dir, f"extracted_audio_{os.path.basename(video_path)}.wav")

        command = [
            "ffmpeg",
            "-i", video_path,
            "-vn",
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            "-y",
            audio_path
        ]

        subprocess.run(command, capture_output=True)
        return audio_path

    def transcribe_video(self, video_path: str) -> List[Dict[str, Any]]:
        audio_path = self.extract_audio_from_video(video_path)
        try:
            return self.transcribe_audio(audio_path)
        finally:
            if os.path.exists(audio_path):
                os.remove(audio_path)
