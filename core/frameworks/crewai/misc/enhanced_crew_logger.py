#!/usr/bin/env python3

import time
import logging
import json
import re
from datetime import datetime
from typing import Any, Dict, Optional, List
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

class EnhancedCrewLogger:
    """Enhanced logging for CrewAI agent execution with full data capture"""
    
    def __init__(self, workflow_name: str):
        self.workflow_name = workflow_name
        self.logger = logging.getLogger(f"crew.{workflow_name}")
        self.start_time = None
        self.agent_logs = []
        self.full_workflow_output = ""
        self.extracted_events = []
    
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
    
    def log_agent_completion(self, agent_name: str, agent_output: str = "", input_count: int = 0, output_count: int = 0, success: bool = True):
        """Log agent task completion with full output capture"""
        duration = time.time() - self.start_time if self.start_time else 0
        
        self.logger.info(f"✅ AGENT COMPLETE: {agent_name}")
        self.logger.info(f"📊 METRICS: Input={input_count}, Output={output_count}, Success={success}")
        
        # Capture full agent output
        if agent_output:
            self.logger.info(f"📝 AGENT OUTPUT LENGTH: {len(agent_output)} characters")
            self.full_workflow_output += f"\n\n=== {agent_name} OUTPUT ===\n{agent_output}\n"
        
        # Update the last agent log
        if self.agent_logs:
            self.agent_logs[-1].update({
                "end_time": datetime.now().isoformat(),
                "input_count": input_count,
                "output_count": output_count,
                "success": success,
                "duration_seconds": round(duration, 2),
                "output_length": len(agent_output) if agent_output else 0,
                "output_preview": agent_output[:200] + "..." if agent_output and len(agent_output) > 200 else agent_output
            })
    
    def extract_events_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Extract event data from natural agent output text"""
        events = []
        
        # Pattern to match numbered event listings
        # Matches patterns like:
        # 1. [Event Title](URL)
        #    Date: July 23, 2025
        #    Venue: Some Venue
        #    Source: search term
        event_pattern = r'(\d+)\.\s*\[([^\]]+)\]\(([^)]+)\)\s*\n\s*Date:\s*([^\n]+)\s*\n\s*Venue:\s*([^\n]+)(?:\s*\n\s*Source:\s*([^\n]+))?'
        
        matches = re.findall(event_pattern, text, re.MULTILINE)
        
        for match in matches:
            event = {
                "number": int(match[0]),
                "title": match[1].strip(),
                "url": match[2].strip(),
                "date": match[3].strip(),
                "venue": match[4].strip(),
                "source": match[5].strip() if match[5] else "Unknown"
            }
            events.append(event)
        
        # Also try to match unnumbered event listings
        unnumbered_pattern = r'\[([^\]]+)\]\(([^)]+)\)\s*\n\s*Date:\s*([^\n]+)\s*\n\s*Venue:\s*([^\n]+)(?:\s*\n\s*Source:\s*([^\n]+))?'
        
        unnumbered_matches = re.findall(unnumbered_pattern, text, re.MULTILINE)
        
        for i, match in enumerate(unnumbered_matches):
            event = {
                "number": len(events) + i + 1,
                "title": match[0].strip(),
                "url": match[1].strip(),
                "date": match[2].strip(),
                "venue": match[3].strip(),
                "source": match[4].strip() if match[4] else "Unknown"
            }
            events.append(event)
        
        return events
    
    def extract_search_term_effectiveness(self, text: str) -> Dict[str, Any]:
        """Extract search term effectiveness from agent output"""
        effectiveness = {}
        
        # Look for patterns like "Search term: X, URLs found: Y, Quality estimate: Z"
        search_pattern = r'Search term:\s*([^,]+),\s*URLs found:\s*(\d+),\s*Quality estimate:\s*(\d+)'
        matches = re.findall(search_pattern, text)
        
        for match in matches:
            term = match[0].strip()
            urls_found = int(match[1])
            quality = int(match[2])
            effectiveness[term] = {
                "urls_found": urls_found,
                "quality_estimate": quality
            }
        
        return effectiveness
    
    def extract_stage_metrics(self, text: str) -> Dict[str, Any]:
        """Extract stage-by-stage metrics from agent output"""
        metrics = {}
        
        # Look for logging patterns in agent output
        patterns = {
            "input_urls": r'Input URLs:\s*(\d+)',
            "duplicates_removed": r'Duplicates removed:\s*(\d+)',
            "final_count": r'Final count:\s*(\d+)',
            "valid_events": r'Valid events:\s*(\d+)',
            "location_filtered": r'Location filtered:\s*(\d+)',
            "date_filtered": r'Date filtered:\s*(\d+)',
            "networking_events": r'Networking events:\s*(\d+)',
            "workshops": r'Workshops:\s*(\d+)',
            "conferences": r'Conferences:\s*(\d+)',
            "successfully_enhanced": r'Successfully enhanced:\s*(\d+)',
            "failed": r'Failed:\s*(\d+)',
            "score_ge_2": r'Score ≥2:\s*(\d+)',
            "score_ge_3": r'Score ≥3:\s*(\d+)',
            "final_events": r'Final events:\s*(\d+)',
            "final_networking": r'Networking:\s*(\d+)',
            "best_search_terms": r'Best search terms:\s*\[([^\]]+)\]'
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, text)
            if match:
                if key == "best_search_terms":
                    metrics[key] = match.group(1)
                else:
                    try:
                        metrics[key] = int(match.group(1))
                    except ValueError:
                        continue
        
        return metrics
    
    def log_workflow_completion(self, final_result: str, metrics: Optional[Dict] = None):
        """Log workflow completion with enhanced data capture"""
        total_duration = time.time() - self.start_time if self.start_time else 0
        
        # Ensure minimum duration for logging accuracy
        if total_duration < 0.1:
            total_duration = 0.1  # Minimum 0.1 seconds for logging
        
        self.logger.info(f"🎯 WORKFLOW COMPLETE: {self.workflow_name}")
        self.logger.info(f"⏱️  TOTAL DURATION: {round(total_duration, 2)}s")
        
        # Extract events from the full workflow output
        self.extracted_events = self.extract_events_from_text(self.full_workflow_output)
        self.logger.info(f"📋 EVENTS EXTRACTED: {len(self.extracted_events)} events found")
        
        # Extract search term effectiveness
        search_effectiveness = self.extract_search_term_effectiveness(self.full_workflow_output)
        if search_effectiveness:
            self.logger.info(f"🔍 SEARCH EFFECTIVENESS: {json.dumps(search_effectiveness, indent=2)}")
        
        # Extract stage metrics
        stage_metrics = self.extract_stage_metrics(self.full_workflow_output)
        if stage_metrics:
            self.logger.info(f"📊 STAGE METRICS: {json.dumps(stage_metrics, indent=2)}")
        
        # Initialize analysis variables
        performance = {}
        
        if metrics:
            self.logger.info(f"📈 FINAL METRICS: {json.dumps(metrics, indent=2)}")
            
            # Analyze workflow performance
            performance = analyze_workflow_performance(metrics, total_duration)
            if performance.get('efficiency_metrics'):
                self.logger.info(f"⚡ PERFORMANCE: {json.dumps(performance, indent=2)}")
        
        # Save detailed log with full data
        workflow_log = {
            "workflow": self.workflow_name,
            "start_time": self.start_time,
            "total_duration": round(total_duration, 2),
            "agent_executions": self.agent_logs,
            "final_metrics": metrics,
            "search_effectiveness": search_effectiveness,
            "stage_metrics": stage_metrics,
            "performance_analysis": performance,
            "extracted_events": self.extracted_events,
            "full_workflow_output": self.full_workflow_output,
            "final_result_preview": final_result[:200] + "..." if len(final_result) > 200 else final_result
        }
        
        with open(f'crew_core/workflow_logs/{self.workflow_name}_{int(time.time())}.json', 'w', encoding='utf-8') as f:
            json.dump(workflow_log, f, indent=2)
        
        self.logger.info(f"💾 ENHANCED LOG SAVED: workflow_logs/{self.workflow_name}_{int(time.time())}.json")
        self.logger.info(f"📋 EVENTS CAPTURED: {len(self.extracted_events)} events with full details")

def extract_metrics_from_text(text: str) -> Dict[str, Any]:
    """Extract comprehensive metrics from agent response text (enhanced version)"""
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
    
    # Enhanced patterns for all stages
    patterns = {
        # Event count patterns
        'event_count': r'(\d+)\s*events?\s*found',
        'urls_found': r'URLs?\s*found:\s*(\d+)',
        'final_events': r'Final\s*events?:\s*(\d+)',
        'final_networking': r'Networking:\s*(\d+)',
        'final_workshops': r'Workshops:\s*(\d+)',
        'final_conferences': r'Conferences:\s*(\d+)',
        
        # Stage metrics patterns
        'input_count': r'Input:\s*(\d+)',
        'output_count': r'Output:\s*(\d+)',
        'filtered_count': r'Filtered:\s*(\d+)',
        'duplicates_removed': r'Duplicates?\s*removed:\s*(\d+)',
        'successfully_enhanced': r'Successfully\s*enhanced:\s*(\d+)',
        'failed_enhancements': r'Failed:\s*(\d+)',
        'score_ge_2': r'Score\s*≥2:\s*(\d+)',
        'score_ge_3': r'Score\s*≥3:\s*(\d+)',
        
        # Search term patterns
        'best_search_terms': r'Best\s*search\s*terms?:\s*\[([^\]]+)\]',
        'search_term_effectiveness': r'Search\s*term:\s*([^,]+),\s*URLs?\s*found:\s*(\d+)',
        
        # Quality patterns
        'quality_estimate': r'Quality\s*estimate:\s*(\d+)',
        'quality_distribution': r'Quality\s*distribution:\s*\[([^\]]+)\]'
    }
    
    for key, pattern in patterns.items():
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            if key == 'best_search_terms':
                metrics[key] = matches[0]
            elif key == 'search_term_effectiveness':
                # Handle multiple search term matches
                search_terms = {}
                for match in matches:
                    if len(match) >= 2:
                        term = match[0].strip()
                        count = int(match[1])
                        search_terms[term] = count
                metrics[key] = search_terms
            elif key == 'quality_distribution':
                metrics[key] = matches[0]
            else:
                # For numeric patterns, take the highest value found
                try:
                    values = [int(match) if isinstance(match, str) else int(match[0]) for match in matches]
                    metrics[key] = max(values)
                except (ValueError, IndexError):
                    continue
    
    return metrics 