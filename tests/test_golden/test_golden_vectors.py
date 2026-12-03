"""Golden-vector parity: current implementations must reproduce the S0 baseline (refactor safety
net).
"""

import numpy as np

from tests.golden.golden_vectors import GoldenConstants, GoldenVectorStore, GoldenVectorSuite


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
