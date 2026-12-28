"""Captured speaker loopback packet with PCM samples, buffer flags, and QPC timing."""

import time

import numpy as np

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_math import DspConstants


class LoopbackPacket:
    """Captured speaker loopback packet carrying samples and QPC timestamp metadata."""

    def __init__(
        self,
        samples: np.ndarray,
        is_silent: bool = True,
        is_discontinuity: bool = False,
        dev_pos: int = 0,
        qpc_ns: int = 0,
        arrival_s: float = DspConstants.ZERO,
        is_error: bool = False,
    ) -> None:
        """Initialize packet fields for lock-free ring ingestion."""
        try:
            self.m_samples: np.ndarray = samples
            self.m_is_silent: bool = is_silent
            self.m_is_discontinuity: bool = is_discontinuity
            self.m_dev_pos: int = dev_pos
            self.m_qpc_ns: int = qpc_ns
            self.m_arrival_s: float = float(arrival_s)
            self.m_is_error: bool = is_error  # the read failed; not the same as 'no packet yet'
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackPacket: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Empty(
        is_error: bool = False,
        is_discontinuity: bool = False,
        dev_pos: int = 0,
        qpc_ns: int = 0,
    ) -> "LoopbackPacket":
        """Return a packet without sound, stamped with the time of the call."""
        try:
            return LoopbackPacket(
                samples=np.zeros(0, dtype=np.float32),
                is_silent=True,
                is_discontinuity=is_discontinuity,
                dev_pos=dev_pos,
                qpc_ns=qpc_ns,
                arrival_s=time.perf_counter(),
                is_error=is_error,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed creating an empty LoopbackPacket: {exc}") from exc
        finally:
            pass

    def m_frame_count(self) -> int:
        """Return number of mono source frames carried by this packet."""
        try:
            return int(self.m_samples.shape[0])
        except Exception:
            return 0
        finally:
            pass

    def m_effective_timestamp_s(self) -> float:
        """Return monotonic timestamp in seconds (arrival_s when available, else QPC seconds)."""
        try:
            if self.m_arrival_s > DspConstants.ZERO:
                return self.m_arrival_s
            if self.m_qpc_ns > 0:
                return float(self.m_qpc_ns) * WasapiLoopbackConstants.NS_TO_SEC
            return DspConstants.ZERO
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

