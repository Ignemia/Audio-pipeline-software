"""Deterministic speaker packet source for loopback thread and drift tests."""

import time

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class MockLoopbackStream(ILoopbackStream):
    """Deterministic speaker packet source for loopback thread & drift tests."""

    def __init__(
        self, sample_rate: int = 48000, period_frames: int = 480, can_start: bool = True
    ) -> None:
        """Start with an empty packet queue and the period of a real 48 kHz speaker."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_period_frames: int = period_frames
            self.__m_packets: list[tuple[np.ndarray, bool]] = []
            self.__m_started: bool = False
            self.__m_closed: bool = False
            self.__m_can_start: bool = can_start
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
        """Start, unless refused, closed or already running, as WASAPI does."""
        try:
            if not self.__m_can_start or self.__m_closed or self.__m_started:
                return False
            self.__m_started = True
            return True
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop; False when it does not run."""
        try:
            was_started, self.__m_started = self.__m_started, False
            return was_started
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """Close; a closed stream cannot be started again."""
        try:
            self.__m_started = False
            self.__m_closed = True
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
        """Return the emulated WASAPI period in frames."""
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
                empty = np.zeros(0, dtype=np.float32)
                return LoopbackPacket(empty, m_arrival_s=time.perf_counter())
            pkt, silent = self.__m_packets.pop(0)
            now = time.perf_counter()
            return LoopbackPacket(pkt[:max_frames], m_is_silent=silent, m_arrival_s=now)
        except Exception:
            raise
        finally:
            pass
