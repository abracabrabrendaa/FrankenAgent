def bootstrap_logging():
    """Initialize the unified logging system"""
    # Use lazy initialization to avoid circular imports
    from core.tools.logging.core.manager import init_logging
    logger = init_logging()
    
    # Logging plugin registration removed - logging now handled directly by unified logging system
    # No more circular dependency between plugin system and logging system
    
    # Log effective configuration with source information
    if hasattr(logger, 'config') and hasattr(logger.config, 'source'):
        import os
        import logging
        
        # Safe access to sink configurations with fallbacks
        console_sink = logger.config.sinks.get('console_sink')
        jsonfile_sink = logger.config.sinks.get('jsonfile')
        
        logging.getLogger("app").info("effective_logging_config",
            extra={
                "resolved": {
                    "log_level": logger.config.log_level,
                    "console_enabled": console_sink.enabled if console_sink else False,
                    "file_enabled": jsonfile_sink.enabled if jsonfile_sink else False,
                    "file_path": jsonfile_sink.config.get('path', 'unknown') if jsonfile_sink else 'unknown'
                },
                "source": logger.config.source,
                "pid": os.getpid()
            })
    
    # Add guardrails to warn if env intent ≠ active sinks
    if hasattr(logger, 'config') and hasattr(logger, 'sink_manager'):
        cfg = logger.config
        if hasattr(cfg, 'sinks'):
            # Check file sink configuration
            jsonfile_sink = cfg.sinks.get('jsonfile')
            json_sink_enabled = jsonfile_sink.enabled if jsonfile_sink else False
            json_sink_present = any("Json" in str(type(s)) for s in logger.sink_manager.sinks)
            
            if json_sink_enabled and not json_sink_present:
                file_path = jsonfile_sink.config.get('path', 'unknown') if jsonfile_sink else 'unknown'
                logger.warning("file_sink_expected_but_missing", extra={"file_path": file_path})
            elif not json_sink_enabled and json_sink_present:
                logger.warning("file_sink_disabled_but_present")
    
    return logger 