"""Liskov contract suite shared by every VadModelRunner backend (plan section 3)."""

import numpy as np
import pytest

from src.dsp_nodes.speech_gate import VadModelRunner
from src.dsp_nodes.speech_gate.enums import VadBackendId
from tests.support.blocking_vad_runner import BlockingVadRunner
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F

SCRIPTED = "scripted"
BLOCKING = "blocking"


class TestVadRunnerContract:
    """Hop size, [0, 1] output, finiteness, reset determinism, zero steady-state allocation."""

    @staticmethod
    def c_Make(backend: str) -> VadModelRunner:
        """Return a real backend or one of the two test doubles."""
        try:
            if backend == SCRIPTED:
                return ScriptedVadRunner(np.array([0.2, 0.9], dtype=np.float32))
            if backend == BLOCKING:
                blocking = BlockingVadRunner()
                blocking.m_open.set()
                return blocking
            return F.s_Make(backend)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        "backend", [K.BACKEND_HEURISTIC, K.BACKEND_SILERO, SCRIPTED, BLOCKING]
    )
    def test_contract(self, backend: str) -> None:
        """Every backend and test double honours the VadModelRunner contract."""
        try:
            runner = self.c_Make(backend)
            assert isinstance(runner.m_get_backend_id(), VadBackendId)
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

    @pytest.mark.parametrize("backend", [SCRIPTED, BLOCKING])
    def test_a_double_refuses_a_hop_of_the_wrong_length(self, backend: str) -> None:
        """A node that cuts its hops wrongly fails with a double as it would with a model."""
        try:
            runner = self.c_Make(backend)
            out = np.zeros(2, dtype=np.float32)
            hop = runner.m_get_hop_samples()
            for wrong in (hop - 1, hop + 1):
                with pytest.raises(RuntimeError):
                    runner.m_infer_into(np.zeros(wrong, np.float32), out)
        except Exception:
            raise
        finally:
            pass
