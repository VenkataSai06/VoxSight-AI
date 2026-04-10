from ai_modules.llama3 import generate_feedback_and_question

def process_interview_turn(chat_history, user_text, context_data):
    """
    Orchestrates the LLM module to generate the next response and evaluate the candidate.
    """
    return generate_feedback_and_question(chat_history, user_text, context_data)
