import json, os, runpy, importlib.util, pprint, tempfile, time, inspect, logging, pathlib
from contextlib import contextmanager

# ── utilities ──────────────────────────────────────────────────────────
def _handler_snapshot(label: str):
    root = logging.getLogger()
    print(f"\n=== {label} | _bootstrapped = "
          f"{importlib.import_module('core.tools.logging.bootstrap_utils')._bootstrapped} ===")
    for h in root.handlers:
        desc = f"{h.__class__.__name__}"
        if isinstance(h, logging.FileHandler):
            desc += f" → {getattr(h, 'baseFilename', '?')}"
        print("   ", desc)

def _dump_events(path: pathlib.Path):
    if not path.exists():
        print("NO FILE CREATED")
        return
    with path.open() as f:
        evts = [json.loads(l) for l in f if '"kind"' in l]
    print(f"{len(evts)} structured events in {path.name}:")
    for e in evts:
        print("  •", e["kind"])

@contextmanager
def _temp_jsonl():
    with tempfile.TemporaryDirectory() as tmp:
        fname = pathlib.Path(tmp) / "all_events.jsonl"
        os.environ["LOG_JSON_PATH"] = str(fname)       # if your sink reads this
        yield fname

# ── the x-ray test itself ─────────────────────────────────────────────
WORKFLOWS = [
    {
        "label": "LangGraph (wf0)",
        "module": "core.workflows.workshop.master_2",
        "workflow_name": "agent_creation_with_hitl mock",
    },
    {
        "label": "AutoGen   (wf1)",
        "module": "examples.round_robin_collaboration_demo",
        "workflow_name": "round_robin_trio mock",
    },
]

def _run_module_as_main(mod):
    # Mirrors tests/integration/run_in_process()
    runpy.run_module(mod, run_name="__main__", alter_sys=True)

def test_workflow_logging_xray(monkeypatch):
    from core.tools.logging.bootstrap_utils import reset_bootstrap_state
    from importlib import import_module

    for wf in WORKFLOWS:
        reset_bootstrap_state()                       # simulate fresh process
        print("\n" + "="*70)
        print(f"🔧 {wf['label']}  —  module = {wf['module']}")
        with _temp_jsonl() as jsonl_path:
            _handler_snapshot("BEFORE ensure_logging_bootstrap")
            # 1️⃣ force bootstrap exactly like get_logger() does
            import_module("core.tools.logging.bootstrap_utils").ensure_logging_bootstrap()
            _handler_snapshot("AFTER  ensure_logging_bootstrap")
            # 2️⃣ mimic what the runner *should* do
            import_module("core.tools.logging.core.manager").get_logger()
            _handler_snapshot("AFTER  get_logger()")

            # 3️⃣ actually run the workflow module
            t0 = time.perf_counter()
            _run_module_as_main(wf["module"])
            print(f"⏱️  runtime: {time.perf_counter()-t0:.3f}s")
            _handler_snapshot("AFTER  workflow run")

            # 4️⃣ inspect written events
            _dump_events(jsonl_path)
