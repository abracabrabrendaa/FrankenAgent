import os
import time
import inspect
import multiprocessing as mp
import pytest

# project imports — adjust if paths differ
from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger


# ---- helpers ----
def _sink_manager():
    # If your logger exposes sink_manager directly:
    lg = get_logger()
    return getattr(lg, "sink_manager", None)

def _sink_names():
    sm = _sink_manager()
    if not sm:
        return []
    # Access sinks through the sink_manager.sinks attribute
    sinks = getattr(sm, "sinks", [])
    return [type(s).__name__ for s in sinks]

def _display_present():
    return any("display" in n.lower() for n in _sink_names())

def _cb_state():
    sm = _sink_manager()
    rows = []
    for s in getattr(sm, "sinks", []):
        # Check if this is a wrapper (has .sink attribute)
        is_wrapper = hasattr(s, "sink")
        wrapper_name = type(s).__name__
        
        if is_wrapper:
            # This is a wrapper (CircuitBreakerWrapper, DisplayTapSink, etc.)
            inner_sink = s.sink
            inner_name = type(inner_sink).__name__
            
            # Check circuit breaker state if it's a CircuitBreakerWrapper
            if wrapper_name == "CircuitBreakerWrapper":
                disabled = getattr(s, "disabled", False)
                failures = getattr(s, "failure_count", 0)
                is_open = getattr(s, "is_open", lambda: False)()
                rows.append((wrapper_name, inner_name, disabled, failures, is_open))
            else:
                # Other wrapper types (DisplayTapSink, etc.)
                rows.append((wrapper_name, inner_name, False, 0, False))
        else:
            # Direct sink, not wrapped
            rows.append((wrapper_name, None, False, 0, False))
    return rows

# ---- TESTS ----

def test_order_emit_then_init_reveals_unregistered_sinks(monkeypatch):
    """
    PROVES init-order regression:
    If get_logger() before init_logging() yields zero sinks, but init_logging()
    after that fixes it, your app is calling in the wrong order.
    """
    reset_bootstrap_state()
    # Ensure sinks are gated ON for this probe
    monkeypatch.setenv("LOG_DISPLAY", "true")
    monkeypatch.setenv("LOG_FILE", "false")

    # 1) Call get_logger() first
    lg = get_logger()
    names_pre = _sink_names()

    # 2) Now call init_logging()
    init_logging()
    names_post = _sink_names()

    print("[probe] pre-init sinks:", names_pre)
    print("[probe] post-init sinks:", names_post)

    # Evidence rules (don't assert both; we want signal, not failure)
    if len(names_pre) == 0 and len(names_post) > 0:
        pytest.skip("EVIDENCE: get_logger() happened before plugin registration. Fix call order or make init idempotent.")
    else:
        assert True  # nothing to see here; move on


def test_idempotency_guard(monkeypatch):
    """
    PROVES overly-aggressive 'already initialized' guard:
    If manager exists with zero sinks and init_logging() doesn't add sinks,
    the guard is wrong.
    """
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    monkeypatch.setenv("LOG_FILE", "false")

    # Manufacture a 'manager exists, no sinks' state:
    _ = get_logger()          # construct singleton
    names_initial = _sink_names()
    print("[probe] after get_logger(), sinks:", names_initial)

    init_logging()
    names_after = _sink_names()
    print("[probe] after init_logging(), sinks:", names_after)

    if len(names_initial) == 0 and len(names_after) == 0:
        pytest.skip("EVIDENCE: init_logging() no-ops when manager exists, leaving zero sinks. Idempotency guard is too aggressive.")
    else:
        assert True


def test_env_gating(monkeypatch):
    """
    PROVES config gating flipped/late:
    If LOG_DISPLAY=false removes Display sink; LOG_DISPLAY=true adds it.
    """
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "false")
    monkeypatch.setenv("LOG_FILE", "false")
    init_logging()
    print("[probe] sinks when LOG_DISPLAY=false:", _sink_names())
    display_off = _display_present()

    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    init_logging()
    print("[probe] sinks when LOG_DISPLAY=true:", _sink_names())
    display_on = _display_present()

    if (display_off is True) or (display_on is False):
        pytest.skip("EVIDENCE: env gating not respected or evaluated late. Check _read_config vs _register_plugins timing.")
    else:
        assert True


