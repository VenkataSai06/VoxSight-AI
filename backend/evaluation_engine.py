def parse_score(score_str):
    """
    Parses strings like "8/10" or "85/100" into a float 0-100.
    """
    try:
        if not score_str or '/' not in str(score_str):
            return 0.0
        parts = str(score_str).split('/')
        val = float(parts[0])
        total = float(parts[1])
        return (val / total) * 100
    except:
        return 0.0

def format_evaluation(ai_response_json):
    """
    Filters and enforces logic constraints on the evaluation output 
    returned by the interview engine.
    """
    evaluation = ai_response_json.get("evaluation", {})
    
    technical_raw = evaluation.get("Technical_Score", "0/10")
    clarity_raw = evaluation.get("Communication_Clarity", "0/10")
    
    return {
        "score": technical_raw,
        "clarity": clarity_raw,
        "score_numeric": parse_score(technical_raw),
        "clarity_numeric": parse_score(clarity_raw),
        "confidence": evaluation.get("Confidence", "Medium"),
        "weakness": evaluation.get("Weakness", "None"),
        "suggestion": evaluation.get("Suggestion", "None")
    }
