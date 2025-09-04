# core/display/gates.py
import asyncio
from collections import defaultdict

class FirstTokenGate:
    def __init__(self):
        self._futs = defaultdict(asyncio.Future)

    def arm(self, execution_id: str, node_name: str):
        key = (execution_id, node_name)
        if key not in self._futs or self._futs[key].done():
            self._futs[key] = asyncio.Future()

    def hit(self, execution_id: str, node_name: str):
        key = (execution_id, node_name)
        fut = self._futs.get(key)
        if fut and not fut.done():
            fut.set_result(True)

    async def wait(self, execution_id: str, node_name: str, timeout: float = 1.0):
        key = (execution_id, node_name)
        fut = self._futs.get(key)
        if fut:
            try:
                await asyncio.wait_for(fut, timeout=timeout)
            except asyncio.TimeoutError:
                pass
