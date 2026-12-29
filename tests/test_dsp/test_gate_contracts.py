"""Unit tests for NoiseGateNode validation, NaN scrubbing, cloning, telemetry, and budget."""

import math

import numpy as np

from src.dsp_core import NodeConfigMode, StatusCode, TelemetryKeys
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.gate import (
    GateParamKeys,
    GateState,
    GateTelemetryKeys,
    NoiseGateNode,
)
from tests.support.cpu_time_meter import CpuTimeMeter
from tests.support.gate_signal_factory import GateSignalFactory


class TestNoiseGateContractsAndPerformance:
    """Verify NaN/Inf scrubbing, strict validation, audition cloning, telemetry, and CPU budget."""

    def test_nan_and_inf_scrubbing(self) -> None:
        """NaN and Inf inputs are scrubbed cleanly with finite output and telemetry."""
        try:
            node = NoiseGateNode()
            dirty = np.array([0.0, np.nan, np.inf, -np.inf, 0.25, -0.25] * 22, dtype=np.float32)
            out = node.m_process(dirty)
            assert out.shape == dirty.shape
            assert out.dtype == np.float32
            assert bool(np.all(np.isfinite(out)))
            metrics = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(metrics, dict)
            assert math.isfinite(float(metrics[GateTelemetryKeys.INPUT_ENV_DBFS]))
        except Exception:
            raise
        finally:
            pass

    def test_strict_parameter_validation(self) -> None:
        """Reject booleans, NaN, Inf, out-of-range numbers, and invalid detectMode strings."""
        try:
            node = NoiseGateNode()
            invalid_cases: list[tuple[str, object]] = [
                (GateParamKeys.THRESH, True),
                (GateParamKeys.THRESH, float("nan")),
                (GateParamKeys.THRESH, -85.0),
                (GateParamKeys.THRESH, 1.0),
                (GateParamKeys.CLOSE_THRESH, False),
                (GateParamKeys.CLOSE_THRESH, float("inf")),
                (GateParamKeys.ATTACK, 0.1),
                (GateParamKeys.ATTACK, 60.0),
                (GateParamKeys.HOLD, -1.0),
                (GateParamKeys.HOLD, 501.0),
                (GateParamKeys.RELEASE, 5.0),
                (GateParamKeys.RELEASE, 1500.0),
                (GateParamKeys.FLOOR, -100.0),
                (GateParamKeys.FLOOR, 3.0),
                (GateParamKeys.DETECT_MODE, "LUFS"),
                (GateParamKeys.DETECT_MODE, 123),
            ]
            for key, bad_val in invalid_cases:
                res = node.m_set_parameter(key, bad_val)
                assert res.m_is_err(), f"Expected rejection for {key}={bad_val!r}"
                assert res.m_get_code() == StatusCode.INVALID_PARAMETER

            assert node.m_set_parameter(GateParamKeys.DETECT_MODE, "peak").m_is_ok()
            assert (
                node.m_get_all_parameters()[GateParamKeys.DETECT_MODE]
                == LevelDetectMode.PEAK.value
            )
            assert node.m_set_parameter(GateParamKeys.DETECT_MODE, "rms").m_is_ok()
            assert (
                node.m_get_all_parameters()[GateParamKeys.DETECT_MODE] == LevelDetectMode.RMS.value
            )
        except Exception:
            raise
        finally:
            pass

    def test_audition_clone_and_sync_from_preserves_dsp_state(self) -> None:
        """m_create_audition_clone() isolates state and m_sync_from() preserves OPEN state."""
        try:
            src = NoiseGateNode()
            src.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert src.m_set_parameter(GateParamKeys.SIDECHAIN_ENABLED, False).m_is_ok()
            assert src.m_set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, False).m_is_ok()
            assert src.m_set_parameter(GateParamKeys.THRESH, -35.0).m_is_ok()
            assert src.m_set_parameter(GateParamKeys.CLOSE_THRESH, -42.0).m_is_ok()

            clone = src.m_create_audition_clone()
            assert isinstance(clone, NoiseGateNode)
            assert clone.m_get_gate_state() == GateState.CLOSED

            loud = GateSignalFactory.s_DcDbfs(-15.0, 1024)
            for start in range(0, 1024, 128):
                clone.m_process(loud[start : start + 128])
            assert clone.m_get_gate_state() == GateState.OPEN
            assert src.m_get_gate_state() == GateState.CLOSED

            assert src.m_set_parameter(GateParamKeys.FLOOR, -90.0).m_is_ok()
            assert clone.m_sync_from(src)
            assert clone.m_get_gate_state() == GateState.OPEN
            assert clone.m_get_all_parameters()[GateParamKeys.FLOOR] == -90.0
        except Exception:
            raise
        finally:
            pass

    def test_telemetry_keys_complete(self) -> None:
        """The nine state, level and threshold GateTelemetryKeys are populated after processing."""
        try:
            node = NoiseGateNode()
            node.m_process(GateSignalFactory.s_DcDbfs(-20.0, 128))
            custom = node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(custom, dict)
            expected_keys = {
                GateTelemetryKeys.GATE_STATE,
                GateTelemetryKeys.INPUT_ENV_DBFS,
                GateTelemetryKeys.GAIN_LINEAR,
                GateTelemetryKeys.GAIN_REDUCTION_DB,
                GateTelemetryKeys.OPEN_THRESH_DB,
                GateTelemetryKeys.CLOSE_THRESH_DB,
                GateTelemetryKeys.DETECT_MODE,
                GateTelemetryKeys.HOLD_REMAINING_MS,
                GateTelemetryKeys.IS_OPEN,
            }
            assert expected_keys.issubset(set(custom.keys()))
        except Exception:
            raise
        finally:
            pass

    def test_realtime_budget_under_500_us_per_128_block(self) -> None:
        """The gate itself needs well under 500 us for a 128-sample block."""
        try:
            node = NoiseGateNode()
            block_speech = GateSignalFactory.s_SineRmsDbfs(-20.0, 300.0, 128)
            block_quiet = GateSignalFactory.s_DcDbfs(-70.0, 128)

            for _ in range(20):
                node.m_process(block_speech)

            def run_blocks() -> bool:
                """Ten blocks of speech, then ten quiet ones."""
                for block in (block_speech, block_quiet):
                    for _ in range(10):
                        node.m_process(block)
                return True

            avg_us = 1000.0 * CpuTimeMeter.s_BestMs(run_blocks) / 20.0
            assert avg_us < 500.0, f"Average 128-sample block took {avg_us:.1f} us (>= 500 us)"
        except Exception:
            raise
        finally:
            pass
