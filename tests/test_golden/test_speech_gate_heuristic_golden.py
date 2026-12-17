"""Heuristic-runner speech_gate output is bit-exact against the appended golden vector."""

import numpy as np

from tests.golden import GoldenConstants, GoldenVectorStore, GoldenVectorSuite


class TestSpeechGateHeuristicGolden:
    """T-13001D-07: SYNCHRONOUS heuristic render equals the stored array (append-only archive)."""

    def test_heuristic_runner_matches_golden_vectors(self) -> None:
        """The case is stored, finite, non-trivial and reproduced bit-exactly."""
        try:
            name = GoldenConstants.OUT_PREFIX + GoldenConstants.SPEECH_GATE_CASE
            stored = GoldenVectorStore.s_Load()
            assert name in stored
            fresh = GoldenVectorSuite.s_SpeechGateCases()[name]
            np.testing.assert_array_equal(fresh, stored[name])
            assert np.isfinite(stored[name]).all()
            assert float(np.abs(stored[name]).max()) > 0.0
            out = stored[name]
            assert float(np.abs(out[6000:12000]).max()) > 0.1
            assert float(np.abs(out[14000:18000]).max()) == 0.0
        except Exception:
            raise
        finally:
            pass
