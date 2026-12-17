"""ResonantVadCnn architecture facts (skipped when torch is absent, T-13002-05)."""

import pytest

from src.dsp_core import ServiceResult
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.vad_training_constants import VadTrainingConstants as K

torch = pytest.importorskip("torch")


class TestResonantVadCnnSize:
    """Budget, receptive field and streaming == sequence equivalence."""

    def test_parameter_budget(self) -> None:
        """The default architecture stays within 100 K parameters with a 61-frame field."""
        try:
            model = ResonantVadCnn(TorchModuleHost())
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
            model = ResonantVadCnn(TorchModuleHost())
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

    def test_build_without_torch_is_an_error_result(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A host that cannot import torch makes m_build an ERROR (never an exception)."""
        try:
            host = TorchModuleHost()
            monkeypatch.setattr(host, "m_is_available", lambda _name: False)
            monkeypatch.setattr(host, "m_get_module", lambda _name: ServiceResult.s_Err("no torch"))
            assert ResonantVadCnn(host).m_build().m_is_err()
        except Exception:
            raise
        finally:
            pass
