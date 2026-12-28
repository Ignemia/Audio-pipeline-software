"""Training and dev scenes on the training device, standardised for the network."""

from typing import Any

import numpy as np

from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer.utils import Formant_Band_Targets
from tools.vad_training.torch_module_host import TorchModuleHost


class FormantTensorData:
    """Each split is (features, labels, band targets); the scale comes from the training scenes."""

    def __init__(
        self, store: FormantFeatureStore, torch: Any, device: str = "", near: bool = True,
        most: float = float("inf"),
    ) -> None:
        """Read both splits and move them to device, by default the graphics card if any.

        near=False leaves the training scenes in the computer's memory: that saves about a
        gigabyte of the card for every run, and picking a few scenes there takes no time. The
        same happens when they are larger than most bytes. m_take serves both cases.
        """
        try:
            self.m_device: str = TorchModuleHost.s_Device(torch, device)
            self.m_scale: tuple[np.ndarray, np.ndarray] = (np.zeros(0), np.ones(0))
            self.__m_splits: dict[str, tuple[Any, Any, Any]] = {}
            for split in ("train", "dev"):
                loaded = store.m_get(split)
                data = loaded.m_get_data()
                if loaded.m_is_err() or data is None:
                    raise RuntimeError(loaded.m_get_message())
                features, labels, bands = data
                if split == "train":
                    flat = features.reshape(-1, features.shape[-1])
                    self.m_scale = (flat.mean(axis=0), flat.std(axis=0) + 1e-3)
                mean, std = self.m_scale
                # half precision for the many training scenes: several runs share one card
                small = split == "train" and self.m_device == "cuda"
                standard = ((features - mean) / std).astype(np.float16 if small else np.float32)
                targets = Formant_Band_Targets(bands).astype(np.float32)
                arrays = (standard, labels, targets)
                fits = near and standard.nbytes <= most
                place = self.m_device if fits or split != "train" else "cpu"
                first, second, third = (torch.from_numpy(array).to(place) for array in arrays)
                self.__m_splits[split] = (first, second, third)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize FormantTensorData: {exc}") from exc
        finally:
            pass

    def m_get(self, split: str) -> tuple[Any, Any, Any]:
        """Return one split."""
        try:
            return self.__m_splits[split]
        except KeyError as exc:
            raise ValueError(f"there are no '{split}' scenes") from exc
        finally:
            pass

    def m_take(self, split: str, pick: Any) -> tuple[Any, Any, Any]:
        """Return the picked scenes on the device, their features in full precision."""
        try:
            features, labels, targets = (part[pick].to(self.m_device) for part in self.m_get(split))
            return features.float(), labels, targets
        except (IndexError, RuntimeError) as exc:
            raise ValueError(f"these '{split}' scenes cannot be taken: {exc}") from exc
        finally:
            pass
