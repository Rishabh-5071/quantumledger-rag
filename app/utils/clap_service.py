# app/utils/clap_service.py
# CLAP embeddings for audio<->text retrieval

import torch
import torchaudio
from typing import List, Dict
from transformers import ClapProcessor, ClapModel

CLAP_CHECKPOINT = "laion/larger_clap_music_and_speech"

class ClapService:
    """Handles CLAP embeddings for audio and text"""
    
    def __init__(self):
        """Load CLAP model once at startup"""
        print(f"Loading CLAP model: {CLAP_CHECKPOINT}...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.processor = ClapProcessor.from_pretrained(CLAP_CHECKPOINT)
        self.model = ClapModel.from_pretrained(CLAP_CHECKPOINT).to(self.device)
        self.sr = 48000  # CLAP expects 48kHz
        print(f"✓ CLAP model loaded on {self.device}")

    def _load_audio(self, path: str):
        """Load and preprocess audio for CLAP"""
        wav, sr = torchaudio.load(path)
        
        # Resample to 48kHz if needed
        if sr != self.sr:
            wav = torchaudio.functional.resample(wav, sr, self.sr)
        
        # Convert to mono
        if wav.shape[0] > 1:
            wav = torch.mean(wav, dim=0, keepdim=True)
        
        return wav.squeeze(0)

    def encode_text(self, texts: List[str]) -> List[List[float]]:
        """
        Encode text queries to CLAP embeddings
        
        Args:
            texts: List of text strings
            
        Returns:
            List of 512-dim embeddings
        """
        inputs = self.processor(
            text=texts, 
            return_tensors="pt", 
            padding=True
        ).to(self.device)
        
        with torch.no_grad():
            embeddings = self.model.get_text_features(**inputs)
        
        # L2 normalize for cosine similarity
        embeddings = torch.nn.functional.normalize(embeddings, dim=-1)
        
        return embeddings.cpu().tolist()

    def encode_audio_chunks(self, audio_path: str, spans: List[Dict]) -> List[List[float]]:
        """
        Encode specific time spans from a single audio file.

        Args:
            audio_path: Path to the audio file.
            spans: List of dicts with 'start' and 'end' times in seconds.

        Returns:
            List of 512-dim embeddings for each span.
        """
        try:
            full_wav = self._load_audio(audio_path)
            
            audio_chunks = []
            for span in spans:
                start_sample = int(span['start'] * self.sr)
                end_sample = int(span['end'] * self.sr)
                # Ensure the chunk is not empty
                if start_sample < end_sample:
                    chunk = full_wav[start_sample:end_sample]
                    audio_chunks.append(chunk)

            if not audio_chunks:
                return []

            # Process chunks in batches to avoid memory issues with many segments
            batch_size = 16 
            all_embeddings = []
            for i in range(0, len(audio_chunks), batch_size):
                batch_chunks = audio_chunks[i:i+batch_size]
                
                inputs = self.processor(
                    audios=batch_chunks,
                    sampling_rate=self.sr,
                    return_tensors="pt",
                    padding=True
                ).to(self.device)

                with torch.no_grad():
                    embeddings = self.model.get_audio_features(**inputs)
                
                embeddings = torch.nn.functional.normalize(embeddings, dim=-1)
                all_embeddings.extend(embeddings.cpu().tolist())
            
            return all_embeddings
        except Exception as e:
            print(f"Error encoding audio chunks: {e}")
            return []

    def encode_audio(self, audio_paths: List[str]) -> List[List[float]]:
        """
        Encode audio files to CLAP embeddings
        
        Args:
            audio_paths: List of paths to audio files
            
        Returns:
            List of 512-dim embeddings
        """
        wavs = [self._load_audio(p) for p in audio_paths]
        
        # Pad/truncate to same length for batching
        max_len = max(w.shape[0] for w in wavs)
        batch = []
        for w in wavs:
            if w.shape[0] < max_len:
                pad = torch.zeros(max_len - w.shape[0])
                w = torch.cat([w, pad], dim=0)
            else:
                w = w[:max_len]
            batch.append(w)
        
        batch = torch.stack(batch, dim=0)

        inputs = self.processor(
            audios=batch, 
            sampling_rate=self.sr, 
            return_tensors="pt", 
            padding=True
        ).to(self.device)
        
        with torch.no_grad():
            embeddings = self.model.get_audio_features(**inputs)
        
        # L2 normalize
        embeddings = torch.nn.functional.normalize(embeddings, dim=-1)
        
        return embeddings.cpu().tolist()

# Singleton instance
clap_service = ClapService()
