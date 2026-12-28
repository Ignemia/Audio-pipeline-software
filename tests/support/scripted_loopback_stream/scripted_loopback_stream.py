"""Speaker capture whose packets, start result and death the test decides."""

from collections import deque

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class ScriptedLoopbackStream(ILoopbackStream):
    """Hands out queued packets; once dead, every read is an error, as in WASAPI."""

    def __init__(self, period_frames: int = 0, can_start: bool = True) -> None:
        """Create a living stream; period_frames > 0 selects the clock-matched path."""
        try:
            self.m_packets: deque[LoopbackPacket] = deque()
            self.m_is_dead: bool = False
            self.m_is_closed: bool = False
            self.m_awake_calls: int = 0
            self.__m_period_frames: int = period_frames
            self.__m_can_start: bool = can_start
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
            return 48000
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

    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Return the samples of the next packet."""
        try:
            packet = self.m_read_packet(max_frames)
            return (packet.m_samples, packet.m_is_silent)
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return the next queued packet, an empty one, or an error once the speaker is gone."""
        try:
            _ = max_frames
            if self.m_is_dead or not self.m_packets:
                return LoopbackPacket(np.zeros(0, dtype=np.float32), is_error=self.m_is_dead)
            return self.m_packets.popleft()
        except Exception:
            raise
        finally:
            pass
