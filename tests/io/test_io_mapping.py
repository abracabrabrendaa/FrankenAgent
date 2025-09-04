from core.tools.node_types.base.universal_utilities_mixin import UniversalUtilitiesMixin
from core.workflows.default.workflow_config import WorkflowNode

mixin = UniversalUtilitiesMixin()

# --- fake node as it exists today -------------------------------------------
node_cfg = WorkflowNode(
    name="designer",
    node_type="langgraph_port",
    outputs=["iteration_count", "iteration_log"],  # what the workflow expects
    config={"field_mapping": {}}                  # <── no mapping yet
)

state  = {}  # previous graph state (empty is fine for the demo)

raw_result = {
    "designeragent_v2_output": {                 # <── nested!
        "iteration_count": 2,
        "iteration_log": "Designer pass 2"
    }
}

result_after_mixin = mixin._apply_io_mapping(node_cfg, raw_result, state)
print("Result keys after I/O-mapping:", list(result_after_mixin.keys()))
