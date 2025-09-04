# tests/logging/test_langgraph_summary_smoke.py
import time
from unittest.mock import patch
from core.tools.logging.core.manager import get_logger
from core.tools.logging.sinks.summary_sink import SummarySink

class Cap:
    def __init__(self): self.events = []
    def emit(self, t, **p): self.events.append((t, p))
    def summaries(self): return [p for (t,p) in self.events if t=="workflow_summary"]

def test_langgraph_happy_path_no_streaming():
    cap = Cap()
    lg = get_logger()
    
    # Manually register SummarySink since get_fresh_logger() clears all sinks
    from core.tools.logging.sinks.summary_sink import SummarySink
    lg.sink_manager.register_sink(SummarySink())

    with patch("core.tools.logging.sinks.summary_sink.emit", side_effect=cap.emit):
        lg.emit("workflow_start", workflow_id="WF1", workflow_name="wf", framework="langgraph")
        lg.emit("llm_response", workflow_id="WF1", agent_name="planner",
                model="gpt-4o", status="success", tokens_prompt=60, tokens_completion=20, cost_estimate=0.002)
        lg.emit("workflow_end", workflow_id="WF1", workflow_name="wf", success=True)
        time.sleep(0.05)

    [s] = cap.summaries()
    assert s["session_id"] == "WF1"
    assert s["framework"] == "langgraph"
    assert s["tokens"]["prompt"] == 60 and s["tokens"]["completion"] == 20 and s["tokens"]["total"] == 80
    assert s["llm_calls"] == 1 and s["cost_estimate"] == 0.002
    by_agent = {a["agent"]: a for a in s["agents"]}
    assert by_agent["planner"]["models"] == ["gpt-4o"]
