"""Golden-vector parity: current implementations must reproduce the S0 baseline (refactor safety
net), plus the appended Task 12-002B compressor and peak limiter cases.
"""

import numpy as np

from src.dsp_math import DspConstants, DspUnitConverter
from src.dsp_nodes.compressor import CompressorTelemetryKeys
from tests.golden.golden_vectors import (
    GoldenConstants,
    GoldenSignalFactory,
    GoldenVectorStore,
    GoldenVectorSuite,
)


class DynamicsGoldenConstants:
    """Case names, ceilings, and tolerances for the appended dynamics arrays."""

    COMP_CASES: tuple = (GoldenConstants.COMP_BASIC_CASE, GoldenConstants.COMP_ADV_CASE)
    LIMITER_CASES: tuple = (
        GoldenConstants.LIMITER_FAST_CASE,
        GoldenConstants.LIMITER_SMOOTH_CASE,
    )
    LIMITER_CEILING_DB: tuple = (
        GoldenConstants.LIMITER_FAST_CEILING_DB,
        GoldenConstants.LIMITER_SMOOTH_CEILING_DB,
    )
    TELEMETRY_SUFFIX: str = "__"
    CEILING_TOL_DB: float = 0.05
    REDUCTION_KEY: str = CompressorTelemetryKeys.GAIN_REDUCTION_DB
    BOOST_KEY: str = CompressorTelemetryKeys.WHISPER_BOOST_DB
    THRESH_KEY: str = CompressorTelemetryKeys.EFFECTIVE_THRESH_DB
    RATIO_KEY: str = CompressorTelemetryKeys.EFFECTIVE_RATIO
    LATENCY_KEY: str = CompressorTelemetryKeys.LATENCY_SAMPLES


class TestGoldenVectorParity:
    """Every primitive and implemented node reproduces its frozen output within the plan tolerance
    rule.
    """

    @classmethod
    def _tol_for(cls, name: str) -> tuple:
        """Return (rel_tol, abs_tol) for a case name."""
        if name.startswith(GoldenConstants.TELEMETRY_PREFIX):
            return GoldenConstants.TELEMETRY_TOL, GoldenConstants.TELEMETRY_TOL
        return GoldenConstants.REL_TOL, GoldenConstants.ABS_TOL

    def test_archive_exists_and_is_non_empty(self) -> None:
        stored = GoldenVectorStore.load()
        assert len(stored) >= 30
        assert all(np.isfinite(v).all() for v in stored.values())

    def test_all_cases_match_baseline(self) -> None:
        stored = GoldenVectorStore.load()
        fresh = GoldenVectorSuite.all_cases()
        assert set(fresh) == set(stored)
        for name, expected in stored.items():
            actual = fresh[name]
            assert actual.shape == expected.shape, name
            rel, absolute = self._tol_for(name)
            np.testing.assert_allclose(actual, expected, rtol=rel, atol=absolute, err_msg=name)

    def test_generation_is_deterministic(self) -> None:
        first = GoldenVectorSuite.primitive_cases()
        second = GoldenVectorSuite.primitive_cases()
        for name, arr in first.items():
            np.testing.assert_array_equal(arr, second[name], err_msg=name)


class TestDynamicsGoldenCases:
    """The appended compressor/limiter arrays exist, regenerate exactly, and stay physical."""

    @classmethod
    def _metric(cls, stored: dict, case: str, key: str) -> float:
        """Return one frozen telemetry scalar for a dynamics case."""
        suffix = DynamicsGoldenConstants.TELEMETRY_SUFFIX
        name = f"{GoldenConstants.TELEMETRY_PREFIX}{case}{suffix}{key}"
        assert name in stored, name
        return float(stored[name][0])

    @classmethod
    def _output(cls, stored: dict, case: str) -> np.ndarray:
        """Return the frozen output array of one dynamics case."""
        return stored[GoldenConstants.OUT_PREFIX + case]

    def test_archive_contains_every_dynamics_case(self) -> None:
        stored = GoldenVectorStore.load()
        cases = (*DynamicsGoldenConstants.COMP_CASES, *DynamicsGoldenConstants.LIMITER_CASES)
        for case in cases:
            output = self._output(stored, case)
            assert output.shape == (GoldenConstants.NODE_SAMPLES,), case
            assert np.isfinite(output).all(), case
            assert float(np.max(np.abs(output))) > 0.0, case
            prefix = GoldenConstants.TELEMETRY_PREFIX + case
            assert any(name.startswith(prefix) for name in stored), case

    def test_dynamics_generation_is_deterministic(self) -> None:
        first = GoldenVectorSuite.dynamics_cases()
        second = GoldenVectorSuite.dynamics_cases()
        assert set(first) == set(second)
        for name, arr in first.items():
            np.testing.assert_array_equal(arr, second[name], err_msg=name)

    def test_limiter_cases_hold_their_ceiling_on_full_scale_bursts(self) -> None:
        stored = GoldenVectorStore.load()
        bursts = GoldenSignalFactory.dynamics_bursts(GoldenConstants.NODE_SAMPLES)
        input_peak = float(np.max(np.abs(bursts)))
        pairs = zip(
            DynamicsGoldenConstants.LIMITER_CASES,
            DynamicsGoldenConstants.LIMITER_CEILING_DB,
            strict=True,
        )
        for case, ceiling_db in pairs:
            peak = float(np.max(np.abs(self._output(stored, case))))
            limit = ceiling_db + DynamicsGoldenConstants.CEILING_TOL_DB
            assert DspUnitConverter.linear_to_db(peak) <= limit, case
            assert peak < input_peak, case
            assert self._metric(stored, case, DynamicsGoldenConstants.REDUCTION_KEY) <= 0.0

    def test_compressor_cases_freeze_mode_dependent_gain_and_latency(self) -> None:
        stored = GoldenVectorStore.load()
        basic = GoldenConstants.COMP_BASIC_CASE
        advanced = GoldenConstants.COMP_ADV_CASE
        keys = DynamicsGoldenConstants
        assert self._metric(stored, basic, keys.REDUCTION_KEY) < 0.0
        assert self._metric(stored, advanced, keys.REDUCTION_KEY) < 0.0
        # Upward lift only exists in the decoupled Basic-mode profile.
        assert self._metric(stored, basic, keys.BOOST_KEY) > 0.0
        assert self._metric(stored, advanced, keys.BOOST_KEY) == 0.0
        assert self._metric(stored, basic, keys.RATIO_KEY) > DspConstants.UNITY
        assert self._metric(stored, advanced, keys.THRESH_KEY) == GoldenConstants.COMP_ADV_THRESH_DB
        assert self._metric(stored, advanced, keys.RATIO_KEY) == GoldenConstants.COMP_ADV_RATIO
        expected_latency = (
            GoldenConstants.COMP_ADV_LOOKAHEAD_MS
            * float(GoldenConstants.SAMPLE_RATE)
            / DspConstants.MS_PER_SEC
        )
        assert self._metric(stored, advanced, keys.LATENCY_KEY) == expected_latency
        assert self._metric(stored, basic, keys.LATENCY_KEY) == 0.0
