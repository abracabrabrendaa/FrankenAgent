# core/display/sequencer.py
import asyncio
from collections import deque
from typing import Callable, Dict, Any, Deque, Tuple, Union

Renderer = Callable[[dict], Any]  # def or async def

class _Barrier:
    """Barrier control event that provides ACK when all prior events are rendered."""
    __slots__ = ("ack",)
    def __init__(self):
        self.ack: asyncio.Future[None] = asyncio.get_event_loop().create_future()

# Type for queue items - can be either normal events or barrier markers
QueueItem = Union[Tuple[dict, Renderer, bool], Tuple[_Barrier, None, bool]]

class ThreadSequencer:
    def __init__(self, max_queue_size: int = 1000):
        self._queues: Dict[str, asyncio.Queue] = {}
        self._workers: Dict[str, asyncio.Task] = {}
        self._maxsize = max_queue_size
        self._paused = {}  # execution_id -> asyncio.Event
        self._stash: Dict[str, Deque[QueueItem]] = {}  # hold pending when dropping

    def _ensure_worker(self, execution_id: str) -> asyncio.Queue:
        q = self._queues.get(execution_id)
        if q is None:
            q = asyncio.Queue(maxsize=self._maxsize)
            self._queues[execution_id] = q
            # Only create async worker if we're in an event loop
            try:
                asyncio.get_running_loop()
                self._workers[execution_id] = asyncio.create_task(self._worker(execution_id, q))
            except RuntimeError:
                # No event loop running, we'll process synchronously
                pass
        
        # Ensure pause/resume event exists
        if execution_id not in self._paused:
            ev = asyncio.Event(); ev.set()
            self._paused[execution_id] = ev
            
        # Ensure stash exists
        if execution_id not in self._stash:
            self._stash[execution_id] = deque()
            
        return q

    def enqueue(self, execution_id: str, event: dict, renderer: Renderer, ordered: bool) -> bool:
        """
        Returns False if queue is full (backpressure policy: drop or escalate).
        """
        q = self._ensure_worker(execution_id)
        
        # Check if we have an async worker running
        if execution_id in self._workers:
            # Async mode: enqueue to worker
            try:
                q.put_nowait((event, renderer, ordered))
                return True
            except asyncio.QueueFull:
                return False
        else:
            # Sync mode: process immediately
            try:
                if asyncio.iscoroutinefunction(renderer):
                    # For async renderers in sync context, run them
                    asyncio.run(renderer(event))
                else:
                    # For sync renderers, call directly
                    renderer(event)
                return True
            except Exception:
                return False

    def enqueue_barrier(self, execution_id: str) -> asyncio.Future[None]:
        """Insert a barrier; returns a future completed once all prior events are rendered."""
        q = self._ensure_worker(execution_id)
        try:
            b = _Barrier()
            q.put_nowait((b, None, True))
            return b.ack
        except asyncio.QueueFull:
            # If queue is full, create a completed future
            future = asyncio.get_event_loop().create_future()
            future.set_result(None)
            return future

    def clear_pending(self, execution_id: str):
        """Drop everything queued after the barrier."""
        self._ensure_worker(execution_id)
        q = self._queues[execution_id]
        try:
            while True:
                q.get_nowait()
        except asyncio.QueueEmpty:
            pass

    def replay_stash(self, execution_id: str):
        """Optionally requeue stashed items (FIFO) on resume."""
        st = self._stash[execution_id]
        q = self._queues[execution_id]
        while st:
            q.put_nowait(st.popleft())
    
    def process_sync(self, execution_id: str):
        """Process any queued events synchronously (for sync contexts)"""
        if execution_id not in self._queues:
            return
        
        q = self._queues[execution_id]
        while not q.empty():
            try:
                event, renderer, ordered = q.get_nowait()
                if asyncio.iscoroutinefunction(renderer):
                    asyncio.run(renderer(event))
                else:
                    renderer(event)
                q.task_done()
            except Exception:
                q.task_done()
                continue

    async def _worker(self, execution_id: str, q: asyncio.Queue):
        while True:
            event, renderer, ordered = await q.get()
            
            # Barrier: ACK immediately (all items before were already rendered)
            if isinstance(event, _Barrier):
                # Important: set ACK before checking pause => driver can rely on flush completion
                if not event.ack.done():
                    event.ack.set_result(None)
                # Now honor pause: wait here until resumed
                await self._paused[execution_id].wait()
                continue
            
            # Normal events respect pause
            await self._paused[execution_id].wait()
            
            try:
                if asyncio.iscoroutinefunction(renderer):
                    if ordered:
                        await renderer(event)  # preserves order
                    else:
                        asyncio.create_task(renderer(event))  # unordered -> fire-and-forget
                else:
                    renderer(event)  # sync -> immediate
            finally:
                q.task_done()

    def pause(self, execution_id: str):
        """Pause output for a specific execution ID."""
        if execution_id not in self._paused:
            ev = asyncio.Event(); ev.set()
            self._paused[execution_id] = ev
        self._paused[execution_id].clear()

    def resume(self, execution_id: str, *, replay: bool = False):
        """Resume output for a specific execution ID."""
        if execution_id not in self._paused:
            ev = asyncio.Event(); ev.set()
            self._paused[execution_id] = ev
        self._paused[execution_id].set()
        if replay:
            self.replay_stash(execution_id)
