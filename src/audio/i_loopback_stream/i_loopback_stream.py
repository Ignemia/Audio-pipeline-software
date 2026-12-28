"""Abstract speaker loopback capture handle allowing deterministic mock injection."""

import time
from abc import ABC, abstractmethod

import numpy as np

from src.audio.loopback_packet import LoopbackPacket


class ILoopbackStream(ABC):
    """Abstract speaker loopback capture handle allowing deterministic mocking."""

    @abstractmethod
    def m_start(self) -> bool:
        """Start loopback packet capture."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_stop(self) -> bool:
        """Stop loopback packet capture."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_close(self) -> bool:
        """Release underlying COM or native loopback handles."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_get_native_sample_rate(self) -> int:
        """Return captured speaker stream sample rate in Hz."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    @abstractmethod
    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Return (mono_float32_frames, is_silent) non-blocking for next available packet."""
        try:
            _ = max_frames
            return (np.zeros(0, dtype=np.float32), True)
        except Exception:
            return (np.zeros(0, dtype=np.float32), True)
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return rich LoopbackPacket wrapping m_read_packet_frames."""
        try:
            samples, is_silent = self.m_read_packet_frames(max_frames)
            return LoopbackPacket(
                samples=samples,
                is_silent=is_silent,
                arrival_s=time.perf_counter(),
            )
        except Exception:
            return LoopbackPacket(samples=np.zeros(0, dtype=np.float32), is_error=True)
        finally:
            pass

    def m_keep_speakers_awake(self) -> bool:
        """Write silence to the speakers; False for a stream that needs none."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_packet(self, timeout_ms: int) -> bool:
        """Wait up to timeout_ms for next event-driven packet (False for polling streams)."""
        try:
            _ = timeout_ms
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return native engine period in source frames (>0 for hardware, 0 for mocks)."""
        try:
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_is_event_driven(self) -> bool:
        """Return True when packet arrival uses OS event signaling."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_is_silent_keeper_active(self) -> bool:
        """Return True when companion silent render stream keeps endpoint ticks active."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

