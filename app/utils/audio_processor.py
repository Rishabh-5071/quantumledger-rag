# app/utils/audio_processor.py
# Transcribe audio using faster-whisper with timestamps

import os
from typing import Dict, List
from faster_whisper import WhisperModel

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "auto")
WHISPER_COMPUTE = os.getenv("WHISPER_COMPUTE", "int8")

class AudioProcessor:
    """Handles audio transcription with faster-whisper"""
    
    def __init__(self):
        """Load Whisper model once at startup"""
        print(f"Loading Whisper model: {WHISPER_MODEL} (device: {WHISPER_DEVICE}, compute: {WHISPER_COMPUTE})...")
        self.model = WhisperModel(
            WHISPER_MODEL, 
            device=WHISPER_DEVICE, 
            compute_type=WHISPER_COMPUTE
        )
        print("✓ Whisper model loaded")

    def transcribe(self, file_path: str, language: str = None) -> Dict:
        """
        Transcribe audio file to text with timestamps
        
        Args:
            file_path: Path to audio file
            language: Language code (None = auto-detect)
            
        Returns:
            Dict with segments, text, language, duration
        """
        segments_info = []
        text_concat = []

        # Transcribe with VAD (Voice Activity Detection) for better segmentation
        segments, info = self.model.transcribe(
            file_path,
            language=language,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
            beam_size=5
        )

        # Process segments
        for seg in segments:
            seg_obj = {
                "start": float(seg.start),
                "end": float(seg.end),
                "text": seg.text.strip()
            }
            segments_info.append(seg_obj)
            if seg_obj["text"]:
                text_concat.append(seg_obj["text"])

        return {
            "language": info.language,
            "duration": float(info.duration),
            "segments": segments_info,
            "text": " ".join(text_concat).strip()
        }

# Singleton instance
audio_processor = AudioProcessor()
