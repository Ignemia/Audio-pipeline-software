"""Speaker capture whose packets, start result and death the test decides."""

import threading
from collections import deque

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class ScriptedLoopbackStream(ILoopbackStream):
    """Hands out queued packets; once dead, every read is an error, as in WASAPI."""

    def __init__(
        self,
        period_frames: int = 480,
        can_start: bool = True,
        sample_rate: int = 48000,
        is_event_driven: bool = False,
    ) -> None:
        """Create a living stream that delivers period_frames at a time."""
        try:
            self.m_packets: deque[LoopbackPacket] = deque()
            self.m_is_dead: bool = False
            self.m_is_closed: bool = False
            self.m_awake_calls: int = 0
            self.__m_period_frames: int = period_frames
            self.__m_can_start: bool = can_start
            self.__m_sample_rate: int = sample_rate
            self.__m_is_event_driven: bool = is_event_driven
            self.m_is_waiting: threading.Event = threading.Event()
            self.__m_has_packet: threading.Event = threading.Event()
            self.m_wait_count: int = 0
            self.m_read_count: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Return whether the capture starts."""
        try:
            return self.__m_can_start
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop capture (no-op)."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Remember that the stream was released."""
        try:
            self.m_is_closed = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_deliver(self, packet: LoopbackPacket) -> bool:
        """Queue a packet and wake a capture thread that waits for it, as Windows does."""
        try:
            self.m_packets.append(packet)
            self.__m_has_packet.set()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_is_event_driven(self) -> bool:
        """Return whether Windows wakes the capture thread, or it has to poll."""
        try:
            return self.__m_is_event_driven
        except Exception:
            raise
        finally:
            pass

    def m_wait_for_packet(self, timeout_ms: int) -> bool:
        """Sleep until a packet is delivered; a dead speaker wakes nobody."""
        try:
            self.m_wait_count += 1
            if self.m_packets:
                return True
            self.m_is_waiting.set()
            is_woken = self.__m_has_packet.wait(timeout_ms / 1000.0)
            self.__m_has_packet.clear()
            return is_woken
        except Exception:
            raise
        finally:
            pass

    def m_keep_speakers_awake(self) -> bool:
        """Count how often the capture loop asks for the speakers to be kept awake."""
        try:
            self.m_awake_calls += 1
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return the speaker's sample rate."""
        try:
            return self.__m_sample_rate
        except Exception:
            raise
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return the emulated device period."""
        try:
            return self.__m_period_frames
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return the next queued packet, an empty one, or an error once the speaker is gone."""
        try:
            _ = max_frames
            self.m_read_count += 1
            if self.m_is_dead or not self.m_packets:
                return LoopbackPacket(np.zeros(0, dtype=np.float32), m_is_error=self.m_is_dead)
            return self.m_packets.popleft()
        except Exception:
            raise
        finally:
            pass
