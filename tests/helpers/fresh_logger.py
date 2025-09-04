# tests/helpers/fresh_logger.py
import importlib

def get_fresh_logger():
    """
    Return a brand-new logging manager instance by reloading the module
    (sidesteps the cached singleton and prior registrations).
    """
    import core.tools.logging.core.manager as manager_mod
    importlib.reload(manager_mod)  # resets module-level singletons & bootstraps
    logger = manager_mod.get_logger()
    # hard reset: no sinks, no listeners
    logger.sink_manager.sinks = []
    return logger
