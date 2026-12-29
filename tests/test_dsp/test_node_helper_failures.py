"""A math helper that reports failure on the audio path is a node fault, not a silent reuse."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import AudioNode, NodeConfigMode, ServiceResult
from src.dsp_math import BiquadSosCascade, DspUnitConverter, ParameterSmoother
from src.dsp_nodes.compressor import CompressorNode, CompressorSidechainFilter
from src.dsp_nodes.eq import EqDesigner, EqFilterBank
from src.dsp_nodes.eq.eq_parameter_config import EqParameterConfig
from src.dsp_nodes.limiter import (
    LimiterParamKeys,
    LimiterReactionMode,
    LimiterTelemetryKeys,
    PeakLimiterNode,
)
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.virtual_output import VirtualOutputNode
from src.dsp_output_controls import CeilingCap, GainStage, SafetyLimiter


class TestNodeHelperFailures:
    """A refused conversion, ramp or coefficient set never counts as success."""

    BLOCK: int = 128
    LEVEL: float = 0.5

    @pytest.mark.parametrize(
        ("make_node", "part", "restore_step"),  # restore_step: what clearing asks of the part
        [
            (CompressorNode, CompressorSidechainFilter, "m_reset"),
            (PeakLimiterNode, SafetyLimiter, "m_reset"),
            (MicInputNode, GainStage, "m_restore_defaults"),
            (VirtualOutputNode, CeilingCap, "m_restore_defaults"),
        ],
    )
    def test_reset_reports_a_part_that_refused(
        self,
        monkeypatch: pytest.MonkeyPatch,
        make_node: Callable[[], AudioNode],
        part: type,
        restore_step: str,
    ) -> None:
        """A node does not claim a reset or a restore that one of its parts refused."""
        try:
            node = make_node()
            assert node.m_reset() is True
            monkeypatch.setattr(part, "m_reset", lambda *_args: False)
            assert node.m_reset() is False
            monkeypatch.setattr(part, restore_step, lambda *_args: False)
            assert node.m_clear_parameters() is False
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.expects_node_faults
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

    @pytest.mark.parametrize("refusing_step", ["m_set_sos", "m_reset"])
    def test_eq_bank_reports_refused_coefficients_as_an_error(
        self, monkeypatch: pytest.MonkeyPatch, refusing_step: str
    ) -> None:
        """A design that the filter refuses is an error, not a wish to be asked again."""
        try:
            config = EqParameterConfig()
            designed = EqDesigner.s_Design(config.m_get_settings(NodeConfigMode.BASIC), 48000)
            design = designed.m_get_data()
            assert design is not None
            bank = EqFilterBank(48000)
            assert EqFilterBank(44100).m_can_take(design) is False
            assert EqFilterBank(44100).m_apply(design) is False
            monkeypatch.setattr(BiquadSosCascade, refusing_step, lambda *_args: False)
            assert bank.m_can_take(design) is True
            with pytest.raises(RuntimeError):
                bank.m_apply(design)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("batch", [False, True])
    def test_reaction_mode_is_not_shown_without_its_times(
        self, monkeypatch: pytest.MonkeyPatch, batch: bool
    ) -> None:
        """A refused time leaves the old mode in place and is reported."""
        try:
            node = PeakLimiterNode()
            monkeypatch.setattr(
                SafetyLimiter,
                "m_set_release_ms",
                lambda *_args: ServiceResult.s_Err("refused"),
            )
            key, value = LimiterParamKeys.REACTION_MODE, LimiterReactionMode.SMOOTH.value
            done = (
                node.m_apply_parameter_batch({key: value})
                if batch
                else node.m_set_parameter(key, value)
            )
            assert done.m_is_err()
            assert node.m_get_all_parameters()[key] == LimiterReactionMode.FAST.value
        except Exception:
            raise
        finally:
            pass

    def test_a_reset_limiter_reports_idle_values(self) -> None:
        """No reduction of the last loud block stays on show after a reset."""
        try:
            node = PeakLimiterNode()
            for _ in range(4):
                node.m_process(np.full(self.BLOCK, 4.0, dtype=np.float32))
            key = LimiterTelemetryKeys.IS_LIMITING
            assert node.m_get_telemetry().m_to_dict()["custom_metrics"][key] is True
            assert node.m_reset()
            metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
            assert metrics[key] is False
            assert metrics[LimiterTelemetryKeys.GAIN_REDUCTION_DB] == 0.0
        except Exception:
            raise
        finally:
            pass
