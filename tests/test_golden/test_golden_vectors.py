"""Golden-vector parity: current implementations must reproduce the S0 baseline."""

import numpy as np

from tests.golden import GoldenConstants, GoldenVectorStore, GoldenVectorSuite


class TestGoldenVectorParity:
    """Every primitive and implemented node reproduces its frozen output within tolerance."""

    @staticmethod
    def c_TolFor(name: str) -> tuple[float, float]:
        """Return (rel_tol, abs_tol) for a case name."""
        try:
            if name.startswith(GoldenConstants.TELEMETRY_PREFIX):
                return GoldenConstants.TELEMETRY_TOL, GoldenConstants.TELEMETRY_TOL
            return GoldenConstants.REL_TOL, GoldenConstants.ABS_TOL
        except Exception:
            return GoldenConstants.REL_TOL, GoldenConstants.ABS_TOL
        finally:
            pass

    def test_archive_exists_and_is_non_empty(self) -> None:
        """Verify committed golden vector archive loads cleanly and contains finite arrays."""
        try:
            stored = GoldenVectorStore.s_Load()
            assert len(stored) >= 30
            assert all(np.isfinite(v).all() for v in stored.values())
        except Exception:
            raise
        finally:
            pass

    def test_all_cases_match_baseline(self) -> None:
        """Verify current implementations reproduce frozen outputs within tolerance."""
        try:
            stored = GoldenVectorStore.s_Load()
            fresh = GoldenVectorSuite.s_AllCases()
            assert set(fresh) == set(stored)
            for name, expected in stored.items():
                actual = fresh[name]
                assert actual.shape == expected.shape, name
                rel, absolute = self.c_TolFor(name)
                np.testing.assert_allclose(
                    actual, expected, rtol=rel, atol=absolute, err_msg=name
                )
        except Exception:
            raise
        finally:
            pass

    def test_generation_is_deterministic(self) -> None:
        """Verify repeated runs of primitive golden suite produce bit-identical arrays."""
        try:
            first = GoldenVectorSuite.s_PrimitiveCases()
            second = GoldenVectorSuite.s_PrimitiveCases()
            for name, arr in first.items():
                np.testing.assert_array_equal(arr, second[name], err_msg=name)
        except Exception:
            raise
        finally:
            pass
