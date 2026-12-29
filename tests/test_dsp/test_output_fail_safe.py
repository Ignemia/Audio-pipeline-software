"""Input/output nodes and the limiter fail safe when a stage fails (M12 review F1, F11)."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import AudioNode
from src.dsp_math import ScratchBuffer
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.compressor.compressor_scratch_bank import CompressorScratchBank
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_output_controls import GainStage, SafetyLimiter
from tests.support.fault_test_constants import FaultTestConstants
from tests.support.review_fix_constants import ReviewFixConstants


class TestOutputFailSafe:
    """A failed stage never passes raw, non-finite or over-ceiling audio."""

    @staticmethod
    def c_LoudBlock(size: int) -> np.ndarray:
        """Return an over-full-scale block containing non-finite samples."""
        try:
            block = np.full(size, ReviewFixConstants.LOUD, dtype=np.float32)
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
            out = node.m_process(cls.c_LoudBlock(ReviewFixConstants.BLOCK))
            assert bool(np.all(np.isfinite(out)))
            assert float(np.max(np.abs(out))) <= limit
            assert node.m_get_fault_state().m_get_total_failures() == 1
            return True
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_virtual_output_keeps_the_output_cap(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Verify a failing gain stage still leaves the outputCap enforced."""
        try:
            node = VirtualOutputNode()
            assert node.m_set_parameter("outputCap", ReviewFixConstants.CAP_DB).m_is_ok()
            self.c_BreakGain(monkeypatch)
            self.c_AssertFailSafe(node, ReviewFixConstants.CAP_LINEAR)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("factory", [VirtualOutputNode, MicInputNode])
    def test_fallback_is_never_louder_than_the_attenuation_setting(
        self, factory: Callable[[], AudioNode], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify the fail-over output keeps the user's attenuation."""
        try:
            node = factory()
            name = "trim" if isinstance(node, MicInputNode) else "gain"
            assert node.m_set_parameter(name, ReviewFixConstants.ATTENUATE_DB).m_is_ok()
            self.c_BreakGain(monkeypatch)
            self.c_AssertFailSafe(node, ReviewFixConstants.ATTENUATED_PEAK)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    @pytest.mark.parametrize("factory", [VirtualOutputNode, MicInputNode])
    def test_a_buffer_that_cannot_grow_is_a_fault(
        self, factory: Callable[[], AudioNode], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without room for the block, raw sound must not pass as a success."""
        try:
            node = factory()

            def Refuse_To_Grow(*_args: object) -> np.ndarray:
                """Stand for a machine without free memory."""
                try:
                    raise MemoryError("no room")
                finally:
                    pass

            monkeypatch.setattr(ScratchBuffer, "s_Ensure", staticmethod(Refuse_To_Grow))
            self.c_AssertFailSafe(node, 1.0)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_a_compressor_buffer_that_cannot_grow_is_counted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The compressor reports the block as a fault too."""
        try:
            node = CompressorNode()
            monkeypatch.setattr(CompressorScratchBank, "m_ensure", lambda _bank, _count: False)
            node.m_process(np.zeros(ReviewFixConstants.BLOCK, dtype=np.float32))
            assert node.m_get_fault_state().m_get_total_failures() == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_limiter_fallback_clamps_a_block_larger_than_its_scratch(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Verify an oversized block is clamped, not replaced by silence."""
        try:
            node = PeakLimiterNode()
            monkeypatch.setattr(
                SafetyLimiter, "m_process_inplace", lambda _s, _b, _n: False
            )
            out = node.m_process(self.c_LoudBlock(ReviewFixConstants.BIG_BLOCK))
            assert out.shape == (ReviewFixConstants.BIG_BLOCK,)
            assert float(out[-1]) == FaultTestConstants.FULL_SCALE
        except Exception:
            raise
        finally:
            pass
