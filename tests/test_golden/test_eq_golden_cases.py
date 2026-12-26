"""The equalizer renders are stored golden vectors (append-only regression guard)."""

import numpy as np

from tests.golden import GoldenConstants, GoldenVectorStore, GoldenVectorSuite


class TestEqGoldenCases:
    """Flat, preset, removal and arc-curve renders of the eq node."""

    def test_equalizer_cases_match_the_stored_vectors(self) -> None:
        """Each case is stored, finite, audible and reproduced within tolerance."""
        try:
            stored = GoldenVectorStore.s_Load()
            fresh = GoldenVectorSuite.s_EqCases()
            outputs = [n for n in fresh if n.startswith(GoldenConstants.OUT_PREFIX)]
            assert len(outputs) == len(GoldenConstants.EQ_CASES)
            for name in outputs:
                assert name in stored, name
                assert np.isfinite(stored[name]).all(), name
                assert float(np.abs(stored[name]).max()) > 0.0, name
                np.testing.assert_allclose(
                    fresh[name], stored[name], rtol=1e-5, atol=1e-6, err_msg=name
                )
            flat = stored[GoldenConstants.OUT_PREFIX + "node_eq_flat"]
            removal = stored[GoldenConstants.OUT_PREFIX + "node_eq_removal"]
            assert not np.array_equal(flat, removal)
        except Exception:
            raise
        finally:
            pass
