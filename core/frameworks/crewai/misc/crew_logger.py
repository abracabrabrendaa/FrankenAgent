#!/usr/bin/env python3

import time
import logging
import json
import re
from datetime import datetime
from typing import Any, Dict, Optional
from crew_core.analysis_utils import analyze_search_effectiveness, extract_stage_breakdown, analyze_workflow_performance

# Configure simple logging with Windows encoding support
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crew_core/crew_execution.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class CrewLogger:
    """Simple logging for CrewAI agent execution"""
    
    def __init__(self, workflow_name: str):
        self.workflow_name = workflow_name
        self.logger = logging.getLogger(f"crew.{workflow_name}")
        self.start_time = None
        self.agent_logs = []
    
    def log_workflow_start(self):
        """Log workflow start"""
        self.start_time = time.time()
        self.logger.info(f"🚀 WORKFLOW START: {self.workflow_name}")
    
    def log_agent_start(self, agent_name: str, task_description: str):
        """Log agent task start"""
        self.logger.info(f"👤 AGENT START: {agent_name}")
        self.logger.info(f"📋 TASK: {task_description[:100]}...")
        
        agent_log = {
            "agent": agent_name,
            "start_time": datetime.now().isoformat(),
            "task": task_description
        }
        self.agent_logs.append(agent_log)
    
    def log_agent_completion(self, agent_name: str, input_count: int = 0, output_count: int = 0, success: bool = True):
        """Log agent task completion"""
        duration = time.time() - self.start_time if self.start_time else 0
        
        self.logger.info(f"✅ AGENT COMPLETE: {agent_name}")
        self.logger.info(f"📊 METRICS: Input={input_count}, Output={output_count}, Success={success}")
        
        # Update the last agent log
        if self.agent_logs:
            self.agent_logs[-1].update({
                "end_time": datetime.now().isoformat(),
                "input_count": input_count,
                "output_count": output_count,
                "success": success,
                "duration_seconds": round(duration, 2)
            })
    
    def log_workflow_completion(self, final_result: str, metrics: Optional[Dict] = None):
        """Log workflow completion with enhanced analysis"""
        total_duration = time.time() - self.start_time if self.start_time else 0
        
        # Ensure minimum duration for logging accuracy
        if total_duration < 0.1:
            total_duration = 0.1  # Minimum 0.1 seconds for logging
        
        self.logger.info(f"🎯 WORKFLOW COMPLETE: {self.workflow_name}")
        self.logger.info(f"⏱️  TOTAL DURATION: {round(total_duration, 2)}s")
        
        # Initialize analysis variables
        search_effectiveness = {}
        stage_breakdown = {}
        performance = {}
        
        if metrics:
            self.logger.info(f"📈 FINAL METRICS: {json.dumps(metrics, indent=2)}")
            
            # Analyze search effectiveness
            search_effectiveness = analyze_search_effectiveness(metrics)
            if search_effectiveness:
                self.logger.info(f"🔍 SEARCH EFFECTIVENESS: {json.dumps(search_effectiveness, indent=2)}")
            
            # Log stage breakdown if available
            stage_breakdown = extract_stage_breakdown(metrics)
            if stage_breakdown:
                self.logger.info(f"📊 STAGE BREAKDOWN: {json.dumps(stage_breakdown, indent=2)}")
            
            # Analyze workflow performance
            performance = analyze_workflow_performance(metrics, total_duration)
            if performance.get('efficiency_metrics'):
                self.logger.info(f"⚡ PERFORMANCE: {json.dumps(performance, indent=2)}")
        
        # Save detailed log
        workflow_log = {
            "workflow": self.workflow_name,
            "start_time": self.start_time,
            "total_duration": round(total_duration, 2),
            "agent_executions": metrics.get('agent_executions', []) if metrics else [],
            "final_metrics": metrics,
            "search_effectiveness": search_effectiveness,
            "stage_breakdown": stage_breakdown,
            "performance_analysis": performance,
            "final_result_preview": final_result[:200] + "..." if len(final_result) > 200 else final_result
        }
        
        with open(f'crew_core/workflow_logs/{self.workflow_name}_{int(time.time())}.json', 'w', encoding='utf-8') as f:
            json.dump(workflow_log, f, indent=2)
        
        self.logger.info(f"💾 LOG SAVED: workflow_logs/{self.workflow_name}_{int(time.time())}.json")

def extract_metrics_from_text(text: str) -> Dict[str, Any]:
    """Extract comprehensive metrics from agent response text"""
    metrics = {}
    
    # Extract agent execution data
    agent_executions = []
    agent_start_pattern = r'AGENT_START:\s*([^\n]+)'
    agent_complete_pattern = r'AGENT_COMPLETE:\s*([^\n]+)'
    
    # Find all agent start/complete pairs
    start_matches = re.findall(agent_start_pattern, text)
    complete_matches = re.findall(agent_complete_pattern, text)
    
    for i, agent_name in enumerate(start_matches):
        if i < len(complete_matches):
            agent_executions.append({
                "agent": agent_name.strip(),
                "status": "completed",
                "start_found": True,
                "complete_found": True
            })
    
    if agent_executions:
        metrics['agent_executions'] = agent_executions
    
    # Comprehensive patterns for all stages
    patterns = {
        # Structured event data patterns
        'event_count': r'EVENT_DATA:\s*\n((?:\d+\.\s*Title:.*?\n\s*Source:.*?\n)+)',
        'event_title': r'Title:\s*([^\n]+)',
        'event_date': r'Date:\s*([^\n]+)',
        'event_venue': r'Venue:\s*([^\n]+)',
        'event_type': r'Event Type:\s*([^\n]+)',
        'event_score': r'Score:\s*(\d+)',
        'event_url': r'URL:\s*([^\n]+)',
        'event_source': r'Source:\s*([^\n]+)',
        
        # Stage metrics patterns
        'stage_input': r'Input:\s*(\d+)\s*events',
        'stage_output': r'Output:\s*(\d+)\s*events',
        'stage_filtered': r'Filtered:\s*(\d+)\s*events',
        'stage_quality': r'Quality:\s*([^\n]+)',
        
        # Summary patterns
        'final_events': r'Final events:\s*(\d+)',
        'final_networking': r'Networking:\s*(\d+)',
        'final_meetups': r'Meetups:\s*(\d+)',
        'best_search_terms': r'Best search terms:\s*\[([^\]]+)\]',
        'quality_distribution': r'Quality distribution:\s*\[([^\]]+)\]'
    }
    
    for key, pattern in patterns.items():
        match = re.search(pattern, text)
        if match:
            if key in ['search_term', 'best_search_terms', 'location_patterns', 'date_patterns', 
                      'event_type_distribution', 'top_scoring_events', 'best_search_terms_ranked', 
                      'quality_distribution', 'event_title', 'event_date', 'event_venue', 'event_type', 
                      'event_url', 'event_source', 'stage_quality', 'quality_distribution']:
                metrics[key] = match.group(1)
            elif key in ['event_score', 'stage_input', 'stage_output', 'stage_filtered', 'final_events', 
                        'final_networking', 'final_meetups']:
                try:
                    metrics[key] = int(match.group(1))
                except ValueError:
                    # Skip if can't convert to int
                    continue
            else:
                # For any other patterns, try to convert to int, skip if fails
                try:
                    metrics[key] = int(match.group(1))
                except ValueError:
                    continue
    
    return metrics 