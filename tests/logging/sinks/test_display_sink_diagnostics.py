import os
import time
import json
import threading
import inspect
import queue
import traceback
import types
import pytest

# --- Adjust these imports to your project as needed ---
from core.tools.logging.bootstrap_utils import reset_bootstrap_state
from core.tools.logging.core.manager import init_logging, get_logger
from core.tools.logging.core.manager import LoggingManager  # if public, else get from init
from core.tools.logging.sink_manager import SinkManager
from core.tools.logging.serializers import to_json_safe  # ensure present
# ------------------------------------------------------

# Helpers
TIMEOUT = float(os.getenv("DISPLAY_SINK_TEST_TIMEOUT", "2.0"))

def _now_ms():
    return int(time.time() * 1000)

def _sleep_until(predicate, timeout_s=TIMEOUT, step=0.01):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if predicate():
            return True
        time.sleep(step)
    return False

class ProbeError(RuntimeError):
    pass


class DisplayProbe:
    """
    Wraps the real DisplaySink to intercept calls and capture exceptions/events.
    We install this via monkeypatch around the discovered DisplaySink instance.
    """
    def __init__(self, real_sink):
        self.real_sink = real_sink
        self.events = []
        self.errors = []
        self.calls = 0
        self.thread_ids = set()
        self.flush_calls = 0

        # Probe attributes
        self.expects_raw = getattr(real_sink, "expects_raw", False)
        self.name = f"Probe({real_sink.__class__.__name__})"

        # Monkeypatch methods
        self._orig_enqueue = real_sink.handle
        self._orig_flush = getattr(real_sink, "flush", None)
        self._orig_start = getattr(real_sink, "start", None)
        self._orig_stop = getattr(real_sink, "stop", None)
        
        # If this is a circuit breaker wrapper, also get the underlying sink
        self._underlying_sink = getattr(real_sink, "sink", None)

        def _wrap_enqueue(ev):
            self.calls += 1
            self.thread_ids.add(threading.get_ident())
            try:
                self.events.append(("enqueue", ev))
                return self._orig_enqueue(ev)
            except Exception as e:
                tb = traceback.format_exc()
                self.errors.append(("enqueue", e, tb))
                raise

        def _wrap_flush():
            self.flush_calls += 1
            try:
                return self._orig_flush() if self._orig_flush else None
            except Exception as e:
                tb = traceback.format_exc()
                self.errors.append(("flush", e, tb))
                raise

        if callable(self._orig_enqueue):
            real_sink.handle = _wrap_enqueue
        if callable(self._orig_flush):
            real_sink.flush = _wrap_flush

    def teardown(self):
        # Restore original methods
        if callable(self._orig_enqueue):
            self.real_sink.handle = self._orig_enqueue
        if callable(self._orig_flush):
            self.real_sink.flush = self._orig_flush


@pytest.fixture(autouse=True)
def fresh_logging_env(monkeypatch, tmp_path):
    """
    Ensures each test has an isolated logging system.
    You may need to tweak env vars to enable DisplaySink.
    """
    # Typical env toggles; adjust to your config flags
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("LOG_CONSOLE", "false")
    monkeypatch.setenv("LOG_FILE", "false")
    # Force display sink ON if you gate it:
    monkeypatch.setenv("LOG_DISPLAY", "true")

    reset_bootstrap_state()
    init_logging()
    yield
    # no explicit teardown, relies on your reset_bootstrap_state


def _get_sink_manager() -> SinkManager:
    # If you don't have a global, but your LoggingManager holds it:
    lm = get_logger()
    if lm and hasattr(lm, "sink_manager"):
        return lm.sink_manager
    # Fallback: import-level or singleton in sink_manager
    return get_logger().sink_manager



def _find_display_sinks():
    sm = _get_sink_manager()
    sinks = getattr(sm, "_sinks", []) or getattr(sm, "sinks", [])
    
    # Find DisplaySink wrapped in CircuitBreakerWrapper
    display_like = []
    for s in sinks:
        # Check if it's a wrapper with a display sink
        if hasattr(s, "sink"):
            underlying_sink = s.sink
            if "display" in underlying_sink.__class__.__name__.lower():
                # Return the wrapper, not the underlying sink
                display_like.append(s)
        # Also check the wrapper itself in case it's display-like
        elif "display" in s.__class__.__name__.lower():
            display_like.append(s)
    
    return sm, display_like


def test_display_registered_once():
    sm, display_like = _find_display_sinks()
    assert display_like, "No Display-like sink registered. Is LOG_DISPLAY enabled?"
    # Fail if duplicates
    assert len(display_like) == 1, f"Expected 1 Display sink, found {len(display_like)}: {[s.__class__.__name__ for s in display_like]}"


def test_display_receives_event_fast(monkeypatch):
    # Wrap the display sink with our probe
    sm, display_like = _find_display_sinks()
    ds = display_like[0]
    probe = DisplayProbe(ds)

    logger = get_logger()
    t0 = _now_ms()
    logger.emit("workflow_start", workflow_name="diagnostic_test_emit", ts=t0)

    ok = _sleep_until(lambda: probe.calls > 0, timeout_s=TIMEOUT)
    probe.teardown()
    assert ok, "DisplaySink did not receive the event within timeout. Possible dead thread or backpressure."


