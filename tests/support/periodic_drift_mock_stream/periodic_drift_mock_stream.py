"""Periodic 480-frame hardware-like mock exposing native device period."""

import threading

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
            self.__m_packets: list[LoopbackPacket] = []
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_has_data: threading.Event = threading.Event()
            self.__m_consumed: threading.Event = threading.Event()
        except Exception:
            raise
        finally:
            pass

    def m_push_packet(
        self,
        samples: np.ndarray,
        time_s: float,
        is_discontinuity: bool = False,
        hardware_s: float = 0.0,
    ) -> bool:
        """Queue one packet that arrives at ``time_s``; ``hardware_s`` is its own time stamp."""
        try:
            packet = LoopbackPacket(
                samples.astype(np.float32),
                m_is_silent=False,
                m_is_discontinuity=is_discontinuity,
                m_qpc_ns=round(hardware_s * 1e9),
                m_arrival_s=time_s,
            )
            with self.__m_lock:
                self.__m_packets.append(packet)
                self.__m_consumed.clear()
                self.__m_has_data.set()
            return True
        except Exception:
            raise
        finally:
            pass

    def m_wait_consumed(self) -> bool:
        """Block until the capture thread has published every queued packet."""
        try:
            return self.__m_consumed.wait(10.0)
        except Exception:
            raise
        finally:
            pass

    def m_is_event_driven(self) -> bool:
        """The stream wakes the capture thread when a packet arrives."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_wait_for_packet(self, timeout_ms: int) -> bool:
        """Sleep until a packet is queued; asking with an empty queue ends the hand-over."""
        try:
            with self.__m_lock:
                if not self.__m_packets:
                    self.__m_has_data.clear()
                    self.__m_consumed.set()
            return self.__m_has_data.wait(timeout_ms / 1000.0)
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
        """Pop the oldest queued packet; an empty one when nothing is queued."""
        try:
            _ = max_frames
            with self.__m_lock:
                if self.__m_packets:
                    return self.__m_packets.pop(0)
            return LoopbackPacket.s_Empty()
        except Exception:
            raise
        finally:
            pass
