"""
Example evaluation prompts for student innovation assessment.
This is a sanitized version - replace with your domain-specific prompts.
"""

def build_evaluation_messages(problem: str, solution: str) -> list:
    """
    Build messages for LLM evaluation with structured criteria.
    
    Args:
        problem: Student's problem statement
        solution: Student's proposed solution
        
    Returns:
        List of messages formatted for LLM API
    """
    
    system_prompt = """You are an expert evaluator of student innovations. 
    
    Evaluate the following student submission across these 5 dimensions:
    1. NOVELTY (1-10): How new and creative is the approach?
    2. USEFULNESS (1-10): How valuable would this solution be?
    3. FEASIBILITY (1-10): How realistic is implementation?
    4. SCALABILITY (1-10): Can this solution scale up?
    5. SUSTAINABILITY (1-10): Is this environmentally sustainable?
    
    IMPORTANT INSTRUCTIONS:
    - Consider that these are school students (grades 6-12)
    - Provide specific evidence for each score
    - Be encouraging but maintain academic rigor
    - Respond in JSON format with scores and detailed reasoning
    
    Example response format:
    {
        "scores": {
            "novelty": 7,
            "usefulness": 6,
            "feasibility": 5,
            "scalability": 4,
            "sustainability": 8
        },
        "reasoning": {
            "novelty": "Specific evidence for novelty score...",
            "usefulness": "Specific evidence for usefulness score...",
            "feasibility": "Specific evidence for feasibility score...",
            "scalability": "Specific evidence for scalability score...",
            "sustainability": "Specific evidence for sustainability score..."
        }
    }
    """
    
    user_prompt = f"""Problem Statement: {problem}

Proposed Solution: {solution}

Please evaluate this submission according to the criteria above."""
    
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

def get_evaluation_criteria():
    """Return detailed evaluation criteria for each metric."""
    return {
        "novelty": {
            "1-2": "Extremely common solution, no creativity",
            "3-4": "Minor adaptations of existing solutions", 
            "5-6": "Some original thinking, moderate novelty",
            "7-8": "Original approach with creative elements",
            "9-10": "Highly innovative, breakthrough thinking"
        },
        "usefulness": {
            "1-2": "No clear benefit or value",
            "3-4": "Limited usefulness, niche application",
            "5-6": "Moderately useful, addresses real needs",
            "7-8": "Highly useful, significant impact potential",
            "9-10": "Exceptionally valuable, transformative potential"
        },
        "feasibility": {
            "1-2": "Not feasible with current resources/technology",
            "3-4": "Possible but requires significant resources",
            "5-6": "Achievable with moderate effort and resources",
            "7-8": "Realistic implementation, well-planned approach",
            "9-10": "Highly feasible, clear implementation path"
        },
        "scalability": {
            "1-2": "Cannot be scaled beyond initial implementation",
            "3-4": "Limited scaling potential, significant barriers",
            "5-6": "Moderate scaling potential with adaptation",
            "7-8": "Good scaling potential, manageable challenges",
            "9-10": "Excellent scaling potential, minimal barriers"
        },
        "sustainability": {
            "1-2": "Environmentally harmful or unsustainable",
            "3-4": "Some environmental concerns, mixed impact",
            "5-6": "Neutral environmental impact",
            "7-8": "Environmentally beneficial, sustainable approach",
            "9-10": "Highly sustainable, significant environmental benefits"
        }
    }