def test_display_liveness_thread():
    """
    Many display sinks run a consumer thread. If yours doesn't, this will be skipped as 'inapplicable'.
    """
    sm, display_like = _find_display_sinks()
    ds = display_like[0]

    # Heuristic: look for attributes that reference a thread or a running flag
    thread_attrs = [a for a in ("thread", "_thread", "consumer_thread") if hasattr(ds, a)]
    if not thread_attrs:
        pytest.skip("DisplaySink does not expose a thread attribute. Skipping liveness test.")

    th = None
    for a in thread_attrs:
        th = getattr(ds, a)
        if isinstance(th, threading.Thread):
            break
        th = None

    if th is None:
        pytest.skip("No Thread instance found on DisplaySink. Skipping.")

    assert th.is_alive(), "DisplaySink consumer thread is not alive."

    # Also assert it stays alive after an event
    logger = get_logger()
    logger.emit("workflow_start", workflow_name="diagnostic_ping")
    time.sleep(0.05)
    assert th.is_alive(), "DisplaySink consumer thread died after an event."


def test_display_expects_raw_contract():
    """
    If you implemented expects_raw routing, ensure DisplaySink gets raw objects.
    If you haven't implemented capability routing, adjust or skip.
    """
    sm, display_like = _find_display_sinks()
    ds = display_like[0]
    expects_raw = getattr(ds, "expects_raw", None)
    if expects_raw is None:
        pytest.skip("DisplaySink has no expects_raw attribute. Skipping contract test.")

    # Build an event with Enum-like and object payload to detect sanitization
    class DummyEnum:
        A = "A"
    class DummyObj:
        pass

    event = {
        "event_type": "diagnostic_raw_contract",
        "payload": {"enum": DummyEnum, "obj": DummyObj(), "set_val": {1,2,3}}
    }

    probe = DisplayProbe(ds)
    logger = get_logger()
    logger.emit("workflow_start", workflow_name="diagnostic_raw_contract", **event)

    ok = _sleep_until(lambda: probe.calls > 0, timeout_s=TIMEOUT)
    probe.teardown()
    assert ok, "DisplaySink did not receive event."

    # Inspect what the display saw
    _, ev = probe.events[-1]
    # Your sink likely consumes the *envelope* the logger emits; adapt if it unwraps payloads internally.
    # We only assert high-level: if expects_raw True, it should NOT be fully json-primitive coerced.
    seen_payload = ev.get("payload") if isinstance(ev, dict) else None
    if expects_raw:
        # At least one non-primitive should still be present
        # (Either the class, object, or a set — depending on your sink's expectations)
        assert seen_payload is not None and any(
            not isinstance(seen_payload.get(k), (str, int, float, bool, type(None), list, dict))
            for k in seen_payload
        ), "expects_raw=True but payload looks fully sanitized."
    else:
        # Should be safe to json.dumps
        json.dumps(to_json_safe(ev))


def test_display_handles_bad_enqueue(monkeypatch):
    """
    Force enqueue to raise once; verify errors are caught by circuit breaker and system continues.
    """
    sm, display_like = _find_display_sinks()
    ds = display_like[0]
    probe = DisplayProbe(ds)

    # Monkeypatch the underlying sink's handle method to raise once
    raised = {"done": False}
    if probe._underlying_sink:
        # This is a circuit breaker wrapper, patch the underlying sink
        orig = probe._underlying_sink.handle
        
        def boom_underlying(ev):
            if not raised["done"]:
                raised["done"] = True
                raise RuntimeError("DIAGNOSTIC: enqueue failure")
            return orig(ev)
        
        probe._underlying_sink.handle = boom_underlying
    else:
        # Direct sink, patch the wrapper
        orig = probe._orig_enqueue
        
        def boom_wrapper(ev):
            if not raised["done"]:
                raised["done"] = True
                raise RuntimeError("DIAGNOSTIC: enqueue failure")
            return orig(ev)
        
        ds.handle = boom_wrapper

    logger = get_logger()
    # First emit should trigger error in sink (caught by circuit breaker)
    logger.emit("workflow_start", workflow_name="diagnostic_crash")
    
    # Second emit should succeed (circuit breaker allows it through)
    logger.emit("workflow_start", workflow_name="diagnostic_recover")
    
    # Verify both events were processed (probe counts them)
    ok = _sleep_until(lambda: probe.calls >= 2, timeout_s=max(2.0, TIMEOUT))
    probe.teardown()
    assert ok, "DisplaySink did not process events after error (circuit breaker may be blocking)"


def test_backpressure_basic(monkeypatch):
    """
    Flood events quickly and ensure we still observe some being processed.
    This surfaces deadlocks or tiny queues.
    """
    sm, display_like = _find_display_sinks()
    ds = display_like[0]
    probe = DisplayProbe(ds)

    logger = get_logger()
    for i in range(200):
        logger.emit("workflow_start", workflow_name=f"diagnostic_flood_{i}")

    ok = _sleep_until(lambda: probe.calls >= 10, timeout_s=max(2.0, TIMEOUT))
    probe.teardown()
    assert ok, f"Backpressure suspected: only {probe.calls} events reached DisplaySink under flood."


def test_flush_is_safe():
    sm, display_like = _find_display_sinks()
    ds = display_like[0]
    if not hasattr(ds, "flush"):
        pytest.skip("DisplaySink has no flush(); skipping.")

    # Should not raise
    ds.flush()
