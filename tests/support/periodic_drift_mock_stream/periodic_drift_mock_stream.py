"""Periodic 480-frame hardware-like mock exposing native device period."""

import time

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class PeriodicDriftMockStream(ILoopbackStream):
    """Periodic 480-frame hardware-like mock exposing native device period."""

    def __init__(self, sample_rate: int = 48000, period_frames: int = 480) -> None:
        """Initialize mock stream sample rate and hardware frame period."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_period_frames: int = period_frames
            self.__m_started: bool = False
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Mark periodic stream started."""
        try:
            self.__m_started = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Mark periodic stream stopped."""
        try:
            self.__m_started = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close periodic stream."""
        try:
            self.__m_started = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return native stream sample rate."""
        try:
            return self.m_sample_rate
        except Exception:
            raise
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return emulated WASAPI event period in frames."""
        try:
            return self.__m_period_frames
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return silent empty packet."""
        try:
            _ = max_frames
            return LoopbackPacket(np.zeros(0, dtype=np.float32), arrival_s=time.perf_counter())
        except Exception:
            raise
        finally:
            pass
