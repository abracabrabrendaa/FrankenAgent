"""
Rogue output tracer.
Enable by setting env: ROGUE_TRACE=1
Optionally customize:
  ROGUE_TRACE_FILE=./rogue_trace.jsonl
  ROGUE_TRACE_PROJECT_ROOT=/absolute/path/to/your/repo  (to prioritize frames)
"""

import os, sys, json, time, threading, logging, traceback
from typing import List

if os.environ.get("ROGUE_TRACE", "0") != "1":
    # Not enabled; simply do nothing
    enabled = False
else:
    enabled = True

TRACE_FILE = os.environ.get("ROGUE_TRACE_FILE", os.path.abspath("./rogue_trace.jsonl"))
PROJECT_ROOT = os.environ.get("ROGUE_TRACE_PROJECT_ROOT")
_guard = threading.local()
_log_lock = threading.Lock()

def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()) + f".{int((time.time()%1)*1000):03d}"

def _serialize_stack(limit: int | None = None) -> List[dict]:
    stack = traceback.extract_stack(limit=limit)[:-2]  # drop this function + caller
    out = []
    for f in stack:
        out.append({"file": f.filename, "line": f.lineno, "func": f.name, "code": f.line})
    return out

def _pick_top_project_frame(stack: List[dict]):
    if not stack:
        return None
    if PROJECT_ROOT:
        for f in reversed(stack):  # prefer deepest project frame
            try:
                if os.path.abspath(f["file"]).startswith(os.path.abspath(PROJECT_ROOT)):
                    return f
            except Exception:
                pass
    # fallback: first non-stdlib frame
    for f in reversed(stack):
        path = os.path.abspath(f["file"])
        if "site-packages" not in path and "lib/python" not in path:
            return f
    # otherwise deepest frame
    return stack[-1]

def _write_event(event: dict):
    if getattr(_guard, "active", False):
        return
    try:
        _guard.active = True
        with _log_lock:
            with open(TRACE_FILE, "a", encoding="utf-8") as fp:
                fp.write(json.dumps(event, ensure_ascii=False) + "\n")
    finally:
        _guard.active = False

# ---- Hook stdout/stderr writes ----
class _WrappedStream:
    def __init__(self, original, name):
        self._orig = original
        self._name = name

    def write(self, s):
        try:
            stack = _serialize_stack()
            top = _pick_top_project_frame(stack)
            _write_event({
                "ts": _now(),
                "type": "stream_write",
                "stream": self._name,
                "text": s,
                "top_frame": top,
                "stack": stack,
            })
        except Exception:
            pass
        return self._orig.write(s)

    def flush(self):
        return self._orig.flush()

    def __getattr__(self, k):
        return getattr(self._orig, k)

# ---- Hook builtins.print ----
import builtins
_orig_print = builtins.print

def _traced_print(*args, **kwargs):
    try:
        stack = _serialize_stack()
        top = _pick_top_project_frame(stack)
        _write_event({
            "ts": _now(),
            "type": "print_call",
            "args_preview": " ".join(map(str, args))[:300],
            "kwargs": {k: (str(v) if k != "file" else getattr(v, "name", str(v))) for k, v in kwargs.items()},
            "top_frame": top,
            "stack": stack,
        })
    except Exception:
        pass
    return _orig_print(*args, **kwargs)

# ---- Hook logging ----
_orig_logger_log = logging.Logger._log
_orig_emit = logging.Handler.emit

def _traced__log(self, level, msg, args, exc_info=None, extra=None, stack_info=False, stacklevel=1):
    try:
        stack = _serialize_stack()
        top = _pick_top_project_frame(stack)
        _write_event({
            "ts": _now(),
            "type": "logging_logger_log",
            "logger": self.name,
            "level": logging.getLevelName(level),
            "msg_preview": str(msg)[:300],
            "top_frame": top,
            "stack": stack,
        })
    except Exception:
        pass
    return _orig_logger_log(self, level, msg, args, exc_info, extra, stack_info, stacklevel)

def _traced_emit(self, record):
    try:
        # Resolve message safely
        try:
            rendered = record.getMessage()
        except Exception:
            rendered = str(getattr(record, "msg", ""))

        stack = _serialize_stack()
        top = _pick_top_project_frame(stack)
        _write_event({
            "ts": _now(),
            "type": "logging_handler_emit",
            "handler": f"{self.__class__.__module__}.{self.__class__.__name__}",
            "logger": getattr(record, "name", None),
            "level": getattr(record, "levelname", None),
            "message_preview": rendered[:300],
            "top_frame": top,
            "stack": stack,
            "stream_target": getattr(getattr(self, "stream", None), "name", None),
        })
    except Exception:
        pass
    return _orig_emit(self, record)

# Install hooks only if enabled
if enabled:
    try:
        sys.stdout = _WrappedStream(sys.stdout, "stdout")
        sys.stderr = _WrappedStream(sys.stderr, "stderr")
        builtins.print = _traced_print
        logging.Logger._log = _traced__log
        logging.Handler.emit = _traced_emit
    except Exception as e:
        # If hooking fails, at least record why
        _write_event({"ts": _now(), "type": "hook_error", "error": repr(e)})

    # Optional: capture fatal crashes into the same file
    try:
        import faulthandler
        with open(TRACE_FILE, "a", encoding="utf-8") as fp:
            faulthandler.enable(fp)
    except Exception:
        pass

    # Let you know tracer armed
    _write_event({"ts": _now(), "type": "tracer_enabled", "project_root": PROJECT_ROOT, "trace_file": TRACE_FILE})

# This helper patches the HITL wrapper at import time so that any real
# workflow run will print the menu options seen by the wrapper.


def _tap(payload):
    menu = payload.get("menu", {})
    opts = menu.get("options") if isinstance(menu, dict) else None
    print(f"[tap] menu.options = {opts}")
    # Default to EXIT so the workflow stops quickly
    return {"user_decision": "EXIT"}


import importlib, os


def _ensure_core_on_path():
    """Make sure project root is on sys.path so 'core' package imports succeed."""
    cwd = os.getcwd()
    if cwd not in sys.path:
        sys.path.insert(0, cwd)


def _patch_wrapper():
    """Attempt to import hitl_wrapper and patch its interrupt resolver."""
    try:
        hw = importlib.import_module("core.tools.hitl.utils")
    except ModuleNotFoundError as e:
        # Try adding CWD to path and retry once
        _ensure_core_on_path()
        try:
            hw = importlib.import_module("core.tools.hitl.utils")
        except Exception as e2:
            print(f"[tap] Still failed to import hitl_wrapper: {e2}")
            return
    except Exception as e:
        print(f"[tap] Unexpected error importing hitl_wrapper: {e}")
        return

    # Patch resolver
    hw.get_langgraph_interrupt = lambda: _tap  # type: ignore
    print("[tap] Patched hitl_wrapper.get_langgraph_interrupt")


_patch_wrapper()