"""Paced sine-tone loopback stream so race probes exercise the real capture/ASRC path."""

import time

import numpy as np

from src.audio import ILoopbackStream, LoopbackPacket


class ToneLoopbackStream(ILoopbackStream):
    """Polled (not event-driven) loopback emitting one tone packet per device period."""

    SAMPLE_RATE: int = 48000
    PERIOD_FRAMES: int = 480
    TONE_HZ: float = 440.0
    AMP: float = 0.5

    def __init__(self) -> None:
        """Initialize phase and pacing state."""
        try:
            self.__m_next_s: float = time.perf_counter()
            self.__m_pos: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> bool:
        """Restart packet pacing."""
        try:
            self.__m_next_s = time.perf_counter()
            return True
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
        """Release the stream (no-op)."""
        try:
            return True
        except Exception:
            raise
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return the native 48 kHz rate."""
        try:
            return ToneLoopbackStream.SAMPLE_RATE
        except Exception:
            raise
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return the emulated WASAPI period (enables the periodic ASRC path)."""
        try:
            return ToneLoopbackStream.PERIOD_FRAMES
        except Exception:
            raise
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return one tone period when it is due, otherwise an empty packet."""
        try:
            now = time.perf_counter()
            if now < self.__m_next_s:
                return LoopbackPacket(np.zeros(0, dtype=np.float32), m_arrival_s=now)
            n = min(max_frames, ToneLoopbackStream.PERIOD_FRAMES)
            idx = np.arange(self.__m_pos, self.__m_pos + n, dtype=np.float64)
            self.__m_pos += n
            self.__m_next_s += n / float(ToneLoopbackStream.SAMPLE_RATE)
            tone = np.sin(2.0 * np.pi * ToneLoopbackStream.TONE_HZ * idx / self.SAMPLE_RATE)
            samples = (ToneLoopbackStream.AMP * tone).astype(np.float32)
            return LoopbackPacket(samples, m_is_silent=False, m_arrival_s=time.perf_counter())
        except Exception:
            raise
        finally:
            pass
