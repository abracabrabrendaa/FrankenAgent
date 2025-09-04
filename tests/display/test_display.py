from core.tools.logging.core.manager import init_logging, get_logger
import threading, time

init_logging()
logger = get_logger()
sm = logger.sink_manager
display = [s for s in getattr(sm, "_sinks", []) if "display" in s.__class__.__name__.lower()]
print("Display sinks:", [type(s).__name__ for s in display])

logger = get_logger()
logger.debug("ping", extra={"event_type": "diagnostic_ping"})
time.sleep(0.2)

# Thread liveness heuristic
for s in display:
    th = getattr(s, "thread", None) or getattr(s, "_thread", None) or getattr(s, "consumer_thread", None)
    if isinstance(th, threading.Thread):
        print("Thread alive:", th.is_alive(), "name:", th.name)
