import multiprocessing as mp
import pytest

from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger

def _wrap_register_calls():
    """
    Returns (call_counter, unpatch_fn)
    """
    lm = get_logger().__class__  # LoggingManager type via instance
    calls = {"n": 0}

    if hasattr(lm, "_register_plugins"):
        orig = lm._register_plugins

        def wrapped(self, *a, **k):
            calls["n"] += 1
            return orig(self, *a, **k)

        lm._register_plugins = wrapped

        def unpatch():
            lm._register_plugins = orig
        return calls, unpatch
    else:
        pytest.skip("LoggingManager has no _register_plugins")
        return None, lambda: None

def test_parent_skips_registration(monkeypatch):
    # Fresh broken state
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    monkeypatch.setenv("LOG_FILE", "false")

    # Force early manager construction (simulating the app's bad order)
    _ = get_logger()

    calls, unpatch = _wrap_register_calls()
    try:
        init_logging()
        # Now the fix should call _register_plugins when sinks are empty
        assert calls["n"] > 0, "Expected _register_plugins to be called in parent when sinks are empty; fix not working."
        print("[probe] parent registration calls:", calls["n"])
    finally:
        unpatch()

def _child_target(q):
    from core.tools.logging.bootstrap_utils import reset_bootstrap_state
    from core.tools.logging.core.manager import init_logging, get_logger
    reset_bootstrap_state()
    # Call path without prior get_logger()
    lm = init_logging()
    # Detect if _register_plugins ran by checking sinks
    sm = getattr(get_logger(), "sink_manager", None)
    names = []
    if sm:
        sinks = getattr(sm, "sinks", [])
        names = [type(s).__name__ for s in sinks]
    q.put(names)

def test_child_registers_normally(monkeypatch):
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    q = mp.Queue()
    p = mp.Process(target=_child_target, args=(q,))
    p.start(); p.join(timeout=5)
    assert not p.is_alive()
    names = q.get()
    print("[probe] child sink names:", names)
    assert len(names) > 0, "Child did not register sinks; unexpected."
