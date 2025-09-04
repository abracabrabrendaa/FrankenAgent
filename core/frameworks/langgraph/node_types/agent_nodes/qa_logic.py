"""
QA Logic Module - Centralized QA processing and parsing functions
"""

import re
from typing import Dict, Any, List
from core.tools.logging.core.manager import get_logger

def parse_qa_response(text: str) -> Dict[str, Any]:
    """
    Centralized QA response parser that extracts verdict, reason, issues, and suggestions.
    Returns a standardized dict with all QA fields.
    """
    logger = get_logger()
    logger.emit("qa_analysis",
                  qa_verdict="PENDING",
                  confidence=0.0,
                  agent_spec_length=len(text),
                  code_length=0)
    
    # Normalize text
    text_upper = text.upper()
    text.lower()
    
    # Extract verdict - STRICT PARSING
    verdict = "FAIL"  # Default to FAIL
    verdict_found = False
    
    if "VERDICT:" in text_upper:
        for line in text.splitlines():
            line_upper = line.upper()
            if "VERDICT:" in line_upper:
                if "PASS" in line_upper:
                    verdict = "PASS"
                    verdict_found = True
                elif "FAIL" in line_upper:
                    verdict = "FAIL"
                    verdict_found = True
                else:
                    verdict = "FAIL"
                    verdict_found = True
                break
    
    # If no explicit VERDICT line, try to infer
    if not verdict_found:
        if any(word in text_upper for word in ["PASS", "APPROVED", "GOOD", "CORRECT", "VALID"]):
            verdict = "PASS"
        elif any(word in text_upper for word in ["FAIL", "REJECTED", "BAD", "INCORRECT", "INVALID", "ERROR"]):
            verdict = "FAIL"
        else:
            verdict = "FAIL"
    # Always return FAIL if verdict is not PASS
    if verdict not in ["PASS", "FAIL"]:
        verdict = "FAIL"
    
    # Extract other fields
    reason = "No explanation provided."
    issues = []
    suggestions = []
    
    for line in text.splitlines():
        line_lower = line.lower()
        if "reason:" in line_lower:
            reason = line.split(":", 1)[1].strip()
        elif "issues:" in line_lower:
            issues_text = line.split(":", 1)[1].strip()
            if issues_text and issues_text.lower() != "none":
                issues = [issue.strip() for issue in issues_text.split(",")]
        elif "suggestions:" in line_lower:
            suggestions_text = line.split(":", 1)[1].strip()
            if suggestions_text and suggestions_text.lower() != "none":
                suggestions = [suggestion.strip() for suggestion in suggestions_text.split(",")]
    
    # Ensure we have a valid reason
    if not reason or reason == "No explanation provided.":
        if verdict == "PASS":
            reason = "Code and specification appear to be correct and complete."
        else:
            reason = "Issues were found during QA review."
    
    # Categorize suggestions by priority and type
    categorized_suggestions = categorize_suggestions(suggestions)
    
    result = {
        "verdict": verdict,
        "reason": reason,
        "issues": issues,
        "suggestions": suggestions,
        "categorized_suggestions": categorized_suggestions
    }
    
    logger.emit("qa_analysis",
                  qa_verdict=verdict,
                  confidence=0.8 if verdict_found else 0.6,
                  issues=issues,
                  suggestions=suggestions,
                  agent_spec_length=len(text),
                  code_length=0)
    
    return result

def categorize_suggestions(suggestions: List[str]) -> Dict[str, List[str]]:
    """Categorize suggestions by type for better implementation"""
    categorized = {
        "validation": [],
        "error_handling": [],
        "performance": [],
        "output_quality": [],
        "other": []
    }
    
    for suggestion in suggestions:
        if any(word in suggestion.lower() for word in ["validate", "check", "input", "type"]):
            categorized["validation"].append(suggestion)
        elif any(word in suggestion.lower() for word in ["error", "exception", "handle", "try", "catch"]):
            categorized["error_handling"].append(suggestion)
        elif any(word in suggestion.lower() for word in ["timeout", "retry", "performance", "cache", "optimize"]):
            categorized["performance"].append(suggestion)
        elif any(word in suggestion.lower() for word in ["summary", "output", "quality", "format", "structure"]):
            categorized["output_quality"].append(suggestion)
        else:
            categorized["other"].append(suggestion)
    
    return categorized

