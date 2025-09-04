from core.tools.logging.core.manager import get_logger

def test_contract():
    """Quick sanity snippet to run in the app, not tests"""
    logger = get_logger()

    # Emit a clearly non-JSON-safe payload
    class X: pass
    evt = {"event_type": "diagnostic_contract", "payload": {"obj": X(), "set": {1,2}}}
    logger.emit("workflow_start", **evt)

    print("If the tap file shows 'obj' as '<X 0x..>' and 'set' as list, someone sanitized before display.")

if __name__ == "__main__":
    test_contract()
