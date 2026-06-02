from typing import List, Dict, Any
from ..config import settings


class PyannoteService:
    def __init__(self):
        self.auth_token = settings.PYANNOTE_AUTH_TOKEN
        self.diarization_pipeline = None

    def _load_pipeline(self):
        if self.diarization_pipeline is None and self.auth_token:
            from pyannote.audio import Pipeline
            self.diarization_pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=self.auth_token
            )
        return self.diarization_pipeline

    def diarize_audio(self, audio_path: str) -> List[Dict[str, Any]]:
        pipeline = self._load_pipeline()
        if pipeline is None:
            return self._mock_diarization()

        diarization = pipeline(audio_path)
        segments = []

        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "start": turn.start,
                "end": turn.end,
                "speaker": speaker
            })

        return segments

    def _mock_diarization(self) -> List[Dict[str, Any]]:
        return [
            {"start": 0.0, "end": 30.0, "speaker": "SPEAKER_00"},
            {"start": 30.0, "end": 60.0, "speaker": "SPEAKER_01"},
            {"start": 60.0, "end": 90.0, "speaker": "SPEAKER_00"},
            {"start": 90.0, "end": 120.0, "speaker": "SPEAKER_02"},
        ]

    def identify_speakers(self, segments: List[Dict[str, Any]]) -> Dict[str, str]:
        speaker_types = {}
        speaker_text_count = {}

        for segment in segments:
            speaker = segment.get("speaker", "UNKNOWN")
            text = segment.get("text", "")
            if speaker not in speaker_text_count:
                speaker_text_count[speaker] = 0
            speaker_text_count[speaker] += len(text)

        sorted_speakers = sorted(speaker_text_count.items(), key=lambda x: x[1], reverse=True)

        if len(sorted_speakers) >= 1:
            speaker_types[sorted_speakers[0][0]] = "主持人"
        if len(sorted_speakers) >= 2:
            speaker_types[sorted_speakers[1][0]] = "策划/导播"
        for speaker, _ in sorted_speakers[2:]:
            speaker_types[speaker] = "其他"

        return speaker_types

    def merge_transcript_with_diarization(
        self,
        transcript_segments: List[Dict[str, Any]],
        diarization_segments: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        merged = []

        for transcript in transcript_segments:
            trans_start = transcript["start"]
            trans_end = transcript["end"]

            best_speaker = "UNKNOWN"
            max_overlap = 0

            for diar in diarization_segments:
                overlap_start = max(trans_start, diar["start"])
                overlap_end = min(trans_end, diar["end"])
                overlap = max(0, overlap_end - overlap_start)

                if overlap > max_overlap:
                    max_overlap = overlap
                    best_speaker = diar["speaker"]

            merged.append({
                **transcript,
                "speaker": best_speaker
            })

        return merged