def prioritize_suggestions(suggestions: List[str], max_priorities: int = 3) -> List[str]:
    """Prioritize suggestions by importance and return top N"""
    # Priority order: validation > error_handling > performance > output_quality > other
    priority_order = ["validation", "error_handling", "performance", "output_quality", "other"]
    
    categorized = categorize_suggestions(suggestions)
    prioritized = []
    
    # Take suggestions from each category in priority order
    for category in priority_order:
        if len(prioritized) >= max_priorities:
            break
        for suggestion in categorized[category]:
            if len(prioritized) >= max_priorities:
                break
            prioritized.append(suggestion)
    
    return prioritized

def extract_verdict(raw: str) -> str:
    """
    Extracts QA verdict (PASS or FAIL) from raw LLM response.
    """
    match = re.search(r"(PASS|FAIL)", raw.upper())
    return match.group(1) if match else "UNSURE"

def generate_qa_prompt(spec: str, code: str, goal: str = "") -> str:
    """
    Generate standardized QA prompt for code review.
    """
    return f"""You are a QA agent reviewing Python code for agent correctness.

Review the following code against the given specification and original goal. Provide a detailed analysis with:

- VERDICT: PASS or FAIL
- REASON: Detailed explanation of your decision
- ISSUES: List specific issues found (if any)
- SUGGESTIONS: List specific suggestions for improvement (if any)

IMPORTANT: You MUST respond using EXACTLY this format:
VERDICT: <PASS or FAIL>
REASON: <detailed reason>
ISSUES: <comma-separated list of issues>
SUGGESTIONS: <comma-separated list of suggestions>

ORIGINAL GOAL:
{goal}

AGENT SPECIFICATION:
{spec}

CODE:
{code}
"""

def generate_refinement_prompt(qa_result: Dict[str, Any], target_stage: str) -> str:
    """
    Generate a refinement prompt for the target stage based on QA feedback.
    """
    verdict = qa_result.get("verdict", "FAIL")
    reason = qa_result.get("reason", "")
    issues = qa_result.get("issues", [])
    suggestions = qa_result.get("suggestions", [])
    
    if target_stage == "designer":
        return f"""The QA agent found issues with the agent specification. Please refine the design:

QA VERDICT: {verdict}
QA REASON: {reason}
QA ISSUES: {', '.join(issues)}
QA SUGGESTIONS: {', '.join(suggestions)}

Please provide an improved agent specification that addresses these issues."""
    
    elif target_stage == "coder":
        return f"""The QA agent found issues with the generated code. Please refine the implementation:

QA VERDICT: {verdict}
QA REASON: {reason}
QA ISSUES: {', '.join(issues)}
QA SUGGESTIONS: {', '.join(suggestions)}

Please provide improved code that addresses these issues."""
    
    else:
        return f"""The QA agent found issues. Please refine the output:

QA VERDICT: {verdict}
QA REASON: {reason}
QA ISSUES: {', '.join(issues)}
QA SUGGESTIONS: {', '.join(suggestions)}

Please provide an improved output that addresses these issues."""

def validate_qa_result(qa_result: Dict[str, Any]) -> bool:
    """Validate that a QA result has the required fields"""
    required_fields = ["verdict", "reason"]
    return all(field in qa_result for field in required_fields)

def is_qa_verdict_valid(verdict: str) -> bool:
    """Check if a QA verdict is valid"""
    return verdict.upper() in ["PASS", "FAIL"]

def get_clean_qa_verdict(qa_result: Dict[str, Any]) -> Dict[str, Any]:
    """Get a clean QA verdict with only essential fields"""
    return {
        "verdict": qa_result.get("verdict", "FAIL"),
        "reason": qa_result.get("reason", "No reason provided"),
        "issues": qa_result.get("issues", []),
        "suggestions": qa_result.get("suggestions", [])
    } 