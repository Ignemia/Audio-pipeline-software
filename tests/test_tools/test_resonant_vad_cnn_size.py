"""ResonantVadCnn architecture facts (skipped when torch is absent, T-13002-05)."""

import pytest

from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.vad_training_constants import VadTrainingConstants as K

torch = pytest.importorskip("torch")


class TestResonantVadCnnSize:
    """Budget, receptive field and streaming == sequence equivalence."""

    def test_parameter_budget(self) -> None:
        """The default architecture stays within 100 K parameters with a 61-frame field."""
        try:
            model = ResonantVadCnn(OptionalModuleHost())
            assert model.m_build().m_is_ok()
            assert 0 < model.m_count_parameters() <= K.PARAMETER_BUDGET
            assert model.m_get_receptive_field() == 61
            assert model.m_get_state_size() == 64 * 4 * (1 + 2 + 4 + 8)
        except Exception:
            raise
        finally:
            pass

    def test_streaming_step_equals_sequence_forward(self) -> None:
        """Frame-by-frame inference with carried caches reproduces the full-sequence output."""
        try:
            model = ResonantVadCnn(OptionalModuleHost())
            assert model.m_build().m_is_ok()
            model.m_get_container().eval()
            x = torch.randn(1, K.N_MELS, 40)
            with torch.no_grad():
                full = torch.sigmoid(model.m_forward(x))
                state = torch.zeros(1, model.m_get_state_size())
                steps = []
                for t in range(40):
                    probs, state = model.m_forward_step(x[:, :, t], state)
                    steps.append(probs)
            assert float((full - torch.stack(steps, dim=2)).abs().max()) < 1e-5
        except Exception:
            raise
        finally:
            pass
