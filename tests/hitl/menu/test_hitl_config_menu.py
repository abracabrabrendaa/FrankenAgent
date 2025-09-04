from core.workflows.main.utils.workflow_config import WorkflowConfigLoader


def test_menu_config_preserved_for_coder():
    loader = WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    hitl_cfg = cfg.get_hitl_config("coder")
    assert hitl_cfg.get("menu_config", {}).get("options") == ["APPROVE", "EXIT"]
