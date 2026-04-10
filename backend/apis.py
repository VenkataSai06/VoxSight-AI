from flask import Blueprint, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
import os

from backend.resume_analyzer import parse_resume
from backend.interview_engine import process_interview_turn
from backend.evaluation_engine import format_evaluation
from ai_modules.speech_to_text import process_audio_file
from ai_modules.text_to_speech import process_text_to_audio
from ai_modules.llama3 import (
    generate_feedback_and_question, 
    generate_initial_question, 
    generate_final_evaluation,
    extract_skills_from_resume,
    analyze_skill_gap
)
from ai_modules.emotion_detection import analyze_emotion_from_frame
from ai_modules.pose_detection import analyze_pose_from_frame
from ai_modules.eye_tracker import analyze_eye_contact_from_frame

api_blueprint = Blueprint('apis', __name__)

# Temporary storage configuration
AUDIO_DIR = os.path.join(os.getcwd(), 'tmp_audio')
os.makedirs(AUDIO_DIR, exist_ok=True)

# Global Session (for prototyping)
SESSION_STATE = {
    "resume_text": "",
    "chat_history": [],
    "turn_metrics": [],
    "body_language_scores": [], # Stores booleans or ints for 'good' posture
    "filler_words_count": 0,
    "extracted_skills": [],
    "skill_gap_analysis": None,
    "eye_contact_scores": [], # Stores booleans for 'looking at camera'
    "speech_confidence_scores": [] # Stores confidence of STT per turn
}

def count_filler_words(text):
    fillers = ["um", "uh", "like", "actually", "basically", "you know"]
    count = 0
    for word in fillers:
        count += text.lower().count(word)
    return count

def normalize_report_keys(report):
    """
    Standardizes report keys (lowercase and common variations) 
    while preserving all other metric data.
    """
    if not isinstance(report, dict): return {}
    
    # Start with all original keys preserved
    normalized = report.copy()
    
    mapping = {
        "technical_score": ["Technical_Score", "TechnicalScore", "tech_score"],
        "communication_score": ["Communication_Score", "CommunicationScore", "comm_score"],
        "confidence_score": ["Confidence_Score", "ConfidenceScore", "conf_score"],
        "summary": ["Summary", "evaluation_summary", "executive_summary"],
        "growth_areas": ["Growth_Areas", "GrowthAreas", "areas_of_improvement", "suggestions"]
    }
    
    for standard_key, variations in mapping.items():
        # If the standard key is already present and set, skip normalization for it
        if standard_key in normalized and normalized[standard_key]:
            continue
            
        # Find first matching variation and move it to the standard key
        for var in variations:
            if var in normalized:
                normalized[standard_key] = normalized.pop(var)
                break
                
    return normalized

@api_blueprint.route('/api/upload_resume', methods=['POST'])
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['resume']
    text = parse_resume(file)
    SESSION_STATE["resume_text"] = text
    SESSION_STATE["chat_history"] = []
    SESSION_STATE["turn_metrics"] = []
    SESSION_STATE["body_language_scores"] = []
    SESSION_STATE["filler_words_count"] = 0
    SESSION_STATE["skill_gap_analysis"] = None
    SESSION_STATE["eye_contact_scores"] = []
    
    # Extract skills for sidebar
    skills = extract_skills_from_resume(text)
    SESSION_STATE["extracted_skills"] = skills
    
    return jsonify({
        "message": "Resume captured", 
        "context_length": len(text),
        "skills": skills
    })

@api_blueprint.route('/api/start_interview', methods=['POST'])
def start_interview():
    """
    Called when the user clicks 'Start Interview'. 
    Generates a resume-based starting question.
    """
    if not SESSION_STATE["resume_text"]:
         return jsonify({"error": "Resume not uploaded yet."}), 400
         
    ai_raw = generate_initial_question(SESSION_STATE["resume_text"])
    next_q = ai_raw.get("next_question", "")
    suggested = ai_raw.get("suggested_answer", "")
    
    # Reset history for a new session
    SESSION_STATE["chat_history"] = [{"role": "assistant", "content": next_q}]
    
    # TTS
    audio_out_filename = process_text_to_audio(next_q, AUDIO_DIR)
    
    return jsonify({
        "ai_text": next_q,
        "suggested_answer": suggested,
        "question_rationale": ai_raw.get("question_rationale", ""),
        "audio_file": audio_out_filename
    })

