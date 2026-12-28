"""Bounded drop-oldest buffer between the DSP thread and the telemetry readers."""

from collections import deque

from src.visualizer.pipeline_telemetry_packet import PipelineTelemetryPacket
from src.visualizer.telemetry_constants import TelemetryConstants


class TelemetrySpscQueue:
    """Non-blocking drop-oldest queue; the DSP thread pushes, several threads peek the latest."""

    def __init__(self, max_packets: int = TelemetryConstants.QUEUE_MAX_PACKETS) -> None:
        """Initialize fixed-capacity deque and drop counter."""
        try:
            self.__m_max_packets: int = max(1, max_packets)
            self.__m_deque: deque[PipelineTelemetryPacket] = deque(maxlen=self.__m_max_packets)
            self.__m_dropped_count: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing TelemetrySpscQueue: {exc}") from exc
        finally:
            pass

    def m_push_drop_oldest(self, packet: PipelineTelemetryPacket) -> bool:
        """Enqueue packet without blocking; drops oldest entry when full."""
        try:
            if len(self.__m_deque) >= self.__m_max_packets:
                self.__m_dropped_count += 1
            self.__m_deque.append(packet)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_pop_oldest(self) -> PipelineTelemetryPacket | None:
        """Pop and return oldest packet, or None when empty."""
        try:
            return self.__m_deque.popleft()
        except IndexError:
            return None
        finally:
            pass

    def m_peek_latest(self) -> PipelineTelemetryPacket | None:
        """Return most recent packet without removing it, or None when empty."""
        try:
            return self.__m_deque[-1]
        except IndexError:
            return None
        finally:
            pass

    def m_get_dropped_count(self) -> int:
        """Return packets pushed out of the full queue (peeking readers remove none)."""
        try:
            return self.__m_dropped_count
        except Exception:
            return 0
        finally:
            pass

    def m_get_size(self) -> int:
        """Return current queued packet count."""
        try:
            return len(self.__m_deque)
        except Exception:
            return 0
        finally:
            pass

    def m_clear(self) -> bool:
        """Empty queue and reset dropped counter."""
        try:
            self.__m_deque.clear()
            self.__m_dropped_count = 0
            return True
        except Exception:
            return False
        finally:
            pass

