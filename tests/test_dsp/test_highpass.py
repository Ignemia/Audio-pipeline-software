"""M10 S5-S8: HighPassFilterNode response, Q semantics, validation, presets, contract."""

from typing import Any

import numpy as np
from scipy import signal

from src.dsp_core import NodeConfigMode, TelemetryKeys
from src.dsp_math import HighPassSosDesigner
from src.dsp_nodes.highpass import (
    HighPassFilterNode,
    HpfParamKeys,
    HpfPresetCatalog,
    HpfPresetId,
    HpfSlopeOrder,
    HpfTelemetryKeys,
)
from tests.support.hpf_response_probe import HpfResponseProbe
from tests.support.m10_hpf_test_constants import M10HpfTestConstants


class TestHighPassFilterNode:
    """T-CFG-01..02, T-NODE-01..10."""

    @staticmethod
    def c_Node(params: dict[str, Any] | None = None, fs: int = M10HpfTestConstants.FS) -> Any:
        """Build a HighPassFilterNode at fs with params applied (keys: cutoff, slope, qFactor)."""
        try:
            node = HighPassFilterNode(sample_rate=fs)
            for key, value in (params or {}).items():
                assert node.m_set_parameter(key, value).m_is_ok(), key
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_GainDb(node: Any, freq: float, fs: int = M10HpfTestConstants.FS) -> float:
        """Steady-state sine gain (dB) of the node at freq."""
        try:
            return HpfResponseProbe.s_MeasuredGainDb(
                node.m_process, freq, fs, M10HpfTestConstants.BLOCK
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Metrics(node: Any) -> dict:
        """Return the node's custom telemetry metrics dict."""
        try:
            return node.m_get_telemetry().m_to_dict()[TelemetryKeys.CUSTOM_METRICS]
        except Exception:
            raise
        finally:
            pass

    def test_t_cfg_01_slope_and_preset_enums(self) -> None:
        """T-CFG-01: HpfSlopeOrder parses UI strings (any case) and ints 1..4; rejects junk."""
        try:
            for order, text in zip(
                M10HpfTestConstants.ORDERS, M10HpfTestConstants.SLOPES, strict=True
            ):
                lower = HpfSlopeOrder.c_TryFromInput(text)
                upper = HpfSlopeOrder.c_TryFromInput(text.upper())
                number = HpfSlopeOrder.c_TryFromInput(order)
                assert lower is not None and lower.m_get_order_int() == order
                assert upper is not None and upper.m_get_order_int() == order
                assert number is not None and number.value == text
            for bad in (True, 0, 5, "36 dB/oct", None, 2.5):
                assert HpfSlopeOrder.c_TryFromInput(bad) is None
            assert {p.value for p in HpfPresetId} == set(M10HpfTestConstants.PRESETS)
            assert HpfPresetId.s_TryFromStr("nope") is None
        except Exception:
            raise
        finally:
            pass

    def test_t_cfg_02_validation_and_atomic_batch(self) -> None:
        """T-CFG-02: invalid cutoff/slope/qFactor rejected without state change; batch is atomic."""
        try:
            node = self.c_Node()
            for bad in (
                True,
                float("nan"),
                float("inf"),
                M10HpfTestConstants.MIN_CUTOFF_HZ - 1.0,
                M10HpfTestConstants.MAX_CUTOFF_HZ + 1.0,
                "85",
            ):
                assert node.m_set_parameter(HpfParamKeys.CUTOFF, bad).m_is_err()
            for bad in (M10HpfTestConstants.MIN_Q - 0.01, M10HpfTestConstants.MAX_Q + 0.01, False):
                assert node.m_set_parameter(HpfParamKeys.Q_FACTOR, bad).m_is_err()
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "36 dB/oct").m_is_err()
            assert node.m_set_parameter(HpfParamKeys.SLOPE, 4).m_is_ok()
            assert node.m_get_parameter(HpfParamKeys.SLOPE).m_get_data() == "24 dB/oct"
            res = node.m_apply_parameter_batch(
                {HpfParamKeys.CUTOFF: 120.0, HpfParamKeys.Q_FACTOR: 9.0}
            )
            assert res.m_is_err()
            assert (
                node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data()
                == M10HpfTestConstants.DEFAULT_CUTOFF_HZ
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_node_01_defaults_and_identity(self) -> None:
        """T-NODE-01: id 'hpf', implemented, defaults 85 Hz / 18 dB/oct / 0.707."""
        try:
            node = self.c_Node()
            assert node.m_get_node_id() == "hpf" and node.m_is_implemented()
            assert (
                node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data()
                == M10HpfTestConstants.DEFAULT_CUTOFF_HZ
            )
            assert (
                node.m_get_parameter(HpfParamKeys.SLOPE).m_get_data()
                == M10HpfTestConstants.DEFAULT_SLOPE
            )
            assert (
                node.m_get_parameter(HpfParamKeys.Q_FACTOR).m_get_data()
                == M10HpfTestConstants.DEFAULT_Q
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_node_02_steady_state_response_all_slopes(self) -> None:
        """T-NODE-02: -3.01 dB at fc, Butterworth values at fc/2, 0 dB at 10*fc for each slope."""
        try:
            fc = M10HpfTestConstants.DEFAULT_CUTOFF_HZ
            for slope, half_db in zip(
                M10HpfTestConstants.SLOPES, M10HpfTestConstants.HALF_FC_DB, strict=True
            ):
                node = self.c_Node(params={HpfParamKeys.CUTOFF: fc, HpfParamKeys.SLOPE: slope})
                assert (
                    abs(self.c_GainDb(node, fc) - M10HpfTestConstants.GAIN_AT_FC_DB)
                    < M10HpfTestConstants.STEADY_TOL_DB
                ), slope
                assert (
                    abs(self.c_GainDb(node, fc / 2.0) - half_db)
                    < M10HpfTestConstants.HALF_FC_TOL_DB
                ), slope
                assert abs(self.c_GainDb(node, fc * 10.0)) < M10HpfTestConstants.PASSBAND_TOL_DB, (
                    slope
                )
        except Exception:
            raise
        finally:
            pass

    def test_t_node_03_q_semantics_and_basic_lock(self) -> None:
        """T-NODE-03: Advanced Q=2 @24 dB/oct is +6.02 dB at fc; Basic locks Butterworth Q."""
        try:
            fc = M10HpfTestConstants.DEFAULT_CUTOFF_HZ
            node = self.c_Node(
                params={
                    HpfParamKeys.CUTOFF: fc,
                    HpfParamKeys.SLOPE: "24 dB/oct",
                    HpfParamKeys.Q_FACTOR: M10HpfTestConstants.MAX_Q,
                }
            )
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            assert (
                abs(self.c_GainDb(node, fc) - 20.0 * np.log10(M10HpfTestConstants.MAX_Q))
                < M10HpfTestConstants.STEADY_TOL_DB
            )
            assert abs(node.m_get_effective_q_factor() - M10HpfTestConstants.MAX_Q) < 1e-12
            node.m_set_config_mode(NodeConfigMode.BASIC)
            assert abs(node.m_get_effective_q_factor() - M10HpfTestConstants.BUTTERWORTH_Q) < 1e-12
            assert (
                abs(self.c_GainDb(node, fc) - M10HpfTestConstants.GAIN_AT_FC_DB)
                < M10HpfTestConstants.STEADY_TOL_DB
            )
            assert (
                node.m_get_parameter(HpfParamKeys.Q_FACTOR).m_get_data()
                == M10HpfTestConstants.MAX_Q
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_node_04_presets(self) -> None:
        """T-NODE-04: the node takes over every catalog preset."""
        try:
            for preset_id, (fc, slope) in M10HpfTestConstants.PRESETS.items():
                node = self.c_Node()
                assert node.m_apply_parameter_batch(HpfPresetCatalog.PRESETS[preset_id]).m_is_ok()
                assert node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data() == fc
                assert node.m_get_parameter(HpfParamKeys.SLOPE).m_get_data() == slope
        except Exception:
            raise
        finally:
            pass

    def test_t_node_05_long_run_stability_worst_case(self) -> None:
        """T-NODE-05: 20 Hz / 24 dB/oct / Q=2 over 1e6 samples stays finite; impulse tail decays."""
        try:
            node = self.c_Node(
                params={
                    HpfParamKeys.CUTOFF: M10HpfTestConstants.MIN_CUTOFF_HZ,
                    HpfParamKeys.SLOPE: "24 dB/oct",
                    HpfParamKeys.Q_FACTOR: M10HpfTestConstants.MAX_Q,
                }
            )
            node.m_set_config_mode(NodeConfigMode.ADVANCED)
            x = np.zeros(M10HpfTestConstants.LONG_RUN_SAMPLES, dtype=np.float32)
            x[0] = 1.0
            tail = 0.0
            for s in range(0, M10HpfTestConstants.LONG_RUN_SAMPLES, 4096):
                y = np.asarray(node.m_process(x[s : s + 4096]))
                assert np.all(np.isfinite(y))
                tail = float(np.max(np.abs(y)))
            assert tail < 1e-5
        except Exception:
            raise
        finally:
            pass

    def test_t_node_06_chunk_split_invariance(self) -> None:
        """T-NODE-06: static parameters give the same output for 512-sample and odd-sized chunks."""
        try:
            x = (
                np.random.default_rng(6)
                .standard_normal(M10HpfTestConstants.FS // 2)
                .astype(np.float32)
                * 0.3
            )
            a, b = self.c_Node(), self.c_Node()
            ya = np.concatenate(
                [
                    np.array(a.m_process(x[s : s + M10HpfTestConstants.BLOCK]))
                    for s in range(0, x.shape[0], M10HpfTestConstants.BLOCK)
                ]
            )
            yb = np.concatenate(
                [np.array(b.m_process(x[s : s + 333])) for s in range(0, x.shape[0], 333)]
            )
            assert np.allclose(ya, yb, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_t_node_07_clone_sync_and_reset(self) -> None:
        """T-NODE-07: clone and m_sync_from carry params; m_reset ends a fade and clears sound."""
        try:
            node = self.c_Node(params={HpfParamKeys.CUTOFF: 120.0, HpfParamKeys.SLOPE: "12 dB/oct"})
            clone = node.m_create_audition_clone()
            assert clone.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data() == 120.0
            other = self.c_Node()
            assert other.m_sync_from(node)
            assert other.m_get_parameter(HpfParamKeys.SLOPE).m_get_data() == "12 dB/oct"
            loud = np.ones(M10HpfTestConstants.BLOCK, dtype=np.float32)
            silence = np.zeros(M10HpfTestConstants.BLOCK, dtype=np.float32)
            node.m_process(loud)
            assert np.max(np.abs(node.m_process(silence))) > 0.01  # the filter rings on
            node.m_process(loud)
            assert node.m_set_parameter(HpfParamKeys.SLOPE, "24 dB/oct").m_is_ok()
            node.m_process(loud)
            assert self.c_Metrics(node)[HpfTelemetryKeys.IS_SLOPE_TRANSITIONING] is True
            assert node.m_reset()
            assert self.c_Metrics(node)[HpfTelemetryKeys.IS_SLOPE_TRANSITIONING] is False
            np.testing.assert_array_equal(node.m_process(silence), silence)
        except Exception:
            raise
        finally:
            pass

    def test_t_node_09_telemetry(self) -> None:
        """T-NODE-09: telemetry has target/smoothed cutoff, order, gain at fc, gain at fc/2."""
        try:
            node = self.c_Node()
            node.m_process(np.zeros(M10HpfTestConstants.BLOCK, dtype=np.float32))
            m = self.c_Metrics(node)
            assert m[HpfTelemetryKeys.CUTOFF_HZ] == M10HpfTestConstants.DEFAULT_CUTOFF_HZ
            assert (
                abs(m[HpfTelemetryKeys.SMOOTHED_CUTOFF_HZ] - M10HpfTestConstants.DEFAULT_CUTOFF_HZ)
                < 1e-6
            )
            assert (
                m[HpfTelemetryKeys.ORDER] == 3
                and m[HpfTelemetryKeys.SLOPE] == M10HpfTestConstants.DEFAULT_SLOPE
            )
            assert (
                abs(m[HpfTelemetryKeys.GAIN_AT_CUTOFF_DB] - M10HpfTestConstants.GAIN_AT_FC_DB)
                < 1e-3
            )
            assert (
                abs(m[HpfTelemetryKeys.ATTENUATION_HALF_FC_DB] - M10HpfTestConstants.HALF_FC_DB[2])
                < 0.01
            )
        except Exception:
            raise
        finally:
            pass

    def test_t_node_10_cold_start_has_no_ramp(self) -> None:
        """T-NODE-10: params set before the first block apply from sample 0 (no ramp)."""
        try:
            node = self.c_Node(
                params={
                    HpfParamKeys.CUTOFF: M10HpfTestConstants.MAX_CUTOFF_HZ,
                    HpfParamKeys.SLOPE: "24 dB/oct",
                }
            )
            x = (
                np.random.default_rng(10)
                .standard_normal(M10HpfTestConstants.BLOCK)
                .astype(np.float32)
            )
            y = np.asarray(node.m_process(x), dtype=np.float64)
            ref = signal.sosfilt(
                HighPassSosDesigner.s_BuildSosMatrix(
                    M10HpfTestConstants.MAX_CUTOFF_HZ,
                    4,
                    M10HpfTestConstants.BUTTERWORTH_Q,
                    M10HpfTestConstants.FS,
                ),
                x.astype(np.float64),
            )
            assert np.allclose(y, ref, atol=1e-6)
        except Exception:
            raise
        finally:
            pass
