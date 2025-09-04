#!/usr/bin/env python3
import importlib
import pytest


@pytest.mark.asyncio
async def test_no_back_edge_from_create_to_hitl_router():
    builder_mod = importlib.import_module("core.workflows.default.simple_graph_builder_new")
    wf_mod = importlib.import_module("core.workflows.default.workflow_config")

    loader = wf_mod.WorkflowConfigLoader()
    cfg = loader.load_workflow("agent_creation_hitl")
    # Prefer workflow config edges if compiled edges aren't exposed
    normalized = {(e.from_node, e.to_node) for e in cfg.iter_edges()}

    assert ("create_agent_file", "qa_hitl_router") not in normalized
    assert ("create_agent_file", "qa_hitl") not in normalized


