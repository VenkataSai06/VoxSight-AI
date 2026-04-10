import base64
import cv2
import numpy as np
import os

# Try to load Haar Cascades for fallback eye tracking
face_cascade = None
eye_cascade = None
try:
    cascade_path = cv2.data.haarcascades
    face_cascade = cv2.CascadeClassifier(os.path.join(cascade_path, 'haarcascade_frontalface_default.xml'))
    eye_cascade = cv2.CascadeClassifier(os.path.join(cascade_path, 'haarcascade_eye.xml'))
except Exception as e:
    print(f"Haar Cascade Loading Error: {e}")

def analyze_eye_contact_from_frame(base64_img):
    """
    Analyzes if the user is maintaining eye contact.
    Fallback: Uses OpenCV Haar Cascades to detect face and eyes.
    """
    try:
        if "," in base64_img:
            _, encoded = base64_img.split(",", 1)
        else:
            encoded = base64_img
            
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        if face_cascade is None or face_cascade.empty():
            return "No Subject Detected"

        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        
        if len(faces) == 0:
            return "No Face Detected"

        # assume the largest face is the candidate
        (x, y, w, h) = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)[0]
        roi_gray = gray[y:y+h, x:x+w]
        
        # Eyes are usually in the upper half of the face
        eye_roi_gray = roi_gray[0:int(h/2), :]
        eyes = eye_cascade.detectMultiScale(eye_roi_gray)

        # Hyper-Realism Check 1: Gaze Centering
        # If eyes are detected, check their average horizontal position within the face
        if len(eyes) >= 2:
            avg_eye_x = sum([ex + ew/2 for (ex, ey, ew, eh) in eyes]) / len(eyes)
            # Center of the face ROI is w/2
            offset = abs(avg_eye_x - w/2) / w
            
            # Check Tilt (Horizontal Levelness)
            # Sort eyes by x position
            sorted_eyes = sorted(eyes, key=lambda e: e[0])
            e1_y = sorted_eyes[0][1]
            e2_y = sorted_eyes[1][1]
            tilt = abs(e1_y - e2_y) / h
            
            if tilt > 0.05:
                return "Unprofessional Tilt"
            if offset > 0.15:
                return "Looking Away"
            
            return "Looking at Camera"
            
        elif len(eyes) == 1:
            return "Limited Contact"
        else:
            return "Gaze Lost"

    except Exception as e:
        print(f"Eye Tracker Fallback error: {e}")
        return "Unknown"
