def log_display_metrics(sink_manager, logger):
    for s in getattr(sink_manager, "_sinks", []):
        if "display" in s.__class__.__name__.lower() or ("sink" in dir(s) and "display" in s.sink.__class__.__name__.lower()):
            seen = getattr(s, "_seen", None)
            dropped = getattr(s, "_dropped", None)
            last_error = getattr(s, "_last_error", None)
            logger.debug("display_metrics", extra={
                "event_type": "display_metrics",
                "seen": seen, "dropped": dropped, "last_error": last_error
            })

