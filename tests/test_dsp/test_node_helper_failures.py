"""A math helper that reports failure on the audio path is a node fault, not a silent reuse."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode
from src.dsp_math import BiquadSosCascade, DspUnitConverter, ParameterSmoother
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.eq import EqDesigner, EqFilterBank
from src.dsp_nodes.eq.eq_parameter_config import EqParameterConfig


class TestNodeHelperFailures:
    """A refused conversion, ramp or coefficient set never counts as success."""

    BLOCK: int = 128
    LEVEL: float = 0.5

    @pytest.mark.parametrize(
        ("owner", "helper"),
        [
            (DspUnitConverter, "s_DbToLinearInto"),
            (DspUnitConverter, "s_PowerToDbInto"),
            (ParameterSmoother, "m_fill_ramp"),
        ],
    )
    def test_compressor_counts_a_refused_helper_as_a_fault(
        self, monkeypatch: pytest.MonkeyPatch, owner: type, helper: str
    ) -> None:
        """The block is contained and counted instead of being built on the last block's data."""
        try:
            node = CompressorNode()
            monkeypatch.setattr(owner, helper, lambda *_args: False)
            node.m_process(np.full(self.BLOCK, self.LEVEL, dtype=np.float32))
            assert node.m_get_fault_state().m_get_total_failures() == 1
        except Exception:
            raise
        finally:
            pass

    def test_eq_bank_does_not_take_over_refused_coefficients(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A design that the filter refuses stays not applied."""
        try:
            config = EqParameterConfig()
            designed = EqDesigner.s_Design(config.m_get_settings(NodeConfigMode.BASIC), 48000)
            design = designed.m_get_data()
            assert design is not None
            bank = EqFilterBank(48000)
            monkeypatch.setattr(BiquadSosCascade, "m_set_sos", lambda *_args: False)
            assert bank.m_apply(design) is False
        except Exception:
            raise
        finally:
            pass
