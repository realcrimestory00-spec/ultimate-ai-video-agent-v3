
"""
Ultimate AI Video Agent V3
Voice generation and text-to-speech integration.

Uses the Google Gemini TTS API.
"""

import asyncio
import io
import wave
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from config import settings
from gemini_client import build_genai_client


class VoiceGenerator:
    """Generate spoken audio using a compatible Gemini TTS model."""

    def __init__(self):
        # TTS has an independent backend, region and model configuration.
        self.client = build_genai_client(
            backend=settings.GOOGLE_TTS_BACKEND or settings.GOOGLE_API_BACKEND,
            location=settings.GOOGLE_TTS_LOCATION,
            api_version=settings.GOOGLE_TTS_API_VERSION,
        )
        self.model = settings.GOOGLE_TTS_MODEL

    async def generate_voice(
        self,
        text: str,
        output_path: str,
        voice_name: str = "Kore",
        language: str = "English",
        accent: str = "American English",
        gender: str = "Neutral",
        emotion: str = "Natural",
        speaking_style: str = "Conversational narration",
        speaking_speed: str = "Natural",
    ) -> dict[str, Any]:
        """Generate audio and save it as a WAV file."""

        if not text or not text.strip():
            raise ValueError("Voice-over text cannot be empty.")

        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)

        voice_instruction = f"""
Speak in {language} with a {accent} accent.
Voice preference: {gender}.
Emotion: {emotion}.
Speaking style: {speaking_style}.
Speaking speed: {speaking_speed}.

Deliver the narration naturally and clearly.
Maintain consistent pronunciation and pacing.
Do not add words that are not present in the supplied text.
"""

        response = await asyncio.to_thread(
            self.client.models.generate_content,
            model=self.model,
            contents=f"{voice_instruction}\n\nTEXT:\n{text}",
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice_name
                        )
                    )
                ),
            ),
        )

        audio_data = self._extract_audio(response)
        mime_type = self._extract_audio_mime_type(response)
        if mime_type and "wav" in mime_type.lower():
            wav_data = audio_data
        else:
            # Gemini TTS returns raw PCM; wrap it in a valid WAV container.
            sample_rate = 24000
            channels = 1
            sample_width = 2
            buffer = io.BytesIO()
            with wave.open(buffer, "wb") as wav_file:
                wav_file.setnchannels(channels)
                wav_file.setsampwidth(sample_width)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data)
            wav_data = buffer.getvalue()

        await asyncio.to_thread(destination.write_bytes, wav_data)

        if not destination.exists() or destination.stat().st_size == 0:
            raise RuntimeError("Voice audio file was not saved.")

        return {
            "status": "completed",
            "model": self.model,
            "voice_name": voice_name,
            "language": language,
            "accent": accent,
            "output_path": str(destination),
            "file_size_bytes": destination.stat().st_size,
            "audio_format": "WAV",
        }

    @staticmethod
    def _extract_audio_mime_type(response: Any) -> str | None:
        for candidate in getattr(response, "candidates", []) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                inline_data = getattr(part, "inline_data", None)
                if inline_data and inline_data.data:
                    return getattr(inline_data, "mime_type", None)
        return None

    @staticmethod
    def _extract_audio(response: Any) -> bytes:
        """Extract PCM audio bytes from Gemini response."""

        for candidate in getattr(response, "candidates", []) or []:
            content = getattr(candidate, "content", None)

            if not content:
                continue

            for part in getattr(content, "parts", []) or []:
                inline_data = getattr(part, "inline_data", None)

                if inline_data and inline_data.data:
                    return inline_data.data

        raise RuntimeError(
            "Gemini response did not contain audio data."
        )
        
