"""FaultCoverCrossfader: like BypassCrossfader until a block fails (KD-077)."""

import numpy as np
import pytest

from src.dsp_core import BypassAction, DspEventCode, DspLog
from src.dsp_math import BypassCrossfader, FaultCoverCrossfader
from tests.support.allocation_meter import AllocationMeter

RATE = 48000
BLOCK = 4 * FaultCoverCrossfader.INITIAL_BLOCK_SAMPLES


class TestFaultCoverCrossfader:
    """The transition alone, without a node."""

    def test_without_a_failure_it_is_the_bypass_blend(self) -> None:
        """Bit for bit, through a switch off and on again."""
        try:
            rng = np.random.default_rng(1)
            plain, covering = BypassCrossfader(RATE), FaultCoverCrossfader(RATE)
            for index in range(40):
                dry = rng.normal(0.0, 0.3, 512).astype(np.float32)
                wet = (0.5 * dry).astype(np.float32)
                is_on = not 10 <= index < 20
                action = plain.m_begin_block(is_on)
                assert covering.m_begin_block(is_on) == action
                if action == BypassAction.PASSTHROUGH:
                    assert covering.m_pass(dry) is dry
                    continue
                if action == BypassAction.RESUME:
                    assert plain.m_start_warmup(700) and covering.m_start_warmup(700)
                np.testing.assert_array_equal(
                    covering.m_finish_block(dry, wet), plain.m_finish_block(dry, wet)
                )
        except Exception:
            raise
        finally:
            pass

    def test_the_audio_thread_gets_no_new_array(self) -> None:
        """Neither in a normal block, nor while a failure is covered.

        NumPy takes about 16 kB for the blend; one copy of this block stands out from that.
        """
        try:
            cover = FaultCoverCrossfader(RATE)
            dry = np.full(BLOCK, 0.25, dtype=np.float32)
            wet = np.full(BLOCK, 0.5, dtype=np.float32)

            def run_blocks() -> bool:
                """One good block, one failed block and the way back."""
                cover.m_begin_block(True)
                cover.m_finish_block(dry, wet)
                cover.m_begin_block(True)
                cover.m_cover_fault(dry, 700, lambda block: block)
                assert cover.m_begin_block(True) == BypassAction.RESUME
                cover.m_start_warmup(700)
                return cover.m_finish_block(dry, wet).shape == dry.shape

            assert run_blocks()
            assert AllocationMeter.s_PeakBytes(run_blocks, repeats=2) < dry.nbytes // 4
        except Exception:
            raise
        finally:
            pass

    def test_damaged_input_is_not_played(self) -> None:
        """A failure is often caused by NaN; the cover and the step after it stay finite."""
        try:
            cover = FaultCoverCrossfader(RATE)
            dry = np.full(512, 0.25, dtype=np.float32)
            damaged = dry.copy()
            damaged[[3, -1]] = np.nan, np.inf
            cover.m_begin_block(True)
            cover.m_finish_block(damaged, damaged)
            cover.m_begin_block(True)
            assert np.all(np.isfinite(cover.m_cover_fault(damaged, 100, lambda block: block)))
        except Exception:
            raise
        finally:
            pass

    def test_a_failure_of_the_cover_itself_is_reported(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Both paths still give sound, and each leaves a real-time event."""
        try:
            covering = FaultCoverCrossfader(RATE)
            dry = np.full(512, 0.25, dtype=np.float32)
            ring = DspLog.s_GetEventRing()
            ring.m_drain(ring.DEFAULT_CAPACITY)
            monkeypatch.setattr(covering, "_FaultCoverCrossfader__m_delay_dry", None)
            assert covering.m_pass(dry) is dry
            assert covering.m_cover_fault(dry, 0, np.copy) is not None
            codes = [event[0] for event in ring.m_drain(ring.DEFAULT_CAPACITY)]
            assert codes == [DspEventCode.NODE_EXCEPTION] * 2
        except Exception:
            raise
        finally:
            pass
