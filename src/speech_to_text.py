"""
Speech-to-text utilities for the AI interview platform.
Supports multiple backends: Google Cloud Speech-to-Text, Gemini API, Web Speech API (client-side).
"""
from __future__ import annotations

import io
from typing import Optional, Tuple

try:
    import google.cloud.speech as speech_v1
    GOOGLE_CLOUD_AVAILABLE = True
except ImportError:
    GOOGLE_CLOUD_AVAILABLE = False

try:
    import google.generativeai as genai
    from config.settings import GEMINI_API_KEY
    genai.configure(api_key=GEMINI_API_KEY)
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


class SpeechToTextTranscriber:
    """Handles speech-to-text transcription with fallback support."""

    def __init__(self, backend: str = "gemini"):
        """
        Initialize transcriber with specified backend.
        
        Args:
            backend: "gemini" or "google_cloud" (requires credentials)
        """
        self.backend = backend.lower()
        self._validate_backend()

    def _validate_backend(self) -> None:
        """Check if selected backend is available."""
        if self.backend == "google_cloud" and not GOOGLE_CLOUD_AVAILABLE:
            raise RuntimeError(
                "Google Cloud Speech-to-Text not available. "
                "Install with: pip install google-cloud-speech"
            )
        if self.backend == "gemini" and not GEMINI_AVAILABLE:
            raise RuntimeError(
                "Gemini API not available. Install with: pip install google-generativeai"
            )

    def transcribe_audio(
        self, 
        audio_data: bytes, 
        language_code: str = "en-US",
        mime_type: str = "audio/wav"
    ) -> Tuple[str, float]:
        """
        Transcribe audio data to text.
        
        Args:
            audio_data: Audio bytes (WAV, MP3, etc.)
            language_code: Language code (e.g., "en-US")
            mime_type: Audio MIME type
            
        Returns:
            Tuple of (transcribed_text, confidence_score)
        """
        if self.backend == "gemini":
            return self._transcribe_with_gemini(audio_data, mime_type)
        elif self.backend == "google_cloud":
            return self._transcribe_with_google_cloud(audio_data, language_code, mime_type)
        else:
            raise ValueError(f"Unknown backend: {self.backend}")

    def _transcribe_with_gemini(
        self, 
        audio_data: bytes, 
        mime_type: str = "audio/wav"
    ) -> Tuple[str, float]:
        """
        Transcribe using Gemini's multimodal capabilities.
        Works with audio files without requiring separate Speech-to-Text API.
        """
        try:
            model = genai.GenerativeModel("gemini-1.5-flash")
            
            # Create a file-like object
            audio_file = io.BytesIO(audio_data)
            
            # Upload to Gemini
            uploaded_file = genai.upload_file(path=audio_file, mime_type=mime_type)
            
            # Generate transcription using vision/audio capabilities
            response = model.generate_content(
                [
                    "Please transcribe this audio to text. Respond with only the transcription, no explanations.",
                    {"mime_type": uploaded_file.mime_type, "data": uploaded_file},
                ]
            )
            
            transcribed_text = response.text.strip() if response.text else ""
            
            # Clean up
            genai.delete_file(uploaded_file.name)
            
            # Estimate confidence (simplified - would need actual confidence from API)
            confidence = 0.85 if transcribed_text else 0.0
            
            return transcribed_text, confidence
            
        except Exception as e:
            print(f"Gemini transcription failed: {e}")
            return "", 0.0

    def _transcribe_with_google_cloud(
        self, 
        audio_data: bytes, 
        language_code: str,
        mime_type: str
    ) -> Tuple[str, float]:
        """
        Transcribe using Google Cloud Speech-to-Text API.
        Requires GOOGLE_APPLICATION_CREDENTIALS environment variable.
        """
        try:
            client = speech_v1.SpeechClient()
            
            # Convert MIME type to encoding
            encoding_map = {
                "audio/wav": speech_v1.RecognitionConfig.AudioEncoding.LINEAR16,
                "audio/mp3": speech_v1.RecognitionConfig.AudioEncoding.MP3,
                "audio/ogg": speech_v1.RecognitionConfig.AudioEncoding.OGG_OPUS,
            }
            encoding = encoding_map.get(
                mime_type, 
                speech_v1.RecognitionConfig.AudioEncoding.LINEAR16
            )
            
            config = speech_v1.RecognitionConfig(
                encoding=encoding,
                language_code=language_code,
                enable_automatic_punctuation=True,
                model="latest_long",
            )
            
            audio = speech_v1.RecognitionAudio(content=audio_data)
            
            response = client.recognize(config=config, audio=audio)
            
            # Extract transcript and confidence
            transcript = ""
            confidence = 0.0
            
            if response.results:
                for result in response.results:
                    if result.alternatives:
                        best_alternative = result.alternatives[0]
                        transcript += best_alternative.transcript + " "
                        confidence = max(
                            confidence, 
                            best_alternative.confidence
                        )
            
            return transcript.strip(), float(confidence)
            
        except Exception as e:
            print(f"Google Cloud transcription failed: {e}")
            return "", 0.0


class ClientSideSpeechTranscriber:
    """
    Placeholder for client-side speech recognition.
    This would be implemented in JavaScript using Web Speech API.
    This class provides a reference interface.
    """

    @staticmethod
    def get_javascript_code() -> str:
        """Return JavaScript code for client-side speech recognition."""
        return """
// Initialize Web Speech API
const recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
recognition.language = 'en-US';
recognition.continuous = false;
recognition.interimResults = false;

let transcript = '';
let isFinal = false;

recognition.onstart = () => {
    console.log('Listening...');
};

recognition.onresult = (event) => {
    for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcriptSegment = event.results[i][0].transcript;
        transcript += transcriptSegment;
        isFinal = event.results[i].isFinal;
    }
    console.log('Transcript:', transcript, 'Final:', isFinal);
};

recognition.onerror = (event) => {
    console.error('Speech recognition error:', event.error);
};

recognition.onend = () => {
    console.log('Recording ended. Final transcript:', transcript);
    // Send transcript to server
    sendTranscriptToServer(transcript);
};

// Start recording
recognition.start();

// Helper to send transcript to server
async function sendTranscriptToServer(text) {
    const response = await fetch('/api/submit-answer', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ answer: text })
    });
    return response.json();
}
"""


def initialize_speech_transcriber(backend: str = "gemini") -> SpeechToTextTranscriber:
    """
    Factory function to create appropriate transcriber.
    
    Args:
        backend: "gemini", "google_cloud", or "client_side"
        
    Returns:
        SpeechToTextTranscriber instance
    """
    if backend == "client_side":
        raise NotImplementedError("Client-side transcription is handled by JavaScript")
    return SpeechToTextTranscriber(backend=backend)
