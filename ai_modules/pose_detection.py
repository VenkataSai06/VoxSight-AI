import base64
import cv2
import numpy as np
from deepface import DeepFace

def analyze_pose_from_frame(base64_img):
    """
    Analyzes posture using DeepFace as a fallback for MediaPipe.
    Logic: Track the vertical position of the face in the frame.
    """
    try:
        if "," in base64_img:
            _, encoded = base64_img.split(",", 1)
        else:
            encoded = base64_img
            
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        h, w, _ = img.shape
        
        # detector_backend='opencv' is fast and included
        results = DeepFace.extract_faces(img, detector_backend='opencv', enforce_detection=False)
        
        if not results or results[0]['confidence'] < 0.3:
            return "No Subject Detected"

        # Facial area: [x, y, w, h] from DeepFace
        face = results[0]['facial_area']
        face_center_y = face['y'] + (face['h'] / 2)
        
        # Posture Heuristic:
        # In a standard web-interview framing, the face should be in the top half.
        # If face_center_y > 60% of frame height, the user is likely slouching or too low.
        
        y_percent = face_center_y / h
        
        # Hyper-Realism Check 2: Distance Tracking
        # Track relative size of the face to the frame area
        face_area = face['w'] * face['h']
        frame_area = w * h
        area_ratio = face_area / frame_area
        
        if area_ratio > 0.25: # Face takes up > 25% of the frame
            return "Too Close"
        elif area_ratio < 0.04: # Face takes up < 4% of the frame
            return "Too Far"
            
        if y_percent < 0.15:
            return "Too High"
        elif y_percent < 0.45:
            return "Perfect Posture"
        elif y_percent < 0.60:
            return "Good Posture"
        elif y_percent < 0.75:
            return "Slouching"
        else:
            return "Very Low"

    except Exception as e:
        print(f"Pose Fallback error: {e}")
        return "Unknown"
