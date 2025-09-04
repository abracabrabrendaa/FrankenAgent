"""
Test the barrier ACK functionality in ThreadSequencer to fix the race condition.

This test verifies that:
1. Events before barrier are guaranteed to be rendered before HITL prompt
2. Events after barrier are cut and don't leak during pause
3. The barrier provides deterministic flush-before-prompt behavior
"""

import asyncio
import pytest
from unittest.mock import Mock
from core.display.sequencer import ThreadSequencer


class TestThreadSequencerBarrier:
    """Test the barrier ACK functionality in ThreadSequencer."""

    @pytest.fixture
    def sequencer(self):
        """Create a fresh sequencer for each test."""
        return ThreadSequencer(max_queue_size=100)

    @pytest.fixture
    def mock_renderer(self):
        """Create a mock renderer that tracks calls."""
        renderer = Mock()
        renderer.return_value = None
        return renderer

    def test_enqueue_barrier_returns_future(self, sequencer):
        """Test that enqueue_barrier returns a Future for ACK."""
        thread_id = "test_thread"
        
        # Enqueue a barrier
        ack_future = sequencer.enqueue_barrier(thread_id)
        
        # Verify it returns a Future
        assert isinstance(ack_future, asyncio.Future)
        assert not ack_future.done()  # Should not be done yet

    @pytest.mark.asyncio
    async def test_barrier_flush_then_cut(self, sequencer):
        """Test that barrier guarantees flush-before-prompt and cuts post-barrier events."""
        thread_id = "test_thread"
        rendered = []

        # Fake renderer: capture exact render order
        def renderer(ev):
            rendered.append(ev["id"])

        # Enqueue pre-barrier events
        sequencer.enqueue(thread_id, {"id": "e1"}, renderer, True)
        sequencer.enqueue(thread_id, {"id": "e2"}, renderer, True)

        # Insert barrier and await its ACK → guarantees e1/e2 rendered
        ack = sequencer.enqueue_barrier(thread_id)
        await ack

        # At this moment: e1/e2 MUST have been rendered; barrier was consumed.
        assert [ev for ev in rendered] == ["e1", "e2"]

        # Now freeze and cut anything arriving after the barrier
        sequencer.pause(thread_id)

        # Enqueue post-barrier events that should NOT show up
        sequencer.enqueue(thread_id, {"id": "e3"}, renderer, True)
        sequencer.enqueue(thread_id, {"id": "e4"}, renderer, True)

        # Clear pending removes e3/e4 from the queue
        sequencer.clear_pending(thread_id)

        # Nothing else should have rendered while paused
        await asyncio.sleep(0.05)  # let worker spin if needed
        assert [ev for ev in rendered] == ["e1", "e2"]

        # Resume; no replay since we dropped
        sequencer.resume(thread_id)
        await asyncio.sleep(0.05)
        assert [ev for ev in rendered] == ["e1", "e2"]

    @pytest.mark.asyncio
    async def test_barrier_ack_guarantees_flush(self, sequencer):
        """Test that awaiting barrier ACK guarantees all prior events are rendered."""
        thread_id = "test_thread"
        render_calls = []

        def mock_renderer(event):
            render_calls.append(event["id"])

        # Enqueue several events
        sequencer.enqueue(thread_id, {"id": "event1"}, mock_renderer, True)
        sequencer.enqueue(thread_id, {"id": "event2"}, mock_renderer, True)
        sequencer.enqueue(thread_id, {"id": "event3"}, mock_renderer, True)

        # Insert barrier and await ACK
        ack = sequencer.enqueue_barrier(thread_id)
        await ack

        # All events before barrier must be rendered
        assert render_calls == ["event1", "event2", "event3"]

    @pytest.mark.asyncio
    async def test_clear_pending_removes_post_barrier_events(self, sequencer):
        """Test that clear_pending removes events that arrived after the barrier."""
        thread_id = "test_thread"
        render_calls = []

        def mock_renderer(event):
            render_calls.append(event["id"])

        # Enqueue pre-barrier events
        sequencer.enqueue(thread_id, {"id": "pre1"}, mock_renderer, True)
        sequencer.enqueue(thread_id, {"id": "pre2"}, mock_renderer, True)

        # Insert barrier and await ACK
        ack = sequencer.enqueue_barrier(thread_id)
        await ack

        # Verify pre-barrier events rendered
        assert render_calls == ["pre1", "pre2"]

        # Now enqueue post-barrier events
        sequencer.enqueue(thread_id, {"id": "post1"}, mock_renderer, True)
        sequencer.enqueue(thread_id, {"id": "post2"}, mock_renderer, True)

        # Clear pending should remove post-barrier events
        sequencer.clear_pending(thread_id)

        # Wait a bit to ensure no additional rendering
        await asyncio.sleep(0.05)
        
        # Only pre-barrier events should have been rendered
        assert render_calls == ["pre1", "pre2"]

    @pytest.mark.asyncio
    async def test_worker_waits_at_barrier_until_resumed(self, sequencer):
        """Test that worker waits at barrier until resumed."""
        thread_id = "test_thread"
        render_calls = []

        def mock_renderer(event):
            render_calls.append(event["id"])

        # Enqueue events and barrier
        sequencer.enqueue(thread_id, {"id": "event1"}, mock_renderer, True)
        ack = sequencer.enqueue_barrier(thread_id)
        
        # Wait for barrier ACK
        await ack
        
        # Pause the sequencer BEFORE enqueuing post-barrier events
        sequencer.pause(thread_id)
        
        # Now enqueue post-barrier events (these should NOT be processed)
        sequencer.enqueue(thread_id, {"id": "event2"}, mock_renderer, True)

        # Wait a bit for worker to process
        await asyncio.sleep(0.1)

        # Only event1 should be processed (before barrier)
        assert render_calls == ["event1"]

        # Resume the sequencer
        sequencer.resume(thread_id)

        # Wait a bit more for worker to continue
        await asyncio.sleep(0.1)

        # Now event2 should be processed (after barrier, after resume)
        assert render_calls == ["event1", "event2"]

    @pytest.mark.asyncio
    async def test_multiple_barriers_work_correctly(self, sequencer):
        """Test that multiple barriers work correctly."""
        thread_id = "test_thread"
        render_calls = []

        def mock_renderer(event):
            render_calls.append(event["id"])

        # Enqueue: event1, barrier1
        sequencer.enqueue(thread_id, {"id": "event1"}, mock_renderer, True)
        barrier1_ack = sequencer.enqueue_barrier(thread_id)
        
        # Wait for first barrier ACK
        await barrier1_ack
        assert render_calls == ["event1"]
        
        # Now enqueue: event2, barrier2
        sequencer.enqueue(thread_id, {"id": "event2"}, mock_renderer, True)
        barrier2_ack = sequencer.enqueue_barrier(thread_id)
        
        # Wait for second barrier ACK
        await barrier2_ack
        assert render_calls == ["event1", "event2"]
        
        # Now enqueue event3 after the second barrier
        sequencer.enqueue(thread_id, {"id": "event3"}, mock_renderer, True)

        # Clear pending after second barrier - this removes event3
        sequencer.clear_pending(thread_id)

        # Resume to process remaining events
        sequencer.resume(thread_id)
        await asyncio.sleep(0.1)

        # event3 was cleared by clear_pending, so it should not be processed
        assert render_calls == ["event1", "event2"]

    def test_clear_pending_with_empty_queue(self, sequencer):
        """Test that clear_pending works correctly with empty queue."""
        thread_id = "test_thread"
        
        # Should not raise any exceptions
        sequencer.clear_pending(thread_id)
        
        # Verify queue is still empty
        q = sequencer._queues[thread_id]
        assert q.empty()

    @pytest.mark.asyncio
    async def test_barrier_with_no_events(self, sequencer):
        """Test that barrier works correctly when no events precede it."""
        thread_id = "test_thread"
        
        # Insert barrier with no prior events
        ack = sequencer.enqueue_barrier(thread_id)
        
        # ACK should resolve immediately
        await ack
        
        # Should complete without error
        assert ack.done()
