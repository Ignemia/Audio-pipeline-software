"""Training loop of the ResonantVAD-CNN: BCE (optional focal), AdamW, best-validation checkpoint."""

from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class VadTrainer:
    """Speaker-disjoint train/val loop; items that fail to load are skipped, never fatal."""

    def __init__(
        self,
        host: TorchModuleHost,
        model: ResonantVadCnn,
        train_set: VadDataset,
        val_set: VadDataset,
        out_dir: Path,
        learning_rate: float = K.DEFAULT_LEARNING_RATE,
        batch_size: int = K.DEFAULT_BATCH_SIZE,
        focal_gamma: float = 0.0,
        device: str = "cpu",
        seed: int = 20261217,
    ) -> None:
        """Bind the model, the datasets and the hyper-parameters."""
        try:
            self.__m_host: TorchModuleHost = host
            self.__m_model: ResonantVadCnn = model
            self.__m_train: VadDataset = train_set
            self.__m_val: VadDataset = val_set
            self.__m_out: Path = Path(out_dir)
            self.__m_lr: float = learning_rate
            self.__m_batch: int = max(1, batch_size)
            self.__m_gamma: float = focal_gamma
            self.__m_device: str = device
            self.__m_seed: int = seed
            self.m_history: list[dict[str, float]] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize VadTrainer") from exc
        finally:
            pass

    def m_train(self, epochs: int) -> ServiceResult[str]:
        """Train, validate each epoch and return the path of the best checkpoint."""
        try:
            torch = self.__m_host.m_require("torch")
            if torch is None:
                return ServiceResult.s_Err("torch is not installed", StatusCode.ERROR)
            if self.__m_train.m_size() == 0:
                return ServiceResult.s_Err("training split is empty", StatusCode.ERROR)
            torch.manual_seed(self.__m_seed)
            container = self.__m_model.m_get_container().to(self.__m_device)
            optimizer = torch.optim.AdamW(container.parameters(), lr=self.__m_lr)
            rng = np.random.default_rng(self.__m_seed)
            self.__m_out.mkdir(parents=True, exist_ok=True)
            best = float("inf")
            path = self.__m_out / "ckpt_best.pt"
            for epoch in range(max(1, epochs)):
                container.train()
                order = rng.permutation(self.__m_train.m_size())
                losses = []
                for start in range(0, order.shape[0], self.__m_batch):
                    batch = self.__m_batch_of(self.__m_train, order[start : start + self.__m_batch])
                    if batch is None:
                        continue
                    optimizer.zero_grad()
                    loss = self.__m_loss(self.__m_model.m_forward(batch[0], True), batch[1])
                    loss.backward()
                    optimizer.step()
                    losses.append(float(loss.item()))
                val = self.m_validate()
                train_loss = float(np.mean(losses)) if losses else float("nan")
                self.m_history.append({"epoch": float(epoch), "train": train_loss, "val": val})
                if val <= best or epoch == 0:
                    best = val
                    torch.save(
                        {
                            "state_dict": container.state_dict(),
                            "config": self.__m_model.m_get_config(),
                            "val_loss": val,
                        },
                        path,
                    )
            return ServiceResult.s_Ok(str(path), f"best validation loss {best:.4f}")
        except Exception as exc:
            return ServiceResult.s_Err(f"Training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_validate(self) -> float:
        """Mean loss over the validation split (NaN when it is empty)."""
        try:
            torch = self.__m_host.m_require("torch")
            container = self.__m_model.m_get_container()
            container.eval()
            losses = []
            with torch.no_grad():
                for start in range(0, self.__m_val.m_size(), self.__m_batch):
                    idx = np.arange(start, min(start + self.__m_batch, self.__m_val.m_size()))
                    batch = self.__m_batch_of(self.__m_val, idx)
                    if batch is not None:
                        logits = self.__m_model.m_forward(batch[0], False)
                        losses.append(float(self.__m_loss(logits, batch[1]).item()))
            return float(np.mean(losses)) if losses else float("nan")
        except Exception:
            return float("nan")
        finally:
            pass

    def __m_batch_of(self, dataset: VadDataset, indices: Any) -> tuple[Any, Any] | None:
        """Stack items into features [B, 64, T] and labels [B, 2, T] tensors (None when empty)."""
        try:
            torch = self.__m_host.m_require("torch")
            feats, labels = [], []
            for i in indices:
                res = dataset.m_get_item(int(i))
                item = res.m_get_data()
                if res.m_is_ok() and item is not None:
                    feats.append(item[0].T)
                    labels.append(item[1].T)
            if not feats:
                return None
            x = torch.from_numpy(np.stack(feats)).to(self.__m_device)
            y = torch.from_numpy(np.stack(labels)).to(self.__m_device)
            return x, y
        except Exception:
            return None
        finally:
            pass

    def __m_loss(self, logits: Any, labels: Any) -> Any:
        """Binary cross-entropy on both heads, optionally focal-weighted."""
        try:
            torch = self.__m_host.m_require("torch")
            bce = torch.nn.functional.binary_cross_entropy_with_logits(
                logits, labels, reduction="none"
            )
            if self.__m_gamma > 0.0:
                p_t = torch.exp(-bce)
                bce = bce * (1.0 - p_t) ** self.__m_gamma
            return bce.mean()
        except Exception as exc:
            raise RuntimeError(f"Loss failed: {exc}") from exc
        finally:
            pass
