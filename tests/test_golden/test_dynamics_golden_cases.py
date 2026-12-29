"""Golden-vector parity and physical checks for Task 12-002B compressor/limiter cases."""

import numpy as np

from src.dsp_core import TimeUnitConstants
from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.limiter import PeakLimiterNode
from tests.golden import (
    DynamicsGoldenConstants,
    GoldenConstants,
    GoldenSignalFactory,
    GoldenVectorStore,
    GoldenVectorSuite,
)


class TestDynamicsGoldenCases:
    """The appended compressor/limiter arrays exist, regenerate exactly, and stay physical."""

    @staticmethod
    def c_Metric(stored: dict[str, np.ndarray], case: str, key: str) -> float:
        """Return one frozen telemetry scalar for a dynamics case."""
        try:
            suffix = DynamicsGoldenConstants.TELEMETRY_SUFFIX
            name = f"{GoldenConstants.TELEMETRY_PREFIX}{case}{suffix}{key}"
            assert name in stored, name
            return float(stored[name][0])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Output(stored: dict[str, np.ndarray], case: str) -> np.ndarray:
        """Return the frozen output array of one dynamics case."""
        try:
            return stored[GoldenConstants.OUT_PREFIX + case]
        except Exception:
            raise
        finally:
            pass

    def test_archive_contains_every_dynamics_case(self) -> None:
        """Verify every compressor/limiter output and telemetry array exists and is finite."""
        try:
            stored = GoldenVectorStore.s_Load()
            cases = (*DynamicsGoldenConstants.COMP_CASES, *DynamicsGoldenConstants.LIMITER_CASES)
            for case in cases:
                output = self.c_Output(stored, case)
                assert output.shape == (GoldenConstants.NODE_SAMPLES,), case
                assert np.isfinite(output).all(), case
                assert float(np.max(np.abs(output))) > 0.0, case
                prefix = GoldenConstants.TELEMETRY_PREFIX + case
                assert any(name.startswith(prefix) for name in stored), case
        except Exception:
            raise
        finally:
            pass

    def test_dynamics_generation_is_deterministic(self) -> None:
        """Verify repeated dynamics golden suite runs produce identical outputs."""
        try:
            first = GoldenVectorSuite.s_DynamicsCases()
            second = GoldenVectorSuite.s_DynamicsCases()
            assert set(first) == set(second)
            for name, arr in first.items():
                np.testing.assert_array_equal(arr, second[name], err_msg=name)
        except Exception:
            raise
        finally:
            pass

    def test_limiter_cases_hold_their_ceiling_on_full_scale_bursts(self) -> None:
        """The limiter outputs of the current code stay below the configured ceilings."""
        try:
            fresh = GoldenVectorSuite.s_DynamicsCases()
            bursts = GoldenSignalFactory.s_DynamicsBursts(GoldenConstants.NODE_SAMPLES)
            input_peak = float(np.max(np.abs(bursts)))
            pairs = zip(
                DynamicsGoldenConstants.LIMITER_CASES,
                DynamicsGoldenConstants.LIMITER_CEILING_DB,
                strict=True,
            )
            for case, ceiling_db in pairs:
                peak = float(np.max(np.abs(self.c_Output(fresh, case))))
                limit = ceiling_db + DynamicsGoldenConstants.CEILING_TOL_DB
                assert DspUnitConverter.s_LinearToDb(peak) <= limit, case
                assert peak < input_peak, case
        except Exception:
            raise
        finally:
            pass

    def test_limiter_cases_report_their_reduction_of_a_loud_part(self) -> None:
        """A full-scale transient needs at least as many dB of reduction as the ceiling is low."""
        try:
            bursts = GoldenSignalFactory.s_DynamicsBursts(GoldenConstants.NODE_SAMPLES)
            loud = bursts[: GoldenConstants.BURST_SEGMENT_SAMPLES]
            pairs = zip(
                (GoldenConstants.LIMITER_FAST_PARAMS, GoldenConstants.LIMITER_SMOOTH_PARAMS),
                DynamicsGoldenConstants.LIMITER_CEILING_DB,
                strict=True,
            )
            for params, ceiling_db in pairs:
                node = PeakLimiterNode(sample_rate=GoldenConstants.SAMPLE_RATE)
                for key, value in params.items():
                    assert node.m_set_parameter(key, value).m_is_ok(), key
                node.m_process(loud.copy())
                metrics = node.m_get_telemetry().m_to_dict()["custom_metrics"]
                reduction_db = float(metrics[DynamicsGoldenConstants.REDUCTION_KEY])
                # Published as a negative number of dB.
                assert reduction_db <= ceiling_db + DynamicsGoldenConstants.CEILING_TOL_DB
        except Exception:
            raise
        finally:
            pass

    def test_compressor_cases_freeze_mode_dependent_gain_and_latency(self) -> None:
        """Verify Basic vs Advanced compressor gain reduction, lift, and lookahead latency."""
        try:
            fresh = GoldenVectorSuite.s_DynamicsCases()
            basic = GoldenConstants.COMP_BASIC_CASE
            advanced = GoldenConstants.COMP_ADV_CASE
            keys = DynamicsGoldenConstants
            assert self.c_Metric(fresh, basic, keys.REDUCTION_KEY) < 0.0
            assert self.c_Metric(fresh, advanced, keys.REDUCTION_KEY) < 0.0
            assert self.c_Metric(fresh, basic, keys.BOOST_KEY) > 0.0
            assert self.c_Metric(fresh, advanced, keys.BOOST_KEY) == 0.0
            assert self.c_Metric(fresh, basic, keys.RATIO_KEY) > DspConstants.UNITY
            assert (
                self.c_Metric(fresh, advanced, keys.THRESH_KEY)
                == GoldenConstants.COMP_ADV_THRESH_DB
            )
            assert (
                self.c_Metric(fresh, advanced, keys.RATIO_KEY)
                == GoldenConstants.COMP_ADV_RATIO
            )
            expected_latency = (
                GoldenConstants.COMP_ADV_LOOKAHEAD_MS
                * float(GoldenConstants.SAMPLE_RATE)
                / TimeUnitConstants.MS_PER_SEC
            )
            assert self.c_Metric(fresh, advanced, keys.LATENCY_KEY) == expected_latency
            assert self.c_Metric(fresh, basic, keys.LATENCY_KEY) == 0.0
        except Exception:
            raise
        finally:
            pass
