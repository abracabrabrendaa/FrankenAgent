def print_sink_state(sink_manager):
    rows = []
    for s in getattr(sink_manager, "_sinks", []):
        is_wrapper = hasattr(s, "sink")
        name = s.__class__.__name__
        inner = s.sink.__class__.__name__ if is_wrapper else None
        disabled = getattr(s, "disabled", False)
        failures = getattr(s, "failure_count", None)
        rows.append({"name": name, "inner": inner, "disabled": disabled, "failures": failures})
    return rows

