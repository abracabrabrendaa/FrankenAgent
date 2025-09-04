from core.tools.channels.base_adapter import BaseChannelAdapter
from core.tools.channels.registry import channel_registry
from core.tools.logging.debug import debug

class TestAdapter(BaseChannelAdapter):
    sent = []  # class-level to inspect in tests

    async def route_message(self, source_id: str, message_data: dict) -> str:
        """Test implementation - just echo back"""
        return f"Test echo: {message_data.get('text', '')}"

    async def send_message(self, target_id: str, message: str) -> bool:
        TestAdapter.sent.append((target_id, message))
        return True

channel_registry.register_adapter("test", TestAdapter())
