import os
import tempfile
from typing import List, Dict, Any, Optional
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .whisper_service import WhisperService
from .pyannote_service import PyannoteService
from .openai_service import OpenAIService
from .order_service import OrderService
from .report_service import ReportService
from .email_service import EmailService


class LiveReviewPipeline:
    def __init__(self):
        self.whisper_service = WhisperService()
        self.pyannote_service = PyannoteService()
        self.openai_service = OpenAIService()
        self.order_service = OrderService()
        self.report_service = ReportService()
        self.email_service = EmailService()
        self.executor = ThreadPoolExecutor(max_workers=4)

    async def process_live_stream(
        self,
        video_path: str,
        live_topic: str,
        order_data: Optional[List[Dict[str, Any]]] = None,
        order_file_path: Optional[str] = None,
        email_recipients: Optional[List[str]] = None,
        report_output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()

        if order_data is None and order_file_path:
            order_data = await loop.run_in_executor(
                self.executor,
                self.order_service.load_order_data,
                order_file_path
            )
        elif order_data is None:
            order_data = self.order_service.generate_mock_order_data()

        transcript_segments = await loop.run_in_executor(
            self.executor,
            self.whisper_service.transcribe_video,
            video_path
        )

        audio_path = await loop.run_in_executor(
            self.executor,
            self.whisper_service.extract_audio_from_video,
            video_path
        )

        try:
            diarization_segments = await loop.run_in_executor(
                self.executor,
                self.pyannote_service.diarize_audio,
                audio_path
            )
        finally:
            if os.path.exists(audio_path):
                os.remove(audio_path)

        merged_segments = self.pyannote_service.merge_transcript_with_diarization(
            transcript_segments,
            diarization_segments
        )

        speaker_types = self.pyannote_service.identify_speakers(merged_segments)
        for segment in merged_segments:
            speaker = segment.get('speaker', 'UNKNOWN')
            segment['speaker_role'] = speaker_types.get(speaker, '其他')

        aligned_segments = self.order_service.align_transcript_with_orders(
            merged_segments,
            order_data
        )

        summary_task = loop.run_in_executor(
            self.executor,
            self.openai_service.generate_summary,
            aligned_segments,
            order_data
        )

        conversion_analysis_task = loop.run_in_executor(
            self.executor,
            self.openai_service.analyze_high_conversion_scripts,
            aligned_segments,
            order_data
        )

        summary, conversion_analysis = await asyncio.gather(
            summary_task,
            conversion_analysis_task
        )

        optimization_suggestions = await loop.run_in_executor(
            self.executor,
            self.openai_service.generate_optimization_suggestions,
            aligned_segments,
            conversion_analysis
        )

        duration = int(aligned_segments[-1]['end'] / 60) if aligned_segments else 120

        markdown_report = self.report_service.generate_markdown_report(
            live_topic=live_topic,
            transcript_segments=aligned_segments,
            summary=summary,
            conversion_analysis=conversion_analysis,
            optimization_suggestions=optimization_suggestions,
            duration=duration
        )

        if report_output_dir is None:
            report_output_dir = os.path.join(tempfile.gettempdir(), "live_reports")

        report_filepath = self.report_service.save_report(
            markdown_report,
            report_output_dir
        )

        json_report = self.report_service.generate_json_report(
            live_topic=live_topic,
            transcript_segments=aligned_segments,
            summary=summary,
            conversion_analysis=conversion_analysis,
            optimization_suggestions=optimization_suggestions
        )

        json_filepath = self.report_service.save_json_report(
            json_report,
            report_output_dir
        )

        if email_recipients:
            await loop.run_in_executor(
                self.executor,
                self.email_service.send_live_report_email,
                email_recipients,
                live_topic,
                summary,
                report_filepath
            )

        return {
            "live_topic": live_topic,
            "transcript_segments": aligned_segments,
            "order_data": order_data,
            "summary": summary,
            "conversion_analysis": conversion_analysis,
            "optimization_suggestions": optimization_suggestions,
            "speaker_types": speaker_types,
            "report_filepath": report_filepath,
            "json_filepath": json_filepath,
            "duration_minutes": duration
        }

    def process_live_stream_sync(
        self,
        video_path: str,
        live_topic: str,
        order_data: Optional[List[Dict[str, Any]]] = None,
        order_file_path: Optional[str] = None,
        email_recipients: Optional[List[str]] = None,
        report_output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        return asyncio.run(self.process_live_stream(
            video_path=video_path,
            live_topic=live_topic,
            order_data=order_data,
            order_file_path=order_file_path,
            email_recipients=email_recipients,
            report_output_dir=report_output_dir
        ))
