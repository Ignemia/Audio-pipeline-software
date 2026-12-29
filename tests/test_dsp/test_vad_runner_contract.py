"""Liskov contract suite shared by every VadModelRunner backend (plan section 3)."""

from collections.abc import Callable

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_inference import ModelAssetLocator, OnnxSessionHost
from src.dsp_nodes.speech_gate import ResonantCnnRunner, SileroVadRunner, VadModelRunner
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from tests.support.blocking_vad_runner import BlockingVadRunner
from tests.support.fake_onnx_session_host import FakeOnnxSessionHost
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F

SCRIPTED = "scripted"
BLOCKING = "blocking"
RESONANT = "resonant_cnn"  # the real runner; its model is scripted


class TestVadRunnerContract:
    """Hop size, [0, 1] output, finiteness with extreme input and reset determinism."""

    @staticmethod
    def c_Make(backend: str, host: FakeOnnxSessionHost | None = None) -> VadModelRunner:
        """Return a real backend or one of the two test doubles."""
        try:
            if backend == RESONANT:
                resonant = ResonantCnnRunner(host or FakeOnnxSessionHost())
                assert resonant.m_load(__file__).m_is_ok()
                return resonant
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
        "backend", [K.BACKEND_HEURISTIC, K.BACKEND_SILERO, RESONANT, SCRIPTED, BLOCKING]
    )
    def test_contract(self, backend: str) -> None:
        """Every backend and test double honours the VadModelRunner contract."""
        try:
            host = FakeOnnxSessionHost()
            runner = self.c_Make(backend, host)
            assert isinstance(runner.m_get_backend_id(), VadBackendId)
            assert runner.m_is_ready() and runner.m_get_model_sample_rate() == K.MODEL_RATE
            hop = runner.m_get_hop_samples()
            assert hop in (K.HOP_SILERO, K.HOP_20MS)
            assert abs(runner.m_get_hop_ms() - 1000.0 * hop / K.MODEL_RATE) < 1e-6
            out = np.zeros(2, dtype=np.float32)
            rng = np.random.default_rng(3)
            impulse = np.zeros(hop * 20, np.float32)
            impulse[hop * 5] = 1.0
            fixtures = (
                np.zeros(hop * 20, np.float32),
                np.ones(hop * 20, np.float32),
                (0.2 * rng.standard_normal(hop * 20)).astype(np.float32),
                F.s_Speechlike(1.0)[: hop * 20],
                impulse,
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

    @pytest.mark.parametrize("backend", [K.BACKEND_HEURISTIC, K.BACKEND_SILERO, RESONANT])
    def test_damaged_samples_do_not_poison_the_detector(self, backend: str) -> None:
        """NaN and infinity from the microphone leave later probabilities usable.

        Through the worker, which is what feeds a runner: it replaces such samples.
        """
        try:
            host = FakeOnnxSessionHost()
            worker = VadInferenceWorker()
            assert worker.m_configure(K.RATE, self.c_Make(backend, host)).m_is_ok()
            signal = F.s_Speechlike(1.0, K.RATE)
            signal[: K.BLOCK] = np.nan
            signal[K.BLOCK * 3] = np.inf
            probs: list[float] = []
            decisions = np.zeros(K.BLOCK, dtype=np.float32)
            for start in range(0, signal.size - K.BLOCK + 1, K.BLOCK):
                worker.m_step_sync(signal[start : start + K.BLOCK], K.BLOCK)
                count = worker.m_drain_hops(decisions)
                probs.extend(float(value) for value in decisions[:count])
            assert len(probs) > 20
            assert all(0.0 <= value <= 1.0 for value in probs)
            assert all(np.isfinite(feeds["features"]).all() for feeds in host.m_feeds_seen)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("runner_class", [SileroVadRunner, ResonantCnnRunner])
    def test_a_damaged_model_state_is_not_carried_on(
        self, monkeypatch: pytest.MonkeyPatch, runner_class: type[VadModelRunner]
    ) -> None:
        """A NaN result is refused and the next hop starts from a clean state."""
        try:
            states: list[np.ndarray] = []

            def run(_host: OnnxSessionHost, feeds: dict[str, np.ndarray]) -> list[np.ndarray]:
                """One NaN in the state of the first hop; each state adds 1 to the one before."""
                state = next(feeds[name] for name in ("state", "state_in") if name in feeds)
                states.append(state.copy())
                following = state + 1.0
                if len(states) == 1:
                    following[..., 0] = np.nan
                return [np.array([[0.7, 0.2]], dtype=np.float32), following]

            runner = self.c_LoadedRunner(monkeypatch, runner_class, run)
            out = np.zeros(2, dtype=np.float32)
            hop = np.zeros(runner.m_get_hop_samples(), dtype=np.float32)
            assert runner.m_infer_into(hop, out) is False and np.isnan(out[0])
            assert runner.m_infer_into(hop, out) is True and abs(float(out[0]) - 0.7) < 1e-6
            assert runner.m_infer_into(hop, out) is True
            assert [float(state.max()) for state in states] == [0.0, 0.0, 1.0]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_LoadedRunner(
        monkeypatch: pytest.MonkeyPatch, runner_class: type[VadModelRunner], run: Callable
    ) -> VadModelRunner:
        """A real runner whose session is replaced by run; no model file is needed."""
        try:
            names: dict[type[VadModelRunner], tuple[str, ...]] = {
                SileroVadRunner: ("input", "state", "sr"),
                ResonantCnnRunner: ("features", "state_in"),
            }
            loaded = ServiceResult.s_Ok(True)
            host, locator = OnnxSessionHost, ModelAssetLocator
            monkeypatch.setattr(locator, "m_resolve", lambda *_args: ServiceResult.s_Ok(__file__))
            monkeypatch.setattr(host, "m_load", lambda *_args: loaded)
            monkeypatch.setattr(host, "m_get_input_names", lambda _host: names[runner_class])
            monkeypatch.setattr(host, "m_get_output_names", lambda _host: ("probs", "state_out"))
            monkeypatch.setattr(host, "m_get_input_shape", lambda *_args: (1, 8))
            monkeypatch.setattr(host, "m_run", run)
            runner = runner_class()
            assert runner.m_load(__file__).m_is_ok()
            return runner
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