@api_blueprint.route('/api/end_session', methods=['POST'])
def end_session():
    """
    Generates a final report and resets the session state.
    """
    if not SESSION_STATE["chat_history"]:
        return jsonify({"error": "No interview data to evaluate."}), 400

    has_user_responded = any(m['role'] == 'user' for m in SESSION_STATE["chat_history"])

    try:
        if not has_user_responded:
            # Return a zeroed-out report if the user didn't participate
            final_report = {
                "technical_score": 0,
                "communication_score": 0,
                "confidence_score": 0,
                "body_language_score": 0,
                "filler_words_score": 0,
                "filler_count_raw": 0,
                "summary": "No user responses were detected. Please provide answers to the interview questions to receive a detailed analysis.",
                "growth_areas": ["Start practicing by providing verbal or text responses."]
            }
        else:
            # 1. Get LLM Summary
            final_report = generate_final_evaluation(SESSION_STATE["chat_history"])
            
            # 2. Aggregated Data-Driven Scores
            if SESSION_STATE["turn_metrics"]:
                avg_tech = sum(m.get("score_numeric", 0) for m in SESSION_STATE["turn_metrics"]) / len(SESSION_STATE["turn_metrics"])
                avg_clarity = sum(m.get("clarity_numeric", 0) for m in SESSION_STATE["turn_metrics"]) / len(SESSION_STATE["turn_metrics"])
                
                # Blend LLM final summary score with turn-by-turn average (50/50 weighted)
                # This ensures consistent results even if the LLM summary is slightly off
                final_report["technical_score"] = round((final_report.get("technical_score", 0) + avg_tech) / 2, 1)
                
                # Comm score blended with filler word penalty
                raw_comm = (final_report.get("communication_score", 0) + avg_clarity) / 2
                filler_penalty = SESSION_STATE["filler_words_count"] * 2 # 2 points per filler
                final_report["communication_score"] = round(max(0, raw_comm - filler_penalty), 1)
            
            # 3. Add Body Language & Eye Contact scores
            if SESSION_STATE["body_language_scores"]:
                avg_body = (sum(SESSION_STATE["body_language_scores"]) / len(SESSION_STATE["body_language_scores"])) * 100
                final_report["body_language_score"] = round(avg_body, 1)
            else:
                final_report["body_language_score"] = 0
            
            if SESSION_STATE["eye_contact_scores"]:
                avg_eye = (sum(SESSION_STATE["eye_contact_scores"]) / len(SESSION_STATE["eye_contact_scores"])) * 100
                final_report["eye_contact_score"] = round(avg_eye, 1)
            else:
                final_report["eye_contact_score"] = 0

            # Hyper-Realism Check 4: Speech Fluency (Confidence + Fillers)
            avg_conf = (sum(SESSION_STATE["speech_confidence_scores"]) / len(SESSION_STATE["speech_confidence_scores"])) * 100 if SESSION_STATE["speech_confidence_scores"] else 85
            filler_score = max(0, 100 - (SESSION_STATE["filler_words_count"] * 5))
            
            # Blend confidence and filler score for a realistic "Speech Fluency" rating
            final_report["filler_words_score"] = round((filler_score + avg_conf) / 2, 1)
            final_report["filler_count_raw"] = SESSION_STATE["filler_words_count"]

            # Hyper-Realism Check 5: Performance Consistency
            if len(SESSION_STATE["turn_metrics"]) > 2:
                first_half = SESSION_STATE["turn_metrics"][:len(SESSION_STATE["turn_metrics"])//2]
                second_half = SESSION_STATE["turn_metrics"][len(SESSION_STATE["turn_metrics"])//2:]
                avg1 = sum(m.get("score_numeric", 0) for m in first_half) / len(first_half)
                avg2 = sum(m.get("score_numeric", 0) for m in second_half) / len(second_half)
                
                if avg2 < avg1 - 10:
                    final_report["growth_areas"].append("Work on interview stamina; your technical depth decreased as the session progressed.")

        # 5. Normalize and Validate
        final_report = normalize_report_keys(final_report)
        
        required_fields = ["technical_score", "communication_score", "confidence_score", "summary", "growth_areas"]
        for field in required_fields:
            if field not in final_report or not final_report[field]:
                if "score" in field:
                    final_report[field] = 70 # Sensible fallback score
                elif field == "growth_areas":
                    final_report[field] = ["Continue practicing technical communication", "Focus on STAR method", "Maintain consistent eye contact"]
                else:
                    final_report[field] = "Great job finishing the interview! You demonstrated a good blend of technical and behavioral skills according to your resume benchmarks."
        
        print(f"Final Report Generated: {list(final_report.keys())}")

        # Reset Session
        SESSION_STATE["chat_history"] = []
        SESSION_STATE["turn_metrics"] = []
        SESSION_STATE["body_language_scores"] = []
        SESSION_STATE["filler_words_count"] = 0
        SESSION_STATE["eye_contact_scores"] = []
        
        return jsonify(final_report)
    except Exception as e:
        print(f"Critial Error in End Session: {e}")
        return jsonify({"error": "Something went wrong while generating the report. Please check server logs."}), 500

@api_blueprint.route('/api/text_chat', methods=['POST'])
def text_chat():
    """
    Accepts text straight from the continuous UI, routes to LLM Engine, runs TTS, and returns response.
    """
    data = request.json
    user_text = data.get('answer', '')
    
    if not user_text:
        return jsonify({"error": "No logic found."}), 400
        
    # 2. LLM / Interview Engine
    ai_raw = process_interview_turn(SESSION_STATE["chat_history"], user_text, SESSION_STATE["resume_text"])
    next_q = ai_raw.get("next_question", "")
    suggested = ai_raw.get("suggested_answer", "No suggestion available.")
    
    # Update Session
    SESSION_STATE["chat_history"].append({"role": "user", "content": user_text})
    SESSION_STATE["chat_history"].append({"role": "assistant", "content": next_q})
    
    SESSION_STATE["filler_words_count"] += count_filler_words(user_text)
    
    # 3. Evaluation Engine
    eval_metrics = format_evaluation(ai_raw)
    eval_metrics["suggested_answer"] = suggested
    SESSION_STATE["turn_metrics"].append(eval_metrics)
    
    # 4. Text to Speech
    audio_out_filename = process_text_to_audio(next_q, AUDIO_DIR)
    
    return jsonify({
        "user_transcription": user_text,
        "ai_text": next_q,
        "metrics": eval_metrics,
        "question_rationale": ai_raw.get("question_rationale", ""),
        "answer_feedback": ai_raw.get("answer_feedback", ""),
        "audio_file": audio_out_filename
    })

@api_blueprint.route('/api/audio_chat', methods=['POST'])
def audio_chat():
    """
    Handles voice input, extracts text, and routes to the interview engine.
    """
    if 'audio' not in request.files:
        return jsonify({"error": "No audio data"}), 400
    
    audio_file = request.files['audio']
    filename = secure_filename(audio_file.filename)
    path = os.path.join(AUDIO_DIR, filename)
    audio_file.save(path)
    
    # 1. Speech to Text with Confidence
    transcription, confidence = process_audio_file(path)
    
    if not transcription:
        return jsonify({"error": "Could not understand audio. Please try again."}), 400
        
    SESSION_STATE["speech_confidence_scores"].append(confidence)
    
    # 2. LLM / Interview Engine
    ai_raw = process_interview_turn(SESSION_STATE["chat_history"], transcription, SESSION_STATE["resume_text"])
    next_q = ai_raw.get("next_question", "")
    suggested = ai_raw.get("suggested_answer", "No suggestion available.")
    
    # Update Session
    SESSION_STATE["chat_history"].append({"role": "user", "content": transcription})
    SESSION_STATE["chat_history"].append({"role": "assistant", "content": next_q})
    
    SESSION_STATE["filler_words_count"] += count_filler_words(transcription)
    
    # 3. Evaluation Engine
    eval_metrics = format_evaluation(ai_raw)
    eval_metrics["suggested_answer"] = suggested
    SESSION_STATE["turn_metrics"].append(eval_metrics)
    
    # 4. Text to Speech for the AI response
    audio_out_filename = process_text_to_audio(next_q, AUDIO_DIR)
    
    return jsonify({
        "user_transcription": transcription,
        "ai_text": next_q,
        "metrics": eval_metrics,
        "question_rationale": ai_raw.get("question_rationale", ""),
        "answer_feedback": ai_raw.get("answer_feedback", ""),
        "audio_file": audio_out_filename
    })

@api_blueprint.route('/api/get_audio/<filename>')
def get_audio(filename):
    return send_from_directory(AUDIO_DIR, filename)

@api_blueprint.route('/api/analyze_frame', methods=['POST'])
def analyze_frame():
    data = request.json
    frame_b64 = data.get('image', '')
    
    if not frame_b64:
        return jsonify({"error": "No image"}), 400
        
    emotion = analyze_emotion_from_frame(frame_b64)
    pose_feedback = analyze_pose_from_frame(frame_b64)
    eye_feedback = analyze_eye_contact_from_frame(frame_b64)
    
    # Track posture quality
    is_good_pose = 1 if "Good" in pose_feedback or "Perfect" in pose_feedback else 0
    SESSION_STATE["body_language_scores"].append(is_good_pose)
    
    # Track eye contact
    is_contact = 1 if "Camera" in eye_feedback else 0
    SESSION_STATE["eye_contact_scores"].append(is_contact)
    
    return jsonify({
        "emotion": emotion,
        "pose": pose_feedback,
        "eye_contact": eye_feedback
    })

@api_blueprint.route('/api/skill_gap', methods=['GET'])
def get_skill_gap():
    """
    Analyzes the gap between the candidate's resume and industry standards.
    """
    if not SESSION_STATE["resume_text"]:
        return jsonify({"error": "Resume not uploaded yet."}), 400
    
    if SESSION_STATE["skill_gap_analysis"]:
        # Ensure it always reflects ALL extracted skills
        SESSION_STATE["skill_gap_analysis"]["current_skills"] = SESSION_STATE["extracted_skills"]
        return jsonify(SESSION_STATE["skill_gap_analysis"])
    
    try:
        # Pass the already extracted skills to speed up and improve AI context
        analysis = analyze_skill_gap(SESSION_STATE["resume_text"], existing_skills=SESSION_STATE["extracted_skills"])
        
        # Overwrite/Merge LLM-generated skill list with our comprehensive internal list
        analysis["current_skills"] = list(set(analysis.get("current_skills", []) + SESSION_STATE["extracted_skills"]))
        SESSION_STATE["skill_gap_analysis"] = analysis
        return jsonify(analysis)
    except Exception as e:
        print(f"Error in /api/skill_gap route: {e}")
        return jsonify({
            "role": "Technical Professional",
            "current_skills": SESSION_STATE["extracted_skills"],
            "industry_requirements": ["Modern Technical Standards"],
            "missing_skills": ["Analysis currently unavailable due to server load."]
        })

@api_blueprint.route('/api/session_status', methods=['GET'])
def get_session_status():
    """
    Returns the current session state to the frontend (for page reloads).
    """
    return jsonify({
        "has_resume": bool(SESSION_STATE["resume_text"]),
        "skills": SESSION_STATE["extracted_skills"],
        "has_skill_gap": bool(SESSION_STATE["skill_gap_analysis"])
    })

@api_blueprint.route('/api/reset_session', methods=['POST'])
def reset_session():
    """
    Completely wipes the session state.
    """
    global SESSION_STATE
    SESSION_STATE["resume_text"] = ""
    SESSION_STATE["chat_history"] = []
    SESSION_STATE["turn_metrics"] = []
    SESSION_STATE["body_language_scores"] = []
    SESSION_STATE["filler_words_count"] = 0
    SESSION_STATE["extracted_skills"] = []
    SESSION_STATE["skill_gap_analysis"] = None
    SESSION_STATE["eye_contact_scores"] = []
    SESSION_STATE["speech_confidence_scores"] = []
    return jsonify({"message": "Session reset successfully"})
