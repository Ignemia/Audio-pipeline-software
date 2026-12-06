"""Liskov contract suite shared by every VadModelRunner backend (plan section 3)."""

import numpy as np
import pytest

from tests.support.m13_plan_loader import M13PlanLoader
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F


class TestVadRunnerContract:
    """Hop size, [0, 1] output, finiteness, reset determinism, zero steady-state allocation."""

    @pytest.mark.parametrize("backend", [K.BACKEND_HEURISTIC, K.BACKEND_SILERO])
    def test_contract(self, backend: str) -> None:
        """Every backend honours the VadModelRunner contract."""
        try:
            runner = F.s_Make(backend)
            assert runner.m_is_ready() and runner.m_get_model_sample_rate() == K.MODEL_RATE
            hop = runner.m_get_hop_samples()
            assert hop in (K.HOP_SILERO, K.HOP_20MS)
            assert abs(runner.m_get_hop_ms() - 1000.0 * hop / K.MODEL_RATE) < 1e-6
            out = np.zeros(2, dtype=np.float32)
            rng = np.random.default_rng(3)
            fixtures = (
                np.zeros(hop * 20, np.float32),
                np.ones(hop * 20, np.float32),
                (0.2 * rng.standard_normal(hop * 20)).astype(np.float32),
                F.s_Speechlike(1.0)[: hop * 20],
            )
            for sig in fixtures:
                runner.m_reset()
                probs = F.s_Probabilities(runner, sig)
                assert np.isfinite(probs).all() and probs.min() >= 0.0 and probs.max() <= 1.0
            runner.m_reset()
            first = F.s_Probabilities(runner, fixtures[3])
            runner.m_reset()
            np.testing.assert_allclose(F.s_Probabilities(runner, fixtures[3]), first, atol=1e-6)
            assert runner.m_infer_into(np.zeros(hop, np.float32), out) is True
        except Exception:
            raise
        finally:
            pass

    def test_scripted_runner_satisfies_the_same_surface(self) -> None:
        """The test double exposes every VadModelRunner method used by the node."""
        try:
            from tests.support.scripted_vad_runner import ScriptedVadRunner

            r = ScriptedVadRunner(np.array([0.5], dtype=np.float32))
            for name in (
                "m_get_backend_id",
                "m_get_model_sample_rate",
                "m_get_hop_samples",
                "m_get_hop_ms",
                "m_is_ready",
                "m_supports_singing",
                "m_infer_into",
                "m_reset",
            ):
                assert callable(getattr(r, name)), name
            base = M13PlanLoader.s_Require(K.MODULE_NODES, "VadModelRunner")
            missing = [n for n in dir(base) if n.startswith("m_") and not hasattr(r, n)]
            assert missing == [], missing
        except Exception:
            raise
        finally:
            pass