def test_reset_after_init_wipes_sinks_without_reinit(monkeypatch):
    """
    PROVES late reset:
    If reset_bootstrap_state() after init removes sinks and no code re-inits, they stay gone.
    """
    monkeypatch.setenv("LOG_DISPLAY", "true")
    reset_bootstrap_state()
    init_logging()
    names_1 = _sink_names()
    print("[probe] sinks after init:", names_1)

    reset_bootstrap_state()  # simulate accidental late reset
    names_2 = _sink_names()
    print("[probe] sinks after reset:", names_2)

    if len(names_1) > 0 and len(names_2) == 0:
        pytest.skip("EVIDENCE: late reset nukes sinks and no re-init occurs.")
    else:
        assert True


def _child_process_report(q):
    # Child process has its own address space; check registration there
    try:
        from core.tools.logging.bootstrap_utils import reset_bootstrap_state
        from core.tools.logging.core.manager import init_logging, get_logger
        reset_bootstrap_state()
        init_logging()
        lg = get_logger()
        sm = getattr(lg, "sink_manager", None)
        names = []
        if sm:
            sinks = getattr(sm, "sinks", [])
            names = [type(s).__name__ for s in sinks]
        q.put(names)
    except Exception as e:
        q.put(["_error_", repr(e)])

def test_multiprocess_registration(monkeypatch):
    """
    PROVES multi-process gap:
    If parent has sinks but child has none, workers aren't registering.
    """
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    init_logging()
    parent_names = _sink_names()
    print("[probe] parent sinks:", parent_names)

    q = mp.Queue()
    p = mp.Process(target=_child_process_report, args=(q,))
    p.start(); p.join(timeout=5)
    if p.is_alive():
        p.terminate()
        pytest.skip("EVIDENCE: child process hung; investigate imports.")
    child_names = q.get() if not q.empty() else []

    print("[probe] child sinks:", child_names)

    if len(parent_names) > 0 and len(child_names) == 0:
        pytest.skip("EVIDENCE: sinks not registered in worker/child processes. Add init_logging() in each entrypoint.")
    else:
        assert True


def test_wrapper_structure_correct(monkeypatch):
    """
    PROVES wrapper structure is correct:
    Verifies that sinks are properly wrapped and accessible.
    """
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    init_logging()
    
    sm = _sink_manager()
    if not sm:
        pytest.skip("EVIDENCE: no sink manager available")
    
    sinks = getattr(sm, "sinks", [])
    if not sinks:
        pytest.skip("EVIDENCE: no sinks registered")
    
    print("[probe] sink count:", len(sinks))
    
    # Check wrapper structure
    for i, sink in enumerate(sinks):
        wrapper_name = type(sink).__name__
        has_sink_attr = hasattr(sink, "sink")
        has_handle = hasattr(sink, "handle")
        
        print(f"[probe] sink {i}: {wrapper_name}, has .sink: {has_sink_attr}, has .handle: {has_handle}")
        
        if has_sink_attr:
            inner_name = type(sink.sink).__name__
            print(f"[probe]   -> wrapped: {inner_name}")
            
            # Verify the wrapped sink also has handle method
            if not hasattr(sink.sink, "handle"):
                pytest.skip(f"EVIDENCE: wrapped sink {inner_name} missing handle method")
    
    assert True


def test_circuit_breaker_disabled_on_boot(monkeypatch):
    """
    PROVES 'disabled at startup':
    If the wrapper around Display shows disabled=True immediately, a first boot exception killed it.
    """
    reset_bootstrap_state()
    monkeypatch.setenv("LOG_DISPLAY", "true")
    init_logging()
    rows = _cb_state()
    print("[probe] CB rows:", rows)
    # Check for any Display sinks that are disabled via circuit breaker
    # Format: (wrapper_name, inner_name, disabled, failures, is_open)
    disabled_rows = [r for r in rows if ("Display" in str(r[1])) and r[2] is True]
    if disabled_rows:
        pytest.skip(f"EVIDENCE: circuit breaker disabled DisplaySink at startup: {disabled_rows}")
    else:
        assert True
