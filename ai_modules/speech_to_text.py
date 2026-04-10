import speech_recognition as sr
import os
import tempfile

def process_audio_file(file_path):
    """
    Uses SpeechRecognition to extract text from a backend audio file.
    Returns (transcription, confidence)
    """
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(file_path) as source:
            audio_data = recognizer.record(source)
            # Use Google Speech Recognition for fast backend transcription with confidence
            results = recognizer.recognize_google(audio_data, show_all=True)
            if not results or 'alternative' not in results:
                return "", 0.0
            
            best_guess = results['alternative'][0]
            text = best_guess.get('transcript', '')
            confidence = best_guess.get('confidence', 0.7) # Default to 0.7 if missing
            return text, confidence
    except Exception as e:
        print(f"STT Error: {e}")
        return "", 0.0
