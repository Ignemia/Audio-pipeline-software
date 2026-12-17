"""Bounded per-client SSE frame queue with drop-oldest semantics."""

import threading
import time
from collections import deque

from src.api.telemetry_stream_constants import TelemetryStreamConstants
from src.dsp_core import ServiceResult, StatusCode


class SseClientChannel:
    """The publisher never blocks on it; the HTTP handler thread blocks in m_pop."""

    def __init__(self, capacity: int) -> None:
        """Create an empty open channel holding at most capacity frames."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_frames: deque[bytes] = deque()
            self.__m_cond: threading.Condition = threading.Condition()
            self.__m_closed: bool = False
            self.__m_dropped: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_push(self, frame: bytes) -> bool:
        """Enqueue without blocking; drop the oldest frame when full; False when closed."""
        try:
            with self.__m_cond:
                if self.__m_closed:
                    return False
                if len(self.__m_frames) >= self.__m_capacity:
                    self.__m_frames.popleft()
                    self.__m_dropped += 1
                self.__m_frames.append(frame)
                self.__m_cond.notify()
                return True
        except Exception:
            return False
        finally:
            pass

    def m_pop(self, timeout_s: float) -> ServiceResult[bytes]:
        """Block up to timeout_s: OK frame, WARNING on timeout, ERROR when closed."""
        try:
            deadline = time.monotonic() + max(0.0, timeout_s)
            with self.__m_cond:
                while True:
                    if self.__m_closed:
                        return ServiceResult.s_Err(
                            TelemetryStreamConstants.MSG_CLOSED, code=StatusCode.ERROR
                        )
                    if self.__m_frames:
                        return ServiceResult.s_Ok(self.__m_frames.popleft())
                    remaining = deadline - time.monotonic()
                    if remaining <= 0.0:
                        return ServiceResult.s_Err(
                            TelemetryStreamConstants.MSG_TIMEOUT, code=StatusCode.WARNING
                        )
                    self.__m_cond.wait(remaining)
        except Exception as exc:
            return ServiceResult.s_Err(f"SSE channel pop failed: {exc}", code=StatusCode.ERROR)
        finally:
            pass

    def m_close(self) -> bool:
        """Close the channel and wake any handler thread blocked in m_pop."""
        try:
            with self.__m_cond:
                self.__m_closed = True
                self.__m_frames.clear()
                self.__m_cond.notify_all()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_closed(self) -> bool:
        """Return True after m_close."""
        try:
            with self.__m_cond:
                return self.__m_closed
        except Exception:
            return True
        finally:
            pass

    def m_get_dropped_count(self) -> int:
        """Return frames discarded by overflow."""
        try:
            with self.__m_cond:
                return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass

    def m_get_pending_count(self) -> int:
        """Return frames queued but not yet written by the handler thread."""
        try:
            with self.__m_cond:
                return len(self.__m_frames)
        except Exception:
            return 0
        finally:
            pass
