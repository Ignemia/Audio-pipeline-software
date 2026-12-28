"""Input/output nodes and the limiter fail safe when a stage fails (M12 review F1, F11)."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_output_controls import GainStage, SafetyLimiter
from tests.support.fault_test_constants import FaultTestConstants
from tests.support.review_fix_constants import ReviewFixConstants as C


class TestOutputFailSafe:
    """A failed stage never passes raw, non-finite or over-ceiling audio."""

    @staticmethod
    def c_LoudBlock(size: int) -> np.ndarray:
        """Return an over-full-scale block containing non-finite samples."""
        try:
            block = np.full(size, C.LOUD, dtype=np.float32)
            block[0] = np.nan
            block[1] = -np.inf
            return block
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_BreakGain(monkeypatch: pytest.MonkeyPatch) -> bool:
        """Make every GainStage report an in-place processing failure."""
        try:
            monkeypatch.setattr(GainStage, "m_process_inplace", lambda _s, _b, _n: False)
            return True
        except Exception:
            raise
        finally:
            pass

    @classmethod
    def c_AssertFailSafe(cls, node: AudioNode, limit: float) -> bool:
        """Process a loud block and require a finite, limited, counted fail-over output."""
        try:
            out = node.m_process(cls.c_LoudBlock(C.BLOCK))
            assert bool(np.all(np.isfinite(out)))
            assert float(np.max(np.abs(out))) <= limit
            assert node.m_get_fault_state().m_get_total_failures() == 1
            return True
        except Exception:
            raise
        finally:
            pass

    def test_virtual_output_keeps_the_output_cap(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Verify a failing gain stage still leaves the outputCap enforced."""
        try:
            node = VirtualOutputNode()
            assert node.m_set_parameter("outputCap", C.CAP_DB).m_is_ok()
            self.c_BreakGain(monkeypatch)
            self.c_AssertFailSafe(node, C.CAP_LINEAR)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("factory", [VirtualOutputNode, MicInputNode])
    def test_fallback_is_never_louder_than_the_attenuation_setting(
        self, factory: Callable[[], AudioNode], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify the fail-over output keeps the user's attenuation."""
        try:
            node = factory()
            assert node.m_set_parameter("gain", C.ATTENUATE_DB).m_is_ok()
            self.c_BreakGain(monkeypatch)
            self.c_AssertFailSafe(node, C.ATTENUATED_PEAK)
        except Exception:
            raise
        finally:
            pass

    def test_limiter_fallback_clamps_a_block_larger_than_its_scratch(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify an oversized block is clamped, not replaced by silence."""
        try:
            node = PeakLimiterNode()
            monkeypatch.setattr(
                SafetyLimiter, "m_process_inplace", lambda _s, _b, _n: False
            )
            out = node.m_process(self.c_LoudBlock(C.BIG_BLOCK))
            assert out.shape == (C.BIG_BLOCK,)
            assert float(out[-1]) == FaultTestConstants.FULL_SCALE
        except Exception:
            raise
        finally:
            pass
