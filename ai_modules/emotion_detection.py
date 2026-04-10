import base64
import cv2
import numpy as np
from deepface import DeepFace

def analyze_emotion_from_frame(base64_img):
    try:
        # Expected format: data:image/jpeg;base64,...
        if "," in base64_img:
            header, encoded = base64_img.split(",", 1)
        else:
            encoded = base64_img
            
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        result = DeepFace.analyze(img, actions=['emotion'], enforce_detection=False)
        if isinstance(result, list):
            emotion = result[0]['dominant_emotion']
        else:
            emotion = result['dominant_emotion']
            
        return emotion.capitalize()

    except Exception as e:
        print(f"Emotion CV error: {e}")
        return "Unknown"
