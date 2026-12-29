"""Training loop of the ResonantVAD-CNN: BCE, AdamW, best-validation checkpoint."""

from pathlib import Path
from typing import Any

import numpy as np

from src.common import AtomicFileWriter
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import VadOutputColumn
from tools.vad_training.checkpoint_score import CheckpointScore
from tools.vad_training.enums import CheckpointBasis
from tools.vad_training.epoch_result import EpochResult
from tools.vad_training.labelled_features import LabelledFeatures
from tools.vad_training.optional_module_host import OptionalModuleHost
from tools.vad_training.resonant_vad_cnn import ResonantVadCnn
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadTrainer:
    """Speaker-disjoint train/val loop; too many unusable items or no speech is an error."""

    def __init__(
        self,
        host: OptionalModuleHost,
        model: ResonantVadCnn,
        train_set: VadDataset,
        val_set: VadDataset,
        out_dir: Path,
        learning_rate: float = VadTrainingConstants.DEFAULT_LEARNING_RATE,
        batch_size: int = VadTrainingConstants.DEFAULT_BATCH_SIZE,
        device: str = "cpu",
        seed: int = VadTrainingConstants.DEFAULT_SEED,
    ) -> None:
        """Bind the model, the datasets and the hyper-parameters."""
        try:
            self.__m_host: OptionalModuleHost = host
            self.__m_model: ResonantVadCnn = model
            self.__m_train: VadDataset = train_set
            self.__m_val: VadDataset = val_set
            self.__m_out: Path = Path(out_dir)
            self.__m_lr: float = learning_rate
            self.__m_batch: int = max(1, batch_size)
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
            if self.__m_train.m_size() == 0:
                return ServiceResult.s_Err("training split is empty", StatusCode.ERROR)
            speech = self.__m_train.m_check_speech()
            if speech.m_is_err():
                msg = f"cannot train a speech detector: {speech.m_get_message()}"
                return ServiceResult.s_Err(msg, StatusCode.ERROR)
            torch.manual_seed(self.__m_seed)
            container = self.__m_model.m_get_container().to(self.__m_device)
            optimizer = torch.optim.AdamW(container.parameters(), lr=self.__m_lr)
            rng = np.random.default_rng(self.__m_seed)
            self.__m_out.mkdir(parents=True, exist_ok=True)
            best = CheckpointScore()
            path = self.__m_out / VadTrainingConstants.CHECKPOINT_FILE_NAME
            skipped = 0
            for epoch in range(max(1, epochs)):
                self.__m_train.m_set_epoch(epoch)
                trained = self.__m_run_epoch(container, optimizer, rng)
                usable = self.__m_check_epoch(trained)
                if usable.m_is_err():
                    return usable.m_as_error()
                skipped = trained.m_skipped
                val = self.m_validate()
                self.m_history.append({"epoch": float(epoch), "train": trained.m_loss, "val": val})
                if self.__m_val.m_size() > 0:
                    score = CheckpointScore(CheckpointBasis.VALIDATION, val)
                else:
                    score = CheckpointScore(CheckpointBasis.TRAINING_LOSS, trained.m_loss)
                best = self.__m_keep_best(score, best, path)
            if best.m_basis == CheckpointBasis.NONE:
                return ServiceResult.s_Err("no epoch had a finite loss", StatusCode.ERROR)
            kind = "training (validation split is empty)"
            if best.m_basis == CheckpointBasis.VALIDATION:
                kind = "validation"
            return ServiceResult.s_Ok(
                str(path), f"best {kind} loss {best.m_loss:.4f}, {skipped} items skipped"
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"Training failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_check_epoch(self, trained: EpochResult) -> ServiceResult[bool]:
        """ERROR when too many training items were unusable or none of them held speech."""
        try:
            size = self.__m_train.m_size()
            if trained.m_skipped > VadTrainingConstants.MAX_SKIPPED_FRACTION * size:
                return ServiceResult.s_Err(
                    f"{trained.m_skipped} of {size} training items could not "
                    f"be used, last error: {trained.m_last_error}",
                    StatusCode.ERROR,
                )
            if trained.m_speech_frames == 0:
                return ServiceResult.s_Err(
                    "no training item was labelled as speech", StatusCode.ERROR
                )
            return ServiceResult.s_Ok(True, "epoch usable")
        except Exception as exc:
            return ServiceResult.s_Err(f"Epoch check failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_keep_best(
        self, score: CheckpointScore, best: CheckpointScore, path: Path
    ) -> CheckpointScore:
        """Save the model when score beats best; return the score that is the best now.

        The first save of a run keeps the checkpoint of an earlier one under another name.
        """
        try:
            if not score.m_beats(best):
                return best
            if best.m_basis == CheckpointBasis.NONE:
                self.m_keep_previous(path)
            self.m_save_checkpoint(path)
            return score
        except Exception as exc:
            raise RuntimeError(f"Keeping the best model failed: {exc}") from exc
        finally:
            pass

    def m_keep_previous(self, path: Path) -> Path | None:
        """Rename the checkpoint of an earlier run to the next free number; None without one."""
        try:
            if not path.exists():
                return None
            number = 1
            while (kept := path.with_name(f"{path.stem}_{number}{path.suffix}")).exists():
                number += 1
            AtomicFileWriter.s_Replace(path, kept)
            return kept
        except Exception as exc:
            raise RuntimeError(f"Keeping the earlier checkpoint failed: {exc}") from exc
        finally:
            pass

    def m_save_checkpoint(self, path: Path) -> bool:
        """Write beside path and then replace it, so a failed save keeps the best model so far."""
        temp = path.with_name(f".saving-{path.name}")
        try:
            weights = self.__m_model.m_get_container().state_dict()
            content = {
                VadTrainingConstants.CHECKPOINT_STATE_KEY: weights,
                VadTrainingConstants.CHECKPOINT_CONFIG_KEY: self.__m_model.m_get_config(),
            }
            self.__m_host.m_require("torch").save(content, temp)
            return AtomicFileWriter.s_Replace(temp, path)
        except Exception as exc:
            raise RuntimeError(f"Saving the checkpoint failed: {exc}") from exc
        finally:
            temp.unlink(missing_ok=True)

    def __m_run_epoch(
        self, container: Any, optimizer: Any, rng: np.random.Generator
    ) -> EpochResult:
        """One shuffled pass over the training split; m_loss is the mean batch loss, or NaN."""
        try:
            container.train()
            order = rng.permutation(self.__m_train.m_size())
            result = EpochResult()
            losses: list[float] = []
            for start in range(0, order.shape[0], self.__m_batch):
                indices = order[start : start + self.__m_batch]
                batch = self.__m_batch_of(self.__m_train, indices, result)
                if batch is None:
                    continue
                optimizer.zero_grad()
                logits = self.__m_model.m_forward(batch.m_features)
                loss = self.__m_loss(logits, batch.m_labels)
                loss.backward()
                optimizer.step()
                losses.append(float(loss.item()))
            result.m_loss = float(np.mean(losses)) if losses else float("nan")
            return result
        except Exception as exc:
            raise RuntimeError(f"Epoch failed: {exc}") from exc
        finally:
            pass

    def m_validate(self) -> float:
        """Mean loss over the validation split; NaN when it is empty or the loss is not finite.

        Raises when the split has items but too many cannot be used (KD-055).
        """
        try:
            torch = self.__m_host.m_require("torch")
            container = self.__m_model.m_get_container()
            container.eval()
            result = EpochResult()
            losses = []
            with torch.no_grad():
                for start in range(0, self.__m_val.m_size(), self.__m_batch):
                    idx = np.arange(start, min(start + self.__m_batch, self.__m_val.m_size()))
                    batch = self.__m_batch_of(self.__m_val, idx, result)
                    if batch is not None:
                        logits = self.__m_model.m_forward(batch.m_features)
                        losses.append(float(self.__m_loss(logits, batch.m_labels).item()))
            if result.m_skipped > VadTrainingConstants.MAX_SKIPPED_FRACTION * self.__m_val.m_size():
                unusable = f"{result.m_skipped} items could not be used"
                raise ValueError(f"{unusable}: {result.m_last_error}")
            return float(np.mean(losses)) if losses else float("nan")
        except Exception as exc:
            raise RuntimeError(f"Validation failed: {exc}") from exc
        finally:
            pass

    def __m_batch_of(
        self, dataset: VadDataset, indices: Any, result: EpochResult
    ) -> LabelledFeatures | None:
        """Stack items into features [B, 64, T] and labels [B, 2, T] tensors (None when empty).

        Skipped items and speech frames are counted into result.
        """
        try:
            torch = self.__m_host.m_require("torch")
            feats, labels = [], []
            for i in indices:
                res = dataset.m_get_item(int(i))
                item = res.m_get_data()
                if res.m_is_err() or item is None:
                    result.m_skipped += 1
                    result.m_last_error = res.m_get_message()
                    continue
                feats.append(item.m_features.T)
                labels.append(item.m_labels.T)
                speech = item.m_labels[:, VadOutputColumn.SPEECH]
                result.m_speech_frames += int(np.count_nonzero(speech))
            if not feats:
                return None
            features = torch.from_numpy(np.stack(feats)).to(self.__m_device)
            targets = torch.from_numpy(np.stack(labels)).to(self.__m_device)
            return LabelledFeatures(features, targets)
        except Exception as exc:
            raise RuntimeError(f"Batch failed: {exc}") from exc
        finally:
            pass

    def __m_loss(self, logits: Any, labels: Any) -> Any:
        """Binary cross-entropy on both heads."""
        try:
            torch = self.__m_host.m_require("torch")
            bce = torch.nn.functional.binary_cross_entropy_with_logits(
                logits, labels, reduction="none"
            )
            return bce.mean()
        except Exception as exc:
            raise RuntimeError(f"Loss failed: {exc}") from exc
        finally:
            pass
