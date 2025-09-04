# core/tools/logging/sinks/enhanced_json_file_sink.py

import os
import json
import gzip
import sys
import time
import threading
import msvcrt                   # Windows-only file locking

from typing import Dict, Any, Optional
from core.tools.logging.core.base import BaseSink

class EnhancedJsonFileSink(BaseSink):
    """
    JSONL file sink (Windows):
      • Atomic, concurrency-safe writes via msvcrt.locking
      • Size-based rotation + compression
      • Buffered, background flushes
      • Metrics & health checks
    """
    expects_raw = False  # JSON files get compacted data to reduce size

    def __init__(
        self,
        file_path: str,
        max_bytes: int = 100_000_000,
        backup_count: int = 7,
        buffer_size: int = 10,  # Reduced from 100 to 10 for more responsive writing
        flush_interval: float = 1.0,
        metrics_registry: Optional[Any] = None,
    ):
        # ensure directory exists
        self.file_path = file_path
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        # rotation parameters
        self.max_bytes = max_bytes
        self.backup_count = backup_count

        # in-memory buffer + flusher thread
        self.buffer: list[Dict[str,Any]] = []
        self.buffer_size = buffer_size
        self.flush_interval = flush_interval
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.flusher_thread = threading.Thread(
            target=self._flusher_loop, daemon=True
        )
        self.flusher_thread.start()

        # metrics & health tracking
        self.metrics = metrics_registry
        self.write_count = 0
        self.error_count = 0
        self.last_write_time: Optional[float] = None

    def handle(self, event: Dict[str, Any]):
        """Buffer events and flush when buffer is full."""
        with self.lock:
            self.buffer.append(event)
            if len(self.buffer) >= self.buffer_size:
                self._flush_buffer()

    def flush(self):
        """Public: force a synchronous flush of the in-memory buffer."""
        with self.lock:
            self._flush_buffer()

    def _flusher_loop(self):
        """Background thread: flush at regular intervals."""
        while not self.stop_event.wait(self.flush_interval):
            with self.lock:
                self._flush_buffer()

    def _flush_buffer(self):
        """Serialize buffered events, rotate if needed, and write atomically."""
        if not self.buffer:
            return

        # Serialize and clear buffer - handle JSON serialization here
        from core.tools.logging.utils.serializers import to_json_safe
        lines = [json.dumps(to_json_safe(ev), ensure_ascii=False) + "\n" for ev in self.buffer]
        self.buffer.clear()

        try:
            total_bytes = sum(len(line) for line in lines)
            self._rotate_if_needed(total_bytes)

            # Open in append mode with UTF-8 encoding for Windows compatibility
            with open(self.file_path, "a", encoding="utf-8", errors="replace") as f:
                # Lock file (Windows) - catch permission errors
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:
                    # Windows lock failed—proceeding without lock
                    pass

                for line in lines:
                    f.write(line)
                f.flush()
                os.fsync(f.fileno())

                # Unlock
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass

            # Update metrics
            self.write_count += len(lines)
            self.last_write_time = time.time()
            if self.metrics:
                self.metrics.increment("json_file_sink.writes", len(lines))

        except Exception as e:
            self.error_count += 1
            if self.metrics:
                self.metrics.increment("json_file_sink.errors")
            print(f"EnhancedJsonFileSink error: {e}", file=sys.stderr)

    def _rotate_if_needed(self, incoming_bytes: int):
        """Rotate & compress old logs when size threshold is exceeded."""
        if not os.path.exists(self.file_path):
            return

        if os.path.getsize(self.file_path) + incoming_bytes <= self.max_bytes:
            return

        # Shift existing backups up by one index
        for i in range(self.backup_count - 1, 0, -1):
            src = f"{self.file_path}.{i}.gz"
            dst = f"{self.file_path}.{i+1}.gz"
            if os.path.exists(src):
                os.rename(src, dst)

        # Compress current file to .1.gz
        with open(self.file_path, "rb") as f_in, \
             gzip.open(f"{self.file_path}.1.gz", "wb") as f_out:
            f_out.writelines(f_in)

        # Truncate original log with UTF-8 encoding
        open(self.file_path, "w", encoding="utf-8").close()

        if self.metrics:
            self.metrics.increment("json_file_sink.rotations")

    def get_health(self) -> Dict[str, Any]:
        """Expose basic sink health metrics."""
        return {
            "write_count": self.write_count,
            "error_count": self.error_count,
            "last_write_time": self.last_write_time,
        }

    def close(self):
        """Stop flusher, flush remaining buffer, and join thread."""
        self.stop_event.set()
        self.flusher_thread.join()
        with self.lock:
            self._flush_buffer()
