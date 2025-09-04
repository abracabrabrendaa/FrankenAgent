from core.tools.logging.sinks.env_probe_sink import EnvProbeSink

class EnvProbeSinkPlugin:
    NAME = "env_probe"

    @classmethod
    def register(cls, logger, config: dict):
        sink = EnvProbeSink(**config)
        logger.register_sink(sink)

# Plugin registration function
def register(logger, config: dict):
    """Entry point for env_probe sink plugin"""
    EnvProbeSinkPlugin.register(logger, config)
