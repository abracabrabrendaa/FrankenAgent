# save as tests/debug/assertions.py
import sys, runpy, time, json, logging, tempfile, pathlib, os, builtins

# Add project root to Python path
PROJECT_ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.tools.logging.bootstrap_utils import reset_bootstrap_state, ensure_logging_bootstrap
from core.tools.logging.core.manager import get_logger

WORKFLOWS = [
    ("wf0", "core.workflows.workshop.master_2", ["workflow_start", "workflow_end"]),
    ("wf1", "examples.round_robin_collaboration_demo",
            ["collaboration_start", "collaboration_completion"]),
]

def run_as_main(mod):
    argv_backup = sys.argv[:]
    
    # Set up command line arguments based on workflow type
    if mod == "core.workflows.workshop.master_2":
        # LangGraph workflow expects: goal (positional), --workflow, --display
        sys.argv = ["master_2.py", "Test integration workflow logging", "--workflow", "agent_creation_with_hitl mock", "--display", "detailed"]
    else:
        # AutoGen workflows typically don't use CLI arguments
        sys.argv = [mod.split(".")[-1] + ".py"]
    
    # Mock input() to avoid pytest stdin capture issues
    # HITL typically asks for choice (1-3) then reasoning/confirmation
    input_responses = ["2", "enter"]  # Reject + confirm
    input_index = [0]  # Use list to maintain state across calls
    
    def mock_input(prompt=""):
        if input_index[0] < len(input_responses):
            response = input_responses[input_index[0]]
            input_index[0] += 1
            return response
        return "enter"  # Default fallback
    
    # Store original input function
    original_input = builtins.input
    
    try:
        # Replace input function
        builtins.input = mock_input
        
        runpy.run_module(mod, run_name="__main__", alter_sys=True)
    finally:
        sys.argv = argv_backup
        # Restore original input function
        builtins.input = original_input

def inspect_file(path: pathlib.Path, expected):
    if not path.exists():
        print("🟥  file not created")
        return False
    # Look for both "kind" and "event_type" fields since the schema might use either
    kinds = []
    for line in path.read_text().splitlines():
        if '"kind"' in line:
            kinds.append(json.loads(line)["kind"])
        elif '"event_type"' in line:
            kinds.append(json.loads(line)["event_type"])
    print("     kinds →", kinds)
    missing = [k for k in expected if k not in kinds]
    if missing:
        print("🟥  missing", missing)
        return False
    return True

def test_assertions():
    print("Starting assertions test...")
    ok = True
    for name, module, expected_kinds in WORKFLOWS:
        print(f"\n=== {name}  ===")
        reset_bootstrap_state()
        tmp = pathlib.Path(tempfile.mkdtemp()) / "events.jsonl"
        
        # Set up environment variables for the logging system
        os.environ["LOG_SCHEMA_VALIDATION"] = "true"
        os.environ["LOG_LEVEL"] = "DEBUG"
        os.environ["LOG_CONSOLE"] = "false"
        os.environ["LOG_FILE"] = "true"  # Enable file logging
        os.environ["LOG_FILE_PATH"] = str(tmp)  # Set file path (correct env var name)

        ensure_logging_bootstrap()
        get_logger()                    # attach sinks now

        print(f"Running {module}...")
        run_as_main(module)
        print(f"Finished running {module}")

        result = inspect_file(tmp, expected_kinds)
        print(f"Result: {'✅ PASS' if result else '❌ FAIL'}")
        ok &= result
    print(f"\nOverall result: {'✅ ALL PASSED' if ok else '❌ SOME FAILED'}")
    assert ok, "One or more assertions failed"

if __name__ == "__main__":
    test_assertions()
