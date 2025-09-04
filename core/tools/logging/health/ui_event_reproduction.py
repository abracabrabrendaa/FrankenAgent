from core.tools.logging.core.manager import get_logger
log = get_logger()

def emit_ui_debug_marker():
    """Drop this anywhere you can click/trigger from the UI flow"""
    log.emit("ui_debug_marker",
             workflow_name="DISPLAY_E2E",
             event_type="ui/frame_update",     # <- exactly what your UI subscribes to
             payload={"msg": "hello-ui", "ts": __import__("time").time()})

if __name__ == "__main__":
    emit_ui_debug_marker()

