"""How far a run is, and what it writes down, scoped to HybridTrainer."""

import json
from pathlib import Path
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.formant_gradient_trainer.utils import Formant_Store_Evolved
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings


def Hybrid_Progress(plan: TrainingSettings, generation: int, trained: float) -> float:
    """Return how much of the time for evolution is used, 0 to 1; trained in seconds."""
    try:
        share = 1.0 - plan.m_get("final_share") / 100.0
        minutes, most = plan.m_get("minutes"), 1.0
        if minutes >= K.NO_LIMIT_MINUTES:  # it learns at the usual pace and never ends itself
            minutes, share, most = K.ENDLESS_PACE_MINUTES, 1.0, 0.999
        used = min(most, trained / (60.0 * minutes * share))
        wanted = plan.m_get("generations")
        return min(1.0, max(used, generation / wanted if wanted else 0.0))
    except Exception as exc:
        raise ValueError(f"the progress is not known: {exc}") from exc
    finally:
        pass


def Hybrid_Model(folder: Path) -> str:
    """Return the path of the best model so far, or ""."""
    try:
        path = folder / "best_model.json"
        return str(path) if path.is_file() else ""
    except OSError as exc:
        return AppLog.s_Expected(exc, "")
    finally:
        pass


def Hybrid_Store(
    folder: Path, winner: Any, scale: tuple[np.ndarray, np.ndarray], loss: float,
    note: dict[str, Any], facts: dict[str, Any],
) -> str:
    """Write the front runner, with a note for the model file."""
    try:
        return Formant_Store_Evolved(folder, winner, scale, loss, {
            **note, "dev_loss": round(loss, 4), "dev_auc": TrainingRating.s_Opening(facts),
            "hidden_layers": LayerDepthBuilder.s_Depth(winner), "kind": "hybrid"})
    except Exception:
        raise
    finally:
        pass


def Hybrid_Write(path: Path, record: dict[str, Any], generation: int, size: str) -> bool:
    """Append a line to the history and tell it."""
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        AppLog.s_Info("generation", number=generation, size=size, **{
            key: value for key, value in record.items() if isinstance(value, bool | int | float)
            and key not in ("number", "size", "generation")})
        print(
            f"generation {generation:4d}  dev loss {record['dev_loss']:.4f}  "
            f"best {record['best_dev_loss']:.4f}  {size}, {record['layers']} layers  "
            f"steps {record['steps']}  {record['seconds']} s", flush=True,
        )
        return True
    except OSError:
        raise
    finally:
        pass


def Hybrid_Hear(link: Any, likes: Any, plan: TrainingSettings) -> bool:
    """Take over what the user likes, or no longer likes, since the last generation."""
    try:
        for command, payload in link.m_take_later():
            if command == link.LIKE:
                likes.m_like(payload, int(plan.m_get("liked_keep")))
            elif command == link.FORGET:
                likes.m_forget(payload)
        return True
    except ValueError as exc:
        AppLog.s_Failed(exc, "a like was not taken over")
        return False
    finally:
        pass
