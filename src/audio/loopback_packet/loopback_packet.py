"""Captured speaker loopback packet with PCM samples, buffer flags, and QPC timing."""

import time
from dataclasses import dataclass

import numpy as np

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_math import DspConstants


@dataclass(frozen=True, eq=False)
class LoopbackPacket:
    """Captured speaker loopback packet carrying samples and QPC timestamp metadata."""

    m_samples: np.ndarray
    m_is_silent: bool = True
    m_is_discontinuity: bool = False
    m_qpc_ns: int = 0
    m_arrival_s: float = DspConstants.ZERO
    m_is_error: bool = False  # the read failed; not the same as 'no packet yet'

    @staticmethod
    def s_Empty(
        is_error: bool = False,
        is_discontinuity: bool = False,
        qpc_ns: int = 0,
    ) -> "LoopbackPacket":
        """Return a packet without sound, stamped with the time of the call."""
        try:
            return LoopbackPacket(
                m_samples=np.zeros(0, dtype=np.float32),
                m_is_silent=True,
                m_is_discontinuity=is_discontinuity,
                m_qpc_ns=qpc_ns,
                m_arrival_s=time.perf_counter(),
                m_is_error=is_error,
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

