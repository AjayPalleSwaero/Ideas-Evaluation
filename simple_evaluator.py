"""
Simple innovation evaluator - clean function that takes CID, Problem, Solution, LLM model
and returns JSON with evaluation and feedback using actual API cost/token data
"""

import os
import json
import time
from typing import Dict, Any, Optional, Literal
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from config/.env
load_dotenv("config/.env")

# Import prompt modules
from evaluation_prompts import build_evaluation_messages
from feedback_prompts import build_combined_feedback_messages

# LLM SDK imports
try:
    from openai import OpenAI as OpenAIClient
except ImportError:
    OpenAIClient = None

try:
    import google.generativeai as genai
except ImportError:
    genai = None


def _call_openai(api_key: str, model: str, messages: list, max_tokens: int = 500) -> tuple[str, dict]:
    """Call OpenAI API and return response with usage metrics"""
    if OpenAIClient is None:
        raise RuntimeError("openai SDK not installed")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY missing")
    
    client = OpenAIClient(api_key=api_key)
    
    try:
        if "gpt-5" in model.lower():
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                max_completion_tokens=max_tokens
            )
        else:
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.0,
                max_tokens=max_tokens
            )
        
        # Extract usage data from API response
        usage = resp.usage
        usage_data = {
            "prompt_tokens": usage.prompt_tokens if usage else 0,
            "completion_tokens": usage.completion_tokens if usage else 0,
            "total_tokens": usage.total_tokens if usage else 0,
            "total_cost": getattr(usage, 'total_cost', 0.0) if usage else 0.0  # Use API cost if available
        }
        
        return resp.choices[0].message.content.strip(), usage_data
        
    except Exception as e:
        raise RuntimeError(f"OpenAI API error: {str(e)}")


def _call_gemini(api_key: str, model: str, messages: list, max_tokens: int = 500) -> tuple[str, dict]:
    """Call Gemini API and return response with usage metrics"""
    if genai is None:
        raise RuntimeError("google-generativeai SDK not installed")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing")
    
    genai.configure(api_key=api_key)
    m = genai.GenerativeModel(model)
    
    # Convert messages to single prompt
    prompt_parts = []
    for msg in messages:
        role = msg["role"].upper()
        content = msg["content"]
        prompt_parts.append(f"{role}:\n{content}")
    
    prompt = "\n\n".join(prompt_parts) + "\n\nReturn ONLY a valid JSON object as specified."
    
    try:
        resp = m.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.0,
                max_output_tokens=max_tokens
            )
        )
        
        # Extract text from response
        raw = ""
        try:
            if getattr(resp, "text", None):
                raw = resp.text.strip()
        except Exception as e:
            pass
        
        if not raw:
            parts = []
            for c in (getattr(resp, "candidates", []) or []):
                content = getattr(c, "content", None)
                if content and getattr(content, "parts", None):
                    for p in content.parts:
                        t = getattr(p, "text", None)
                        if t:
                            parts.append(t)
            raw = "\n".join(parts).strip()
        
        if not raw:
            raise RuntimeError("Gemini returned empty response")
        
        # Extract usage data from API response
        usage = getattr(resp, 'usage_metadata', None)
        usage_data = {
            "prompt_tokens": usage.prompt_token_count if usage else 0,
            "completion_tokens": usage.candidates_token_count if usage else 0,
            "total_tokens": usage.total_token_count if usage else 0,
            "total_cost": 0.0  # Gemini doesn't provide cost in response
        }
        
        return raw, usage_data
        
    except Exception as e:
        raise RuntimeError(f"Gemini API error: {str(e)}")


