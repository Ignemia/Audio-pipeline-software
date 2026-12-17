"""TeacherLabeler: hysteresis decisions mapped onto the 20 ms training grid."""

import numpy as np
import pytest

from src.dsp_core import ServiceResult
from src.dsp_nodes.speech_gate import VadRunnerFactory
from tests.support.scripted_vad_runner import ScriptedVadRunner
from tools.vad_training.teacher_labeler import TeacherLabeler


class TestTeacherLabeler:
    """Scripted teacher probabilities become frame labels with on/off thresholds."""

    def test_hysteresis_and_grid_mapping(self) -> None:
        """0.6 opens (>= 0.5), 0.4 stays open (> 0.35), 0.2 closes; frames follow the hops."""
        try:
            probs = np.array([0.1, 0.6, 0.4, 0.4, 0.2, 0.1], dtype=np.float32)
            runner = ScriptedVadRunner(probs, hop_samples=320)
            res = TeacherLabeler(runner).m_label(np.zeros(6 * 320, dtype=np.float32))
            labels = res.m_get_data()
            assert res.m_is_ok() and labels is not None
            assert labels.tolist() == [0.0, 1.0, 1.0, 1.0, 0.0, 0.0]
        except Exception:
            raise
        finally:
            pass

    def test_missing_teacher_model_is_an_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Without a runner and without Silero the labeler reports ERROR instead of raising."""
        try:
            monkeypatch.setattr(
                VadRunnerFactory, "s_Create", staticmethod(lambda *_a: ServiceResult.s_Err("no"))
            )
            assert TeacherLabeler().m_label(np.zeros(3200, dtype=np.float32)).m_is_err()
        except Exception:
            raise
        finally:
            pass
