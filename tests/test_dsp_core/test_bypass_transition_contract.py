"""Task 10-002 (KD-021): how AudioNode drives its bypass transition."""

from typing import Any

import numpy as np
import pytest

from src.dsp_core import BypassAction, HardBypassSwitch
from src.dsp_math import BypassCrossfader
from tests.support.bypass_test_constants import BypassTestConstants as B
from tests.support.dummy_gain_node import DummyGainNode
from tests.support.fault_test_constants import FaultTestConstants
from tests.support.resume_probe_node import ResumeProbeNode


class TestBypassTransitionContract:
    """T-BYP-09..13."""

    @staticmethod
    def c_Block() -> np.ndarray:
        """Return one constant input block."""
        try:
            return np.full(B.BLOCK, B.DRY, dtype=np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_09_default_is_the_hard_switch(self) -> None:
        """T-BYP-09: without an installed transition both switches act within one block."""
        try:
            node, x = DummyGainNode(default_gain=B.PROBE_GAIN), self.c_Block()
            for enabled in (True, False, True):
                assert node.m_set_enabled(enabled)
                out = node.m_process(x)
                if enabled:
                    np.testing.assert_array_equal(out, x * B.PROBE_GAIN)
                else:
                    assert out is x
                assert node.m_get_telemetry().m_is_bypassed() != enabled
            assert node.m_prepare_resume() == 0
            switch = HardBypassSwitch()
            assert switch.m_begin_block(True) == BypassAction.PROCESS
            assert switch.m_begin_block(False) == BypassAction.PASSTHROUGH
            assert switch.m_start_warmup(0) and switch.m_configure(B.FS) and switch.m_reset()
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_10_telemetry_shows_bypass_during_the_blend(self) -> None:
        """T-BYP-10: the node reports bypassed at once although it still runs for 20 ms."""
        try:
            node, x = ResumeProbeNode(B.FS), self.c_Block()
            node.m_process(x)
            assert not node.m_get_telemetry().m_is_bypassed()
            node.m_set_enabled(False)
            calls = node.m_calls
            out = node.m_process(x)
            assert node.m_calls == calls + 1
            assert node.m_get_telemetry().m_is_bypassed()
            assert B.DRY < float(out[-1]) < B.DRY * B.PROBE_GAIN
            node.m_process(x)
            assert node.m_process(x) is x
            assert node.m_calls == calls + 2
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_t_byp_11_fault_during_blend_cancels_it(self) -> None:
        """T-BYP-11: a node that fails while blending out falls back and is not called again."""
        try:
            node, x = ResumeProbeNode(B.FS), self.c_Block()
            node.m_process(x)
            node.m_set_enabled(False)
            node.m_broken = True
            assert node.m_process(x) is x
            assert node.m_get_fault_state().m_get_total_failures() == 1
            calls = node.m_calls
            assert node.m_process(x) is x
            assert node.m_calls == calls
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_t_byp_12_resume_keeps_the_breaker_half_open(self) -> None:
        """T-BYP-12: off and on gives a tripped node one trial block, not a closed breaker."""
        try:
            node, x = ResumeProbeNode(B.FS), self.c_Block()
            node.m_broken = True
            for _ in range(FaultTestConstants.LIMIT):
                node.m_process(x)
            assert node.m_get_fault_state().m_is_tripped()
            node.m_set_enabled(False)
            node.m_process(x)
            assert node.m_calls == FaultTestConstants.LIMIT
            node.m_set_enabled(True)
            for _ in range(FaultTestConstants.LIMIT):
                assert node.m_process(x) is x
            assert node.m_calls == FaultTestConstants.LIMIT + 1
            assert node.m_get_fault_state().m_is_tripped()
        except Exception:
            raise
        finally:
            pass

    def test_t_byp_13_prepare_resume_runs_once_per_bypass(self) -> None:
        """T-BYP-13: repeated enable calls (clone sync) neither resume nor blend."""
        try:
            node, x = ResumeProbeNode(B.FS, warmup=B.WARMUP), self.c_Block()
            for _ in range(5):
                assert node.m_set_enabled(True)
                np.testing.assert_array_equal(node.m_process(x), x * B.PROBE_GAIN)
            assert node.m_resumes == 0
            for expected in (1, 2):
                node.m_set_enabled(False)
                for _ in range(4):
                    node.m_process(x)
                node.m_set_enabled(True)
                for _ in range(6):
                    node.m_process(x)
                assert node.m_resumes == expected
                np.testing.assert_array_equal(node.m_process(x), x * B.PROBE_GAIN)
            missing: Any = None
            assert not node.m_install_bypass_transition(missing)
            assert node.m_install_bypass_transition(BypassCrossfader(B.FS))
        except Exception:
            raise
        finally:
            pass

    def test_forced_resume_of_the_hard_switch_is_accepted_and_does_nothing(self) -> None:
        """KD-024: nodes with a hard switch keep no stale audio, so the graph may call it freely."""
        try:
            node = DummyGainNode("n", "n", B.FS)
            block = self.c_Block()
            before = node.m_process(block.copy()).copy()
            assert node.m_resume_after_gap()
            np.testing.assert_array_equal(node.m_process(block.copy()), before)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_a_single_failure_costs_one_block(self) -> None:
        """A node that fails once is passed through for that block and works in the next."""
        try:
            node, x = ResumeProbeNode(B.FS), self.c_Block()
            node.m_process(x)
            node.m_broken = True
            assert node.m_process(x) is x
            node.m_broken = False
            np.testing.assert_array_equal(node.m_process(x), x * B.PROBE_GAIN)
            assert not node.m_get_telemetry().m_is_bypassed()
            fault = node.m_get_fault_state()
            assert fault.m_get_consecutive_failures() == 0 and fault.m_get_total_failures() == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
    def test_a_tripped_node_that_recovers_processes_again(self) -> None:
        """A parameter change re-arms the breaker; the node blends in like after a bypass."""
        try:
            node, x = ResumeProbeNode(B.FS), self.c_Block()
            node.m_broken = True
            for _ in range(FaultTestConstants.LIMIT):
                node.m_process(x)
            node.m_broken = False
            assert node.m_process(x) is x  # still open: nothing changed
            assert node.m_set_parameter(DummyGainNode.PARAM_GAIN, 3.0).m_is_ok()
            first = node.m_process(x)
            assert node.m_resumes == 1 and float(first[0]) < 3.0 * B.DRY
            assert not node.m_get_telemetry().m_is_bypassed()
            for _ in range(int(BypassCrossfader.FADE_MS * B.FS / 1000 / B.BLOCK) + 1):
                node.m_process(x)
            np.testing.assert_array_equal(node.m_process(x), x * 3.0)
            assert node.m_resumes == 1
            fault = node.m_get_fault_state()
            assert not fault.m_is_tripped() and fault.m_get_consecutive_failures() == 0
            node.m_broken = True
            assert node.m_process(x) is x
            assert not fault.m_is_tripped()
        except Exception:
            raise
        finally:
            pass
