import json
import requests

def generate_feedback_and_question(chat_history, user_answer, context_data):
    """
    Communicates with local LLaMA 3 via Ollama. 
    It evaluates the user's answer and determines the next question.
    """
    system_prompt = f"""You are an expert technical interviewer and AI HR Assistant.
The candidate's resume context is:
{context_data}

Rules:
1. Refer ONLY to the candidate's actual experience from the resume. Do NOT hallucinate skills or roles.
2. For every turn, identify a NEW skill, project, or experience from the resume that has not been discussed yet in the chat history.
3. Your goal is to cover different aspects of the resume in each question.
4. Provide a 'suggested_answer' that represents an ideal response based on the resume content for the current question.
18. Your evaluation should specifically look for the STAR (Situation, Task, Action, Result) method in behavior questions.
19. If the candidate's response is extremely short (e.g., less than 40 words or just a one-liner), you MUST realistically challenge them. Your NEXT question should NOT move to a new topic, but instead ask for "technical depth," "implementation details," or a "specific example."

20. Validate and Evaluate their latest response:
21. Technical_Score (0-10) - strictly based on factual accuracy and depth.
22. Communication_Clarity (0-10) - based on structure, STAR method adherence, and fluff-free delivery.
23. Determine their apparent confidence (High, Medium, Low).
24. Identify a weakness in their answer.
25. Give a suggestion for improvement.
26. Provide a 'question_rationale' explaining why you are asking the NEXT question and what it evaluates.
27. Provide an 'answer_feedback' explaining the user's latest response in detail (strengths/weaknesses).
28. Provide the NEXT interview question. If the previous answer was vague, the next question MUST be a deep-dive follow-up on the SAME topic.

You MUST respond strictly in the following JSON format:
{{
    "next_question": "Based on your different experience in [New Topic], can you tell me...",
    "suggested_answer": "An ideal answer would be...",
    "question_rationale": "I am asking this because your resume mentions [Skill] and I want to test your [Ability]...",
    "answer_feedback": "Your previous answer was strong in technical accuracy but could be more concise regarding [Point]...",
    "evaluation": {{
        "Technical_Score": "8/10",
        "Communication_Clarity": "7/10",
        "Confidence": "Medium",
        "Weakness": "Lack of depth in...",
        "Suggestion": "Improve..."
    }}
}}
Respond with ONLY the JSON object, absolutely no other text.
"""
    messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_history:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_answer})

    try:
        response = requests.post("http://localhost:11434/api/chat", json={
            "model": "llama3:latest",
            "messages": messages,
            "stream": False,
            "format": "json"
        }, timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            content = result["message"]["content"]
            try:
                return json.loads(content)
            except json.JSONDecodeError as e:
                print(f"JSON Parsing Error: {e}, Content: {content}")
        else:
            print(f"Ollama API Error: {response.status_code}, {response.text}")
    except Exception as e:
        print(f"Ollama Connection Error: {e}")
        
    return {
        "next_question": "That's very interesting. Can you tell me more about another project or a specific technical challenge you've faced that isn't already in the chat transcript?",
        "suggested_answer": "I would talk about my experience with [Missing Skill] and how I solved [Problem]...",
        "question_rationale": "I am asking this to diversify the technical discussion and probe your deeper problem-solving abilities.",
        "answer_feedback": "Your previous explanation was good, Let's try to dive deeper into other areas of your expertise.",
        "evaluation": {
            "Technical_Score": "8/10",
            "Communication_Clarity": "8/10",
            "Confidence": "High",
            "Weakness": "N/A",
            "Suggestion": "Try to provide more quantified results for your projects."
        }
    }

def generate_final_evaluation(chat_history):
    """
    Analyzes the entire chat history to provide a final summary report.
    """
    system_prompt = """You are a senior hiring manager. Review the provided interview transcript.
Provide a final summary evaluation with scores (0-100) for:
1. Technical Proficiency
2. Communication Skills
3. Overall Confidence

Also provide a closing summary and three key areas for growth.

Respond strictly in JSON:
{
    Provide a final summary evaluation with scores (0-100).
    Important: Use ONLY the following keys in your JSON response:
    - "technical_score": (int 0-100)
    - "communication_score": (int 0-100)
    - "confidence_score": (int 0-100)
    - "summary": (A detailed paragraph of performance)
    - "growth_areas": (List of 3 specific actionable advice)

    Respond strictly in JSON format. No additional text.
    """
    messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_history:
        messages.append({"role": msg["role"], "content": msg["content"]})

    try:
        response = requests.post("http://localhost:11434/api/chat", json={
            "model": "llama3:latest",
            "messages": messages,
            "stream": False,
            "format": "json"
        }, timeout=60) # Increased timeout for comprehensive transcription analysis
        
        if response.status_code == 200:
            return json.loads(response.json()["message"]["content"])
    except Exception as e:
        print(f"Final Eval Error: {e}")
        
    return {
        "technical_score": 70,
        "communication_score": 70,
        "confidence_score": 70,
        "summary": "Interview completed. You demonstrated solid foundational knowledge.",
        "growth_areas": ["Deep dive into architecture", "Clearer articulation of impact", "More consistent eye contact"]
    }

def generate_initial_question(resume_text):
    """
    Generates a tailoring first question based on the candidate's resume.
    """
    system_prompt = f"""136. Based on this resume context, generate a professional first interview question to start the session.
137. Resume: {resume_text}
138. 
139. Respond strictly in the following JSON format:
140: {{
141:     "next_question": "Based on your experience with [Skill/Project], can you describe...",
142:     "suggested_answer": "I would highlight my role in...",
143:     "question_rationale": "I am starting with this because [Project] is the most prominent technical highlight on your resume."
144: }}
145: Respond with ONLY JSON.
146: """
    try:
        response = requests.post("http://localhost:11434/api/chat", json={
            "model": "llama3:latest",
            "messages": [{"role": "system", "content": system_prompt}],
            "stream": False,
            "format": "json"
        }, timeout=25)
        
        if response.status_code == 200:
            result = response.json()
            content = result["message"]["content"]
            try:
                return json.loads(content)
            except json.JSONDecodeError as e:
                print(f"JSON Parsing Error: {e}, Content: {content}")
        else:
            print(f"Ollama API Error: {response.status_code}, {response.text}")
    except Exception as e:
        print(f"Ollama Connection Error: {e}")

    return {
        "next_question": "I see you have an interesting background. Can you introduce yourself and walk me through your most significant project?",
        "suggested_answer": "I would start by introducing my technical stack and Then diving into the architecture of my main project."
    }

def extract_skills_from_resume(resume_text):
    """
    Extracts a list of technical and coding skills from the resume text using LLaMA 3.
    Uses a keyword-based backup if the AI fails or times out.
    """
    # 1. AI-based Extraction (Primary)
    system_prompt = f"""You are an expert technical recruiter and resume analyzer.
Identify and extract ALL technical skills, programming languages, frameworks, cloud platforms, and dev tools from the resume.
Rules:
- Professional labels only (e.g., 'Python' not 'Programming in Python').
- Remove generic terms like 'Teamwork' or 'Communication'.
- Extract only specialized technical skills.

Respond strictly in JSON:
{{
    "skills": ["Skill 1", "Skill 2", ...]
}}
Resume:
{resume_text}
"""
    try:
        response = requests.post("http://localhost:11434/api/chat", json={
            "model": "llama3:latest",
            "messages": [{"role": "system", "content": system_prompt}],
            "stream": False,
            "format": "json"
        }, timeout=60) # Increased timeout for comprehensive extraction
        
        if response.status_code == 200:
            result = response.json()
            content = result["message"]["content"]
            try:
                data = json.loads(content)
                ai_skills = data.get("skills", [])
                if ai_skills: return ai_skills
            except json.JSONDecodeError:
                print(f"Failed to parse skill JSON: {content}")
    except Exception as e:
        print(f"AI Skill Extraction Failed: {e}")

    # 2. Keyword-based Safety Net (Backup)
    # This ensures the user always sees skills even if Ollama is busy/fails.
    tech_keywords = [
        "Python", "Java", "Javascript", "TypeScript", "React", "Next.JS", "Angular", "Vue",
        "Node.js", "Express", "Django", "Flask", "Spring Boot", "C++", "C#", "Go", "Rust",
        "SQL", "PostgreSQL", "MongoDB", "Redis", "MySQL", "AWS", "Azure", "GCP", "Docker",
        "Kubernetes", "Git", "Jenkins", "Terraform", "Linux", "ML", "AI", "PyTorch", "TensorFlow",
        "PHP", "Laravel", "HTML", "CSS", "Tailwind", "Bootstrap", "Redux", "GraphQL", "Ruby",
        "Rails", "Swift", "Kotlin", "Android", "iOS", "Flutter", "Dart", "C", "Haskell", "Scala",
        "Elixir", "Spring", "Svelte", "FastAPI", "Pandas", "NumPy", "Scikit-Learn", "Keras",
        "Snowflake", "BigQuery", "Tableau", "Power BI", "Spark", "Hadoop", "Kafka"
    ]
    backup_skills = []
    text_lower = resume_text.lower()
    for kw in tech_keywords:
        if f" {kw.lower()}" in f" {text_lower} " or f"\n{kw.lower()}" in f"\n{text_lower}\n":
            backup_skills.append(kw)
    
    return backup_skills if backup_skills else ["Technical Background"]

def analyze_skill_gap(resume_text, existing_skills=None):
    """
    Identifies the target role, current skills, industry requirements, and the gap.
    """
    skills_context = f"Current identified skills: {', '.join(existing_skills)}" if existing_skills else "Extract skills from the resume."
    
    system_prompt = f"""You are an expert technical recruiter and industry analyst.
Analyze the following resume and provide a skill gap analysis.

Context: {skills_context}

1. Identify the likely 'Target Role' for this candidate.
2. List 'Current Skills' found in the resume.
3. List 'Industry Requirements' for that role (skills they SHOULD have to be competitive).
4. Identify 'Missing Skills' (the gap).

Respond strictly in JSON format:
{{
    "role": "Software Engineer",
    "current_skills": ["Python", "Flask"],
    "industry_requirements": ["Docker", "Kubernetes", "System Design"],
    "missing_skills": ["Docker", "System Design basics"]
}}
Resume:
{resume_text}
"""
    try:
        response = requests.post("http://localhost:11434/api/chat", json={
            "model": "llama3:latest",
            "messages": [{"role": "system", "content": system_prompt}],
            "stream": False,
            "format": "json"
        }, timeout=90) # Increased timeout for deep analysis
        
        if response.status_code == 200:
            content = response.json()["message"]["content"]
            try:
                data = json.loads(content)
                # If we have existing_skills, ensure they are prioritized/merged
                if existing_skills:
                    data["current_skills"] = list(set(data.get("current_skills", []) + existing_skills))
                return data
            except json.JSONDecodeError:
                print(f"Failed to parse skill gap JSON: {content}")
    except Exception as e:
        print(f"Skill Gap Analysis Failed: {e}")

    return {
        "role": "Technical Professional",
        "current_skills": existing_skills if existing_skills else ["Extracted from Resume"],
        "industry_requirements": ["Modern Tech Stack", "Clean Code", "System Design"],
        "missing_skills": ["Detailed analysis timed out. Please try again."]
    }
