#!/usr/bin/env python3
"""Debug script to test SummarySink cost aggregation"""

from core.tools.logging.sinks.summary_sink import SummarySink
from unittest.mock import Mock, patch

def test_summary_sink():
    """Test SummarySink cost aggregation"""
    print("Testing SummarySink cost aggregation...")
    
    # Create sink
    sink = SummarySink()
    
    # Mock logger
    with patch('core.tools.logging.core.manager.get_logger') as mock_get_logger:
        mock_logger = Mock()
        mock_get_logger.return_value = mock_logger
        
        print("1. Starting workflow...")
        # Start workflow
        sink.handle({
            'kind': 'workflow_start', 
            'workflow_id': 'test-123',
            'workflow_name': 'test_workflow'
        })
        
        print("2. Adding LLM activity...")
        # Add LLM activity
        sink.handle({
            'kind': 'llm_response',
            'workflow_id': 'test-123',
            'agent_name': 'Agent1',
            'tokens_prompt': 100,
            'tokens_completion': 50,
            'cost_estimate': 0.005
        })
        
        print("3. Ending workflow...")
        # End workflow
        sink.handle({
            'kind': 'workflow_end', 
            'workflow_id': 'test-123'
        })
        
        print("4. Checking emitted summary...")
        # Check what was emitted
        if mock_logger.emit.called:
            call_args = mock_logger.emit.call_args
            summary = call_args[1]  # kwargs
            print('\nEmitted summary:')
            for key, value in summary.items():
                print(f'  {key}: {value}')
        else:
            print('No summary emitted')
            
        print("\n5. Checking internal state...")
        # Check internal state
        if hasattr(sink, '_runs'):
            print(f"Active runs: {list(sink._runs.keys())}")
            for run_id, run in sink._runs.items():
                print(f"  Run {run_id}: {type(run)}")
                if hasattr(run, 'totals'):
                    print(f"    Totals: {run.totals}")
                if hasattr(run, 'agents'):
                    print(f"    Agents: {dict(run.agents)}")

if __name__ == "__main__":
    test_summary_sink()
