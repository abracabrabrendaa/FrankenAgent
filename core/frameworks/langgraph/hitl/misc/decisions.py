from typing import Dict, Any

def apply_human_edits(result: Dict[str, Any], human_decision: Dict[str, Any], 
                      hitl_config: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    """Apply human edits to the result based on the decision."""
    
    updated_result = result.copy()
    
    # Check if human approved or rejected
    decision = human_decision.get('decision', 'APPROVE')
    
    if decision == 'APPROVE':
        updated_result['approved'] = True
        updated_result['hitl_notes'] = human_decision.get('feedback', 'Approved by human')
        
        # Apply any edits if provided
        if 'edits' in human_decision:
            artifact_key = hitl_config.get('artifact_key', 'output')
            if artifact_key in updated_result:
                updated_result[artifact_key] = human_decision['edits']
    
    elif decision == 'REJECT':
        updated_result['approved'] = False
        updated_result['hitl_notes'] = human_decision.get('feedback', 'Rejected by human')
        updated_result['hitl_feedback'] = human_decision.get('feedback', '')
    
    elif decision == 'MODIFY':
        updated_result['approved'] = True
        updated_result['hitl_notes'] = human_decision.get('feedback', 'Modified by human')
        # Legacy alias: modifications -> edits (one place only)
        if 'modifications' in human_decision and 'edits' not in human_decision:
            human_decision['edits'] = human_decision['modifications']
        if 'edits' in human_decision:
            artifact_key = hitl_config.get('artifact_key', 'output')
            if artifact_key in updated_result:
                updated_result[artifact_key] = human_decision['edits']
    
    # Add HITL metadata
    updated_result['hitl_metadata'] = {
        'node_name': human_decision.get('node_name', 'unknown'),
        'decision': decision,
        'timestamp': human_decision.get('timestamp', ''),
        'reviewer': human_decision.get('reviewer', 'human')
    }

    return updated_result
