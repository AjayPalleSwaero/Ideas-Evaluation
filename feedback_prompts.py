"""
Example feedback prompts for providing constructive feedback to students.
This is a sanitized version - replace with your domain-specific prompts.
"""

def build_feedback_messages(problem: str, solution: str, evaluation_scores: dict) -> list:
    """
    Build messages for generating constructive feedback based on evaluation.
    
    Args:
        problem: Student's problem statement
        solution: Student's proposed solution
        evaluation_scores: Dictionary with scores for each metric
        
    Returns:
        List of messages formatted for LLM API
    """
    
    system_prompt = """You are a supportive mentor providing constructive feedback to students.

    Based on the evaluation scores provided, give encouraging and actionable feedback that:
    1. Acknowledges the student's efforts and creativity
    2. Highlights specific strengths in their solution
    3. Provides constructive suggestions for improvement
    4. Encourages continued innovation and learning
    
    Keep feedback appropriate for students aged 12-18. Be specific, actionable, and motivating.
    
    Structure your response with:
    - Strengths: What they did well
    - Areas for Growth: Specific suggestions for improvement
    - Next Steps: Concrete actions they could take
    """
    
    scores_text = "\n".join([f"{metric}: {score}/10" for metric, score in evaluation_scores.items()])
    
    user_prompt = f"""Student Submission:
Problem: {problem}
Solution: {solution}

Evaluation Scores:
{scores_text}

Please provide constructive feedback for this student."""
    
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

def generate_encouragement_prompt(low_score_areas: list) -> str:
    """Generate specific encouragement for areas with low scores."""
    
    encouragement_map = {
        "novelty": "Innovation comes with practice! Try brainstorming multiple solutions and combining ideas from different fields.",
        "usefulness": "Think about who would benefit from your solution and how it would improve their daily lives.",
        "feasibility": "Consider breaking your solution into smaller, achievable steps. What could you build or test first?",
        "scalability": "Imagine your solution working in one school, then ten schools. What would need to change?",
        "sustainability": "Think about the long-term impact. How can your solution be environmentally friendly?"
    }
    
    return "\n".join([encouragement_map.get(area, f"Keep working on {area}!") for area in low_score_areas])