"""Training scenes too large for their share of the card stay in the computer's memory."""

from pathlib import Path

import pytest

from tests.test_tools import test_formant_gradient_trainer as gradient
from tools.vad_training.formant_tensor_data import FormantTensorData

torch = pytest.importorskip("torch")


class TestFormantTensorData:
    """The "meta" device stands in for the card: it takes tensors and holds no values."""

    def test_small_scenes_go_to_the_device(self, tmp_path: Path) -> None:
        """Without a limit everything is there."""
        try:
            store = gradient.TestFormantGradientTrainer.c_Cache(tmp_path)
            data = FormantTensorData(store, torch, "meta")
            assert data.m_get("train")[0].device.type == "meta"
            assert data.m_get("dev")[0].device.type == "meta"
        except Exception:
            raise
        finally:
            pass

    def test_large_scenes_stay_behind_and_are_taken_over(self, tmp_path: Path) -> None:
        """Only the training scenes wait; a batch of them comes to the device."""
        try:
            store = gradient.TestFormantGradientTrainer.c_Cache(tmp_path)
            data = FormantTensorData(store, torch, "meta", most=1.0)
            assert {part.device.type for part in data.m_get("train")} == {"cpu"}
            assert data.m_get("dev")[0].device.type == "meta"
            heard, known, targets = data.m_take("train", torch.arange(3))
            assert {heard.device.type, known.device.type, targets.device.type} == {"meta"}
            assert heard.shape[:2] == (3, 120) and heard.dtype == torch.float32
        except Exception:
            raise
        finally:
            pass

    def test_taken_values_are_the_picked_scenes(self, tmp_path: Path) -> None:
        """On the processor the values can be compared."""
        try:
            data = FormantTensorData(
                gradient.TestFormantGradientTrainer.c_Cache(tmp_path), torch, "cpu", most=1.0
            )
            features = data.m_get("train")[0]
            assert torch.equal(data.m_take("train", torch.tensor([2, 0]))[0], features[[2, 0]])
            assert data.m_take("train", slice(4))[1].shape == (4, 120)
            with pytest.raises(ValueError):
                data.m_take("train", torch.tensor([99]))
        except Exception:
            raise
        finally:
            pass