def _parse_json_response(response: str) -> dict:
    """Parse JSON from API response, handling markdown code blocks"""
    import re
    
    # Clean the response
    response = response.strip()
    
    # Remove markdown code blocks if present
    if response.startswith("```json"):
        response = response[7:]  # Remove ```json
    elif response.startswith("```"):
        response = response[3:]   # Remove ```
    
    if response.endswith("```"):
        response = response[:-3]  # Remove trailing ```
    
    response = response.strip()
    
    # Try direct JSON parse first
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON object with regex (non-greedy)
    match = re.search(r"\{.*?\}\s*(?=\n|$)", response, flags=re.DOTALL)
    if not match:
        # Try greedy match as fallback
        match = re.search(r"\{.*\}", response, flags=re.DOTALL)
    
    if not match:
        raise ValueError("No JSON object found in response")
    
    json_str = match.group(0)
    
    # Try multiple parsing strategies
    parsing_attempts = [
        lambda x: json.loads(x),  # Direct parse
        lambda x: json.loads(x.split('\n')[0]),  # First line only
        lambda x: json.loads('\n'.join(x.split('\n')[:20])),  # First 20 lines
        # Find complete JSON object
        lambda x: json.loads(re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', x).group(0) if re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', x) else x)
    ]
    
    for attempt in parsing_attempts:
        try:
            return attempt(json_str)
        except (json.JSONDecodeError, AttributeError):
            continue
    
    raise ValueError(f"Failed to parse JSON after multiple attempts. Content: {json_str[:200]}...")


