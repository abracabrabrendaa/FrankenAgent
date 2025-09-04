from core.tools.logging.listeners.env_probe_listener import EnvProbeListener

class EnvProbeListenerPlugin:
    NAME = "env_probe_listener"
    @classmethod
    def register(cls, logger, config: dict):
        logger.register_listener(EnvProbeListener(**config))

def register(logger, config: dict): EnvProbeListenerPlugin.register(logger, config)
