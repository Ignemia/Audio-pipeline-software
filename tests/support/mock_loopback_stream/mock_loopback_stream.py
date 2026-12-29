"""Deterministic speaker packet source for loopback thread and drift tests."""

import time

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class MockLoopbackStream(ILoopbackStream):
    """Deterministic speaker packet source for loopback thread & drift tests."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 0) -> None:
        """Initialize mock loopback packet queue; a period above 0 behaves like a real device."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_period_frames: int = period_frames
            self.__m_packets: list[tuple[np.ndarray, bool]] = []
            self.__m_started: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_push_packet(self, samples: np.ndarray, is_silent: bool = False) -> bool:
        """Enqueue speaker reference samples packet."""
        try:
            self.__m_packets.append((samples.astype(np.float32), is_silent))
            return True
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Mark mock loopback stream started."""
        try:
            self.__m_started = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Mark mock loopback stream stopped."""
        try:
            self.__m_started = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close mock loopback stream."""
        try:
            self.__m_started = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return configured native stream sample rate."""
        try:
            return self.m_sample_rate
        except Exception:
            raise
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return the emulated WASAPI period in frames; 0 means unknown."""
        try:
            return self.__m_period_frames
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Pop oldest queued packet truncated to ``max_frames``."""
        try:
            if not self.__m_packets:
                return LoopbackPacket(np.zeros(0, dtype=np.float32), arrival_s=time.perf_counter())
            pkt, silent = self.__m_packets.pop(0)
            return LoopbackPacket(pkt[:max_frames], is_silent=silent, arrival_s=time.perf_counter())
        except Exception:
            raise
        finally:
            pass
