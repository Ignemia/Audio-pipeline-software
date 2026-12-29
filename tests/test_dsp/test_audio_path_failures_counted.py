"""An error deep inside the gate or the echo canceller is a node fault, not a silent skip."""

from collections.abc import Callable
from typing import NoReturn

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeConfigMode
from src.dsp_math import DspUnitConverter, ScratchBufferSet, SubWindowMinimum
from src.dsp_nodes.aec import AecParamKeys, DoubleTalkDetector, EchoCancellationNode
from src.dsp_nodes.aec.gcc_phat_search import GccPhatSearch
from src.dsp_nodes.aec.pbfdaf_echo_canceller.dsp import Aec_Project_Non_Amplifying
from src.dsp_nodes.gate import NoiseGateNode
from tests.test_dsp.utils import Aec_Make_Far_End_Signal


@pytest.mark.expects_node_faults
class TestAudioPathFailuresCounted:
    """The fault breaker sees the first failed block, so the node does not count as healthy."""

    BLOCK: int = 1024
    BLOCKS: int = 24  # half a second: long enough for a delay search and a noise-floor window

    @staticmethod
    def c_Fail(*_args: object, **_kwargs: object) -> NoReturn:
        """Stand in for a helper that breaks."""
        try:
            raise ValueError("broken helper")
        except Exception:
            raise
        finally:
            pass

    def m_count_failures(self, node: AudioNode) -> int:
        """Send speaker sound and a loud echo of it through node; return the failed blocks."""
        try:
            sound = Aec_Make_Far_End_Signal(self.BLOCKS * self.BLOCK, seed=4)
            for start in range(0, sound.shape[0], self.BLOCK):
                block = sound[start : start + self.BLOCK]
                if isinstance(node, EchoCancellationNode):
                    assert node.m_set_reference_buffer(block, has_signal=True)
                node.m_process(block.copy())
            return node.m_get_fault_state().m_get_total_failures()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("owner", "helper"),
        [
            (DoubleTalkDetector, "m_get_path_gain_estimate"),  # learning step of the filter
            (GccPhatSearch, "m_start"),
            (GccPhatSearch, "m_get_peak"),
            (SubWindowMinimum, "m_prime"),
        ],
    )
    def test_echo_canceller(
        self, monkeypatch: pytest.MonkeyPatch, owner: object, helper: str
    ) -> None:
        """Learning, delay search and noise tracking, which only dereverb needs."""
        try:
            node = EchoCancellationNode()
            assert node.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_ok()
            assert self.m_count_failures(node) == 0
            assert node.m_reset()
            monkeypatch.setattr(owner, helper, self.c_Fail)
            assert self.m_count_failures(node) > 0
        except Exception:
            raise
        finally:
            pass

    def test_echo_subtraction_guard(self) -> None:
        """An output array that cannot take the hop would keep the sound of the last hop."""
        try:
            hop = np.zeros(128, dtype=np.float32)
            with pytest.raises(RuntimeError):
                Aec_Project_Non_Amplifying(
                    mic_hop=hop, echo_fg=hop, err_fg=hop, e_err_fg=0.0, e_mic=0.0,
                    err_out=np.zeros(64, dtype=np.float32), echo_out=hop.copy(), blk=128,
                )
        except Exception:
            raise
        finally:
            pass

    def test_dereverb(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Dereverb that cannot compute its gain."""
        try:
            node = EchoCancellationNode()
            assert node.m_set_parameter(AecParamKeys.CANCEL_SPEAKER_LOOP, False).m_is_ok()
            assert node.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_ok()
            monkeypatch.setattr(DspUnitConverter, "s_PowerRatioToDb", self.c_Fail)
            assert self.m_count_failures(node) > 0
        except Exception:
            raise
        finally:
            pass

    def test_gate_noise_floor(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The noise-floor window of the gate."""
        try:
            node = NoiseGateNode()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED)
            monkeypatch.setattr(np, "median", self.c_Fail)
            steady = np.random.default_rng(2).normal(0.0, 1e-3, self.BLOCK).astype(np.float32)
            for _ in range(self.BLOCKS):
                node.m_process(steady)
            assert node.m_get_fault_state().m_get_total_failures() > 0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("node_class", [EchoCancellationNode, NoiseGateNode])
    def test_buffers_that_cannot_grow(
        self, monkeypatch: pytest.MonkeyPatch, node_class: Callable[[], AudioNode]
    ) -> None:
        """Without work arrays the raw sound is only a contained fault."""
        try:
            node = node_class()
            monkeypatch.setattr(ScratchBufferSet, "m_ensure", lambda *_: False)
            node.m_process(np.zeros(self.BLOCK, dtype=np.float32))
            assert node.m_get_fault_state().m_get_total_failures() == 1
        except Exception:
            raise
        finally:
            pass
