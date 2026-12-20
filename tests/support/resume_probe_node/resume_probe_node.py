"""Gain node with a blended bypass that counts its processing and resume calls."""

import numpy as np

from src.dsp_math import BypassCrossfader
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fault_test_constants import FaultTestConstants


class ResumeProbeNode(DummyGainNode):
    """Doubles the signal, can fail on demand, and reports a configurable warm-up."""

    def __init__(self, sample_rate: int, warmup: int = 0) -> None:
        """Install a BypassCrossfader; warmup is what m_prepare_resume returns."""
        try:
            super().__init__()
            self.m_set_sample_rate(sample_rate)
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.m_warmup: int = warmup
            self.m_broken: bool = False
            self.m_calls: int = 0
            self.m_resumes: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Count the call and return the configured warm-up."""
        try:
            self.m_resumes += 1
            return self.m_warmup
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Count the block, then fail or apply the gain."""
        try:
            self.m_calls += 1
            if self.m_broken:
                raise RuntimeError(FaultTestConstants.ERROR_TEXT)
            return super().m_process_core(audio_buffer)
        except Exception:
            raise
        finally:
            pass