def evaluate_innovation(cid: str, problem: str, solution: str, llm_model: str = "gpt-4o", 
                       mode: Literal["evaluation", "feedback", "all"] = "all",
                       api_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Evaluate innovation and/or generate feedback - simple clean function
    
    Args:
        cid: Competition/Case ID
        problem: Problem statement
        solution: Proposed solution
        llm_model: Model to use (gpt-4o, gpt-4o-mini, gemini-1.5-flash, etc.)
        mode: "evaluation" for scores only, "feedback" for feedback only, "all" for both
        api_key: API key (if not provided, uses environment variables)
    
    Returns:
        JSON dict with evaluation and/or feedback matching raw_data_complete/json format
    """
    timestamp = datetime.now().isoformat()
    
    try:
        # Determine provider and get API key
        if "gpt" in llm_model.lower():
            provider = "openai"
            key = api_key or os.getenv("OPENAI_API_KEY")
            # Fix GPT-5 model mapping
            if llm_model == "gpt-5":
                llm_model = "gpt-5-chat-latest"  # Use working GPT-5 variant
        elif "gemini" in llm_model.lower():
            provider = "gemini"
            key = api_key or os.getenv("GEMINI_API_KEY")
            # Map to correct model paths
            if llm_model == "gemini-2.5-flash":
                llm_model = "gemini-2.5-flash"  # Keep simple name
            elif not llm_model.startswith("models/"):
                # For other gemini models, add models/ prefix if needed
                pass
        else:
            raise ValueError(f"Unsupported model: {llm_model}")
        
        # Initialize result structure
        result = {
            "metadata": {
                "cid": cid,
                "timestamp": timestamp,
                "llm_model": llm_model,
                "mode": mode,
                "total_cost_usd": 0.0,
                "total_tokens": 0,
                "total_time_seconds": 0.0
            },
            "input": {
                "problem": problem,
                "solution": solution
            },
            "evaluation": {
                "scores": {
                    "novelty": {"score": None, "reason": ""},
                    "usefulness": {"score": None, "reason": ""},
                    "feasibility": {"score": None, "reason": ""},
                    "scalability": {"score": None, "reason": ""},
                    "sustainability": {"score": None, "reason": ""}
                },
                "usage_metrics": None
            },
            "feedback": {
                "student_feedback": "",
                "idea_feedback": "",
                "student_usage_metrics": None,
                "idea_usage_metrics": None
            },
            "errors": {
                "evaluation_error": "",
                "feedback_error": ""
            }
        }
        
        total_cost = 0.0
        total_tokens = 0
        total_time = 0.0
        
        # Step 1: Evaluation (if requested)
        if mode in ["evaluation", "all"]:
            start_time = time.time()
            eval_messages = build_evaluation_messages(problem, solution)
            
            if provider == "openai":
                eval_response, eval_usage = _call_openai(key, llm_model, eval_messages)
            else:
                eval_response, eval_usage = _call_gemini(key, llm_model, eval_messages, max_tokens=15000)
            
            eval_time = time.time() - start_time
            
            # Parse evaluation JSON
            eval_data = _parse_json_response(eval_response)
            
            # Extract scores (handle both flat and nested formats)
            for param in ["Novelty", "Usefulness", "Feasibility", "Scalability", "Sustainability"]:
                param_data = eval_data.get(param, {})
                if isinstance(param_data, dict):
                    score = param_data.get("score")
                    reason = param_data.get("reason", "")
                else:
                    score = param_data
                    reason = ""
                
                # Convert score to float if possible
                try:
                    score = float(score) if score is not None else None
                except (ValueError, TypeError):
                    score = None
                
                result["evaluation"]["scores"][param.lower()] = {
                    "score": score,
                    "reason": str(reason).strip()
                }
            
            # Add evaluation usage metrics
            result["evaluation"]["usage_metrics"] = {
                "timestamp": timestamp,
                "provider": provider,
                "model": llm_model,
                "operation": "evaluation",
                "prompt_tokens": eval_usage["prompt_tokens"],
                "completion_tokens": eval_usage["completion_tokens"],
                "total_tokens": eval_usage["total_tokens"],
                "prompt_cost": 0.0,
                "completion_cost": 0.0,
                "total_cost": eval_usage["total_cost"],
                "response_time_seconds": eval_time,
                "cid": cid,
                "error": ""
            }
            
            total_cost += eval_usage["total_cost"]
            total_tokens += eval_usage["total_tokens"]
            total_time += eval_time
        
        # Step 2: Feedback (if requested)
        if mode in ["feedback", "all"]:
            start_time = time.time()
            feedback_messages = build_combined_feedback_messages(problem, solution)
            
            if provider == "openai":
                feedback_response, feedback_usage = _call_openai(key, llm_model, feedback_messages, max_tokens=4000)
            else:
                feedback_response, feedback_usage = _call_gemini(key, llm_model, feedback_messages, max_tokens=8000)
            
            feedback_time = time.time() - start_time
            
            # Parse feedback JSON
            feedback_data = _parse_json_response(feedback_response)
            result["feedback"]["student_feedback"] = feedback_data.get("student_feedback", "").strip()
            result["feedback"]["idea_feedback"] = feedback_data.get("idea_feedback", "").strip()
            
            # Add feedback usage metrics
            result["feedback"]["student_usage_metrics"] = {
                "timestamp": timestamp,
                "provider": provider,
                "model": llm_model,
                "operation": "combined_feedback",
                "prompt_tokens": feedback_usage["prompt_tokens"],
                "completion_tokens": feedback_usage["completion_tokens"],
                "total_tokens": feedback_usage["total_tokens"],
                "prompt_cost": 0.0,
                "completion_cost": 0.0,
                "total_cost": feedback_usage["total_cost"],
                "response_time_seconds": feedback_time,
                "cid": cid,
                "error": ""
            }
            
            total_cost += feedback_usage["total_cost"]
            total_tokens += feedback_usage["total_tokens"]
            total_time += feedback_time
        
        # Update totals
        result["metadata"]["total_cost_usd"] = total_cost
        result["metadata"]["total_tokens"] = total_tokens
        result["metadata"]["total_time_seconds"] = total_time
        
        return result
        
    except Exception as e:
        # Return error response
        result["errors"]["evaluation_error" if mode in ["evaluation", "all"] else "feedback_error"] = str(e)
        return result


# Example usage
if __name__ == "__main__":
    # Test evaluation only
    result_eval = evaluate_innovation(
        cid="TEST123",
        problem="Students forget to bring their textbooks to class",
        solution="A smart locker system with RFID that reminds students which books to bring",
        llm_model="gpt-4o-mini",
        mode="evaluation"
    )
    print("EVALUATION ONLY:")
    print(json.dumps(result_eval, indent=2))
    
    # Test feedback only
    result_feedback = evaluate_innovation(
        cid="TEST123", 
        problem="Students forget to bring their textbooks to class",
        solution="A smart locker system with RFID that reminds students which books to bring",
        llm_model="gpt-4o-mini",
        mode="feedback"
    )
    print("\nFEEDBACK ONLY:")
    print(json.dumps(result_feedback, indent=2))
    
    # Test both (default)
    result_all = evaluate_innovation(
        cid="TEST123",
        problem="Students forget to bring their textbooks to class", 
        solution="A smart locker system with RFID that reminds students which books to bring",
        llm_model="gpt-4o-mini"
    )
    print("\nBOTH (DEFAULT):")
    print(json.dumps(result_all, indent=2))