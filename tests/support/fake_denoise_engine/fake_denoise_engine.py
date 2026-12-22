"""Denoise engine without a model: delays and scales the input, and fails on command."""

import threading

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.denoise import DenoiseEngine


class FakeDenoiseEngine(DenoiseEngine):
    """Output = gain * input, core_latency samples later."""

    def __init__(
        self, core_latency: int = 1440, gain: float = 1.0, headroom: int = 0
    ) -> None:
        """Start healthy and unblocked."""
        try:
            self.m_core_latency: int = core_latency
            self.m_gain: float = gain
            self.m_headroom: int = headroom
            self.m_history: np.ndarray = np.zeros(core_latency, np.float32)
            self.m_late: bool = False
            self.m_alive: bool = False
            self.m_can_start: bool = True
            self.m_starts: int = 0
            self.m_hops: int = 0
            self.m_open: threading.Event = threading.Event()
            self.m_open.set()
            self.m_entered: threading.Event = threading.Event()
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Count the start."""
        try:
            self.m_starts += 1
            self.m_alive = self.m_can_start
            if not self.m_can_start:
                return ServiceResult.s_Err("scripted start failure", StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Delay and scale one hop; waits while m_open is cleared."""
        try:
            self.m_entered.set()
            self.m_open.wait(timeout=30.0)
            self.m_hops += 1
            joined = np.concatenate((self.m_history, hop_in))
            hop_out[:] = joined[: hop_in.shape[0]] * self.m_gain
            self.m_history = joined[hop_in.shape[0] :]
            return self.m_alive and not self.m_late
        except Exception:
            raise
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the scripted delay."""
        try:
            return self.m_core_latency
        except Exception:
            raise
        finally:
            pass

    def m_get_headroom_samples(self) -> int:
        """Return the scripted extra delay."""
        try:
            return self.m_headroom
        except Exception:
            raise
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return the scripted life sign."""
        try:
            return self.m_alive
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the delay line."""
        try:
            self.m_history = np.zeros(self.m_core_latency, np.float32)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_close(self) -> bool:
        """End the engine."""
        try:
            self.m_alive = False
            return True
        except Exception:
            raise
        finally:
            pass
