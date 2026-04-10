from gtts import gTTS
import os
import uuid

def process_text_to_audio(text, output_dir):
    """
    Converts text to speech and saves it as an MP3 file.
    Returns the filename.
    """
    try:
        tts = gTTS(text=text, lang='en')
        filename = f"{uuid.uuid4().hex}.mp3"
        filepath = os.path.join(output_dir, filename)
        tts.save(filepath)
        return filename
    except Exception as e:
        print(f"TTS Error: {e}")
        return None
