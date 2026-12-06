"""HeuristicVadRunner: model-free fallback must separate speech-like bursts from noise/clicks."""

import numpy as np

from tests.support.speech_gate_test_constants import SpeechGateTestConstants as K
from tests.support.vad_runner_fixtures import VadRunnerFixtures as F


class TestHeuristicVadRunner:
    """ROC area >= 0.9 on synthetic fixtures; works with no model file."""

    def test_separates_harmonic_bursts_from_noise_and_clicks(self) -> None:
        """AUC >= 0.9 between speech-like hops and noise+click hops (dossier: heuristic."""
        try:
            runner = F.s_Make(K.BACKEND_HEURISTIC)
            speech = F.s_Probabilities(runner, F.s_Speechlike(4.0))
            runner.m_reset()
            noise = F.s_Probabilities(runner, F.s_NoiseAndClicks(4.0))
            skip = 10
            assert F.s_Auc(speech[skip:], noise[skip:]) >= 0.9
            assert float(np.mean(noise[skip:])) < 0.3
        except Exception:
            raise
        finally:
            pass

    def test_works_without_any_model_file_or_onnxruntime(self) -> None:
        """The heuristic backend is created with an empty model path and reports ready."""
        try:
            runner = F.s_Make(K.BACKEND_HEURISTIC, "")
            assert runner.m_is_ready() and runner.m_get_hop_samples() == K.HOP_20MS
        except Exception:
            raise
        finally:
            pass
