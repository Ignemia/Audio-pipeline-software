"""A gate or echo canceller that could not be set up says so instead of reporting success."""

import numpy as np
import pytest

from src.dsp_core import NodeConfigMode, TelemetryKeys
from src.dsp_math import BypassCrossfader, HighPassSlopeCrossfader, SosResponseEvaluator
from src.dsp_nodes.aec import (
    AecParamKeys,
    AecTelemetryKeys,
    EchoCancellationNode,
    PbfdafEchoCanceller,
    SpectralPostFilterService,
)
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.denoise import DenoiseNode
from src.dsp_nodes.eq import EqNode
from src.dsp_nodes.gate import (
    GateLevelDetector,
    GateParamKeys,
    GateTelemetryKeys,
    NoiseGateNode,
    RoomNoiseCalibrator,
)
from src.dsp_nodes.highpass import HighPassFilterNode, HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.limiter import PeakLimiterNode
from src.dsp_nodes.mic_input import MicInputNode
from src.dsp_nodes.speech_gate import SpeechGateNode
from src.dsp_nodes.virtual_output import VirtualOutputNode


class TestNodeRefusalsReported:
    """One part of a node refuses; the node's own answer must be a failure."""

    @pytest.mark.parametrize(
        "node_class",
        [
            EchoCancellationNode,
            NoiseGateNode,
            HighPassFilterNode,
            CompressorNode,
            PeakLimiterNode,
            EqNode,
            MicInputNode,
            VirtualOutputNode,
            DenoiseNode,
            SpeechGateNode,
        ],
    )
    def test_a_refused_bypass_fade_stops_the_constructor(
        self, monkeypatch: pytest.MonkeyPatch, node_class: type
    ) -> None:
        """Without the fade the bypass would click, so the node is not built."""
        try:
            monkeypatch.setattr(BypassCrossfader, "m_configure", lambda *_: False)
            with pytest.raises(RuntimeError):
                node_class()
        except Exception:
            raise
        finally:
            pass

    def test_echo_canceller_reports_a_refused_filter_set_up(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Sample rate and defaults answer with a failure when the filter refuses."""
        try:
            node = EchoCancellationNode()
            monkeypatch.setattr(PbfdafEchoCanceller, "m_configure", lambda *_: False)
            assert node.m_set_sample_rate(44100).m_is_err()
            assert node.m_clear_parameters() is False
        except Exception:
            raise
        finally:
            pass

    def test_gate_reports_a_refused_engine_set_up(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Sample rate, mode, defaults and calibration answer with a failure."""
        try:
            node = NoiseGateNode()
            monkeypatch.setattr(GateLevelDetector, "m_configure", lambda *_, **__: False)
            monkeypatch.setattr(RoomNoiseCalibrator, "m_start", lambda *_: False)
            assert node.m_set_sample_rate(44100).m_is_err()
            assert node.m_set_config_mode(NodeConfigMode.ADVANCED) is False
            assert node.m_clear_parameters() is False
            assert node.m_start_calibration(1000.0).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_a_parameter_the_engines_refuse_answers_with_a_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A stored value the DSP never got is not reported as success."""
        try:
            gate = NoiseGateNode()
            monkeypatch.setattr(GateLevelDetector, "m_configure", lambda *_, **__: False)
            assert gate.m_set_parameter(GateParamKeys.ATTACK, 5.0).m_is_err()
            assert gate.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_err()
            assert gate.m_set_parameter(GateParamKeys.DETECT_MODE, "Peak").m_is_err()

            echo = EchoCancellationNode()
            monkeypatch.setattr(PbfdafEchoCanceller, "m_configure", lambda *_: False)
            assert echo.m_set_parameter(AecParamKeys.TAIL_MS, 64.0).m_is_err()
            monkeypatch.setattr(
                SpectralPostFilterService, "m_configure_post_params", lambda *_, **__: False
            )
            assert echo.m_set_parameter(AecParamKeys.DEREVERB_ENABLED, True).m_is_err()
            assert echo.m_set_parameter(AecParamKeys.AEC_STRENGTH, 60).m_is_err()
            assert echo.m_set_config_mode(NodeConfigMode.BASIC) is False
        except Exception:
            raise
        finally:
            pass

    def test_a_refused_gate_or_echo_value_is_not_used_later(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The next change of another value runs with the value that the node still shows."""
        try:
            gate = NoiseGateNode()
            echo = EchoCancellationNode()
            assert gate.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, 10.0).m_is_ok()
            with monkeypatch.context() as patch:
                patch.setattr(GateLevelDetector, "m_configure", lambda *_, **__: False)
                patch.setattr(PbfdafEchoCanceller, "m_configure", lambda *_: False)
                assert gate.m_set_parameter(GateParamKeys.LOOKAHEAD_MS, 40.0).m_is_err()
                switch = AecParamKeys.CANCEL_SPEAKER_LOOP
                assert echo.m_set_parameter(switch, False).m_is_err()
            assert gate.m_set_parameter(GateParamKeys.ATTACK, 5.0).m_is_ok()
            assert gate.m_get_latency_samples() == 480
            assert echo.m_set_parameter(AecParamKeys.TAIL_MS, 64.0).m_is_ok()
            assert echo.m_is_aec_effective()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("key", "refused", "kept"),
        [(HpfParamKeys.CUTOFF, 200.0, 120.0), (HpfParamKeys.SLOPE, "6 dB/oct", "24 dB/oct")],
    )
    def test_a_refused_high_pass_value_is_not_used_later(
        self, monkeypatch: pytest.MonkeyPatch, key: str, refused: object, kept: object
    ) -> None:
        """The next change of another value runs with the value that the node still shows."""
        try:
            node = HighPassFilterNode()
            assert node.m_set_parameter(key, kept).m_is_ok()
            frequencies = np.array([50.0, 100.0, 200.0])
            before = node.m_get_magnitude_response_db(frequencies)
            with monkeypatch.context() as patch:
                patch.setattr(HighPassSlopeCrossfader, "m_set_targets", lambda *_: False)
                assert node.m_set_parameter(key, refused).m_is_err()
            assert node.m_set_parameter(HpfParamKeys.Q_FACTOR, 0.9).m_is_ok()
            assert node.m_get_parameter(key).m_get_data() == kept
            assert np.allclose(node.m_get_magnitude_response_db(frequencies), before)
        except Exception:
            raise
        finally:
            pass

    def test_a_slope_that_cannot_be_stored_answers_with_a_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The high-pass does not keep quiet about a value it could not store."""
        try:
            node = HighPassFilterNode()
            found = iter([HpfSlopeOrder.ORDER_2, None])
            monkeypatch.setattr(HpfSlopeOrder, "c_TryFromInput", lambda _: next(found))
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "12 dB/oct").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_response_readout_does_not_fail_the_setting(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The filter runs with the new cutoff even if the telemetry numbers cannot be had."""
        try:
            node = HighPassFilterNode()

            def c_Raise(*_: object) -> float:
                """The readout of the numbers fails."""
                raise ValueError("no response")

            monkeypatch.setattr(SosResponseEvaluator, "s_MagnitudeDb", c_Raise)
            assert node.m_set_parameter(HpfParamKeys.CUTOFF, 120.0).m_is_ok()
            assert node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data() == 120.0
        except Exception:
            raise
        finally:
            pass

    def test_cleared_echo_parameters_are_listed_with_their_defaults(self) -> None:
        """A key that a settings file leaves out is still in the node's answer."""
        try:
            node = EchoCancellationNode()
            defaults = node.m_get_all_parameters()
            assert node.m_set_parameter(AecParamKeys.AEC_STRENGTH, 40).m_is_ok()
            assert node.m_clear_parameters()
            assert node.m_get_all_parameters() == defaults
        except Exception:
            raise
        finally:
            pass

    def test_a_reset_leaves_no_old_readings_behind(self) -> None:
        """A gate reset while calibrating, and a reset canceller, show idle values at once."""
        try:
            gate = NoiseGateNode()
            assert gate.m_start_calibration(1000.0).m_is_ok()
            gate.m_process(np.zeros(480, dtype=np.float32))
            assert gate.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS][
                GateTelemetryKeys.IS_CALIBRATING
            ]
            assert gate.m_reset()
            shown = gate.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert shown[GateTelemetryKeys.IS_CALIBRATING] is False
            assert shown[GateTelemetryKeys.IS_OPEN] is False

            echo = EchoCancellationNode()
            assert echo.m_reset()
            shown = echo.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert shown[AecTelemetryKeys.DELAY_LOCKED] is False
            assert shown[AecTelemetryKeys.ESTIMATED_DELAY_MS] == 0.0
        except Exception:
            raise
        finally:
            pass
