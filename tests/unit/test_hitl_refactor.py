# tests/unit/test_hitl_refactor.py
"""Unit tests for HITL refactor components."""

import pytest
from core.frameworks.langgraph.utils.interrupt_utils import unwrap_interrupt_payload, hydrate_menu
from core.frameworks.langgraph.utils.decisions import build_resume_state


def test_unwrap_interrupt_payload_basic_dict():
    """Test basic dict unwrapping."""
    payload = {"type": "hitl_review", "menu": {"options": ["APPROVE"]}}
    result = unwrap_interrupt_payload(payload)
    assert result["type"] == "hitl_review"
    assert "menu" in result


def test_hydrate_menu_backfills():
    """Test menu hydration from alt keys."""
    payload = {"menu_options": ["A", "B"], "menu_descriptions": {"A": "ok"}}
    result = hydrate_menu(payload)
    assert result["options"] == ["A", "B"]
    assert result["descriptions"]["A"] == "ok"


def test_build_resume_state_exit_sets_flag():
    """Test resume state building with EXIT decision."""
    result = build_resume_state("t1", {"user_decision": "EXIT"})
    assert result["_stop_requested"] is True
    assert result["thread_id"] == "t1"
    assert result["user_decision"] == "EXIT"


def test_build_resume_state_approve():
    """Test resume state building with APPROVE decision."""
    result = build_resume_state("t1", {"user_decision": "APPROVE"})
    assert result["_stop_requested"] is False
    assert result["user_decision"] == "APPROVE"
