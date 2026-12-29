"""Bounded queue for the log calls of the audio thread."""

from collections import deque

from src.dsp_core.dsp_log_entry import DspLogEntry
from src.dsp_core.i_dsp_log_sink import IDspLogSink


class DspDeferredLogQueue:
    """Entries parked by the audio thread until a drain thread delivers them.

    A full queue drops the oldest entry and counts the loss.
    """

    DEFAULT_CAPACITY: int = 256
    STACK_SKIP_NONE: int = -1  # the call stack of the audio thread is gone by now

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        """Create an empty queue holding at most capacity entries."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_entries: deque[DspLogEntry] = deque(maxlen=self.__m_capacity)
            self.__m_dropped: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_park(self, entry: DspLogEntry) -> bool:
        """Producer: keep one entry; never locks or blocks."""
        try:
            if len(self.__m_entries) >= self.__m_capacity:
                self.__m_dropped += 1
            self.__m_entries.append(entry)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_deliver(self, sink: IDspLogSink) -> int:
        """Consumer: write every parked entry to the sink, oldest first; return how many."""
        try:
            delivered = 0
            while self.__m_entries:
                entry = self.__m_entries.popleft()
                sink.m_write(
                    entry.m_severity,
                    entry.m_component,
                    entry.m_message,
                    entry.m_exc,
                    entry.m_fields,
                    self.STACK_SKIP_NONE,
                )
                delivered += 1
            return delivered
        except Exception:
            return 0
        finally:
            pass

    def m_clear(self) -> bool:
        """Discard every parked entry; the loss count stays."""
        try:
            self.__m_entries.clear()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_dropped(self) -> int:
        """Return entries lost because the queue was full."""
        try:
            return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass
