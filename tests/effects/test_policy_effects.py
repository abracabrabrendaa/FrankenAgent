#!/usr/bin/env python3
"""
Test policy-driven effects with real predicates.
"""

import asyncio
from core.frameworks.langgraph.core.graph.effects_injector import _compile_pred, _rules_for_node


def test_predicate_compilation():
    """Test predicate compilation from different when specifications."""
    print("🧪 Testing predicate compilation...")
    
    # Test state
    state = {
        "article_count": 5,
        "error_count": 2,
        "status": "completed",
        "__current_node__": "test_node"
    }
    
    # Test different predicate types
    test_cases = [
        # String expression
        ("article_count > 0", True),
        ("error_count == 0", False),
        ("status == 'completed'", True),
        
        # Dict with node scoping
        ({"node": "test_node", "expr": "article_count > 0"}, True),
        ({"node": "other_node", "expr": "article_count > 0"}, False),  # Wrong node
        ({"node": "test_node", "expr": "error_count > 0"}, True),
        
        # Callable
        (lambda s: s.get("article_count", 0) > 3, True),
        (lambda s: s.get("error_count", 0) == 0, False),
    ]
    
    for when_spec, expected in test_cases:
        pred = _compile_pred(when_spec)
        result = pred(state)
        status = "✅" if result == expected else "❌"
        print(f"{status} {when_spec} -> {result} (expected {expected})")
    
    print()


def test_policy_rules():
    """Test policy rule extraction and compilation."""
    print("🧪 Testing policy rule extraction...")
    
    # Mock policy with rules
    class MockRule:
        def __init__(self, when, effects):
            self.when = when
            self.effects = effects
    
    class MockPolicy:
        def __init__(self, rules):
            self.rules = rules
    
    # Create test policy
    policy = MockPolicy([
        MockRule(
            when={"node": "test_node", "expr": "article_count > 0"},
            effects=[{"to": "notify_success", "payload": {"message": "Articles found"}}]
        ),
        MockRule(
            when={"node": "test_node", "expr": "error_count > 0"},
            effects=[{"to": "notify_error", "payload": {"message": "Errors found"}}]
        ),
        MockRule(
            when={"node": "other_node", "expr": "article_count > 0"},
            effects=[{"to": "notify_other", "payload": {"message": "Other node"}}]
        ),
        MockRule(
            when="status == 'completed'",
            effects=[{"to": "log_completion", "payload": {"status": "{{status}}"}}]
        )
    ])
    
    # Test rules for test_node
    rules = _rules_for_node(policy, "test_node")
    print(f"✅ Rules for test_node: {len(rules)} rules")
    
    # Test predicate evaluation
    state = {
        "article_count": 5,
        "error_count": 2,
        "status": "completed",
        "__current_node__": "test_node"
    }
    
    for i, rule in enumerate(rules):
        pred = rule["predicate"]
        to = rule["to"]
        result = pred(state)
        print(f"  Rule {i}: {to} -> {result}")
    
    print()


def test_template_rendering():
    """Test template rendering with various data types."""
    print("🧪 Testing template rendering...")
    
    from core.frameworks.langgraph.core.graph.tee_node import _render
    
    # Test state
    state = {
        "string_var": "hello",
        "int_var": 42,
        "bool_var": True,
        "list_var": [1, 2, 3],
        "dict_var": {"key": "value"}
    }
    
    # Test templates
    templates = [
        ("Simple: {{string_var}}", "Simple: hello"),
        ("Number: {{int_var}}", "Number: 42"),
        ("Boolean: {{bool_var}}", "Boolean: True"),
        ("Missing: {{missing_var}}", "Missing: {{missing_var}}"),
        ({"nested": "{{string_var}}", "missing": "{{missing_var}}"}, {"nested": "hello", "missing": "{{missing_var}}"}),
        (["{{string_var}}", "{{missing_var}}"], ["hello", "{{missing_var}}"])
    ]
    
    for template, expected in templates:
        result = _render(template, state)
        status = "✅" if result == expected else "❌"
        print(f"{status} {template} -> {result}")
    
    print()


def main():
    """Run all tests."""
    print("🚀 Testing Policy-Driven Effects")
    print("=" * 50)
    
    test_predicate_compilation()
    test_policy_rules()
    test_template_rendering()
    
    print("✅ All policy tests completed!")


if __name__ == "__main__":
    main()
