#!/usr/bin/env python3

import time
import json
from datetime import datetime
from typing import Dict, List

class SimpleOutputCapture:
    """Simple system to capture raw agent outputs"""
    
    def __init__(self, workflow_name: str):
        self.workflow_name = workflow_name
        self.start_time = None
        self.agent_outputs = []
        self.final_result = ""
    
    def capture_workflow_start(self):
        """Capture workflow start"""
        self.start_time = time.time()
        print(f"🚀 WORKFLOW START: {self.workflow_name}")
    
    def capture_agent_output(self, agent_name: str, output: str):
        """Capture raw agent output"""
        print(f"📝 CAPTURING: {agent_name} output ({len(output)} characters)")
        
        agent_data = {
            "agent": agent_name,
            "timestamp": datetime.now().isoformat(),
            "output_length": len(output),
            "raw_output": output
        }
        self.agent_outputs.append(agent_data)
    
    def capture_final_result(self, result: str):
        """Capture final workflow result"""
        self.final_result = result
        print(f"📋 CAPTURING: Final result ({len(result)} characters)")
    
    def save_raw_outputs(self):
        """Save all raw outputs to file"""
        total_duration = time.time() - self.start_time if self.start_time else 0
        
        raw_data = {
            "workflow": self.workflow_name,
            "start_time": self.start_time,
            "total_duration": round(total_duration, 2),
            "agent_outputs": self.agent_outputs,
            "final_result": self.final_result
        }
        
        filename = f'crew_core/workflow_logs/{self.workflow_name}_raw_{int(time.time())}.json'
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, indent=2)
        
        print(f"💾 RAW OUTPUTS SAVED: {filename}")
        print(f"📊 CAPTURED: {len(self.agent_outputs)} agent outputs")
        print(f"📝 TOTAL OUTPUT LENGTH: {sum(len(a['raw_output']) for a in self.agent_outputs)} characters") 