def check_process_registration(logger):
    """Check process-bound registration during app startup"""
    import os, sys
    sm = logger.sink_manager
    
    sink_names = [type(s).__name__ for s in getattr(sm, '_sinks', [])]
    
    boot_info = {
        "pid": os.getpid(),
        "sinks": sink_names,
        "file": __file__,
        "python": sys.executable
    }
    
    print(f"[BOOT] pid={boot_info['pid']} sinks={boot_info['sinks']} file={boot_info['file']} python={boot_info['python']}")
    
    return boot_info
