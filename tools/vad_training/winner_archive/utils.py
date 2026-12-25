"""How sure a network must be before it says yes."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.training_rating import TrainingRating

SHIFTS: tuple[float, ...] = tuple(step / 10.0 for step in range(-15, 16))  # tried biases
CERTAIN: float = 1.0 - 1e-6  # tanh values beyond it have no finite origin


def Archive_Shift(answers: np.ndarray, labels: np.ndarray, rule: TrainingRating) -> float:
    """Return the change of the answer's bias that brings the most points; 0 without goals.

    answers is (scenes, hops, outputs), labels a specialist's. A network may tell sounds apart well
    and still get few points, because it says yes too easily or too seldom.
    """
    try:
        if not rule.m_has_goals():
            return 0.0
        kinds, score = labels[:, K.BURN_IN_HOPS :], answers[:, K.BURN_IN_HOPS :, N.OPEN]
        origin = np.arctanh(np.clip(score, -CERTAIN, CERTAIN))
        others = [origin[kinds == kind] for kind in (-1, -2, -3) if (kinds == kind).any()]
        own, noise = origin[kinds == 1], origin[kinds == 0]

        def Points(shift: float) -> float:
            """Return the share of the points with this change."""
            passed: list[Any] = [
                float((own > -shift).mean()) if own.size else None,
                float(np.mean([(other > -shift).mean() for other in others])) if others else None,
                float((noise > -shift).mean()) if noise.size else None,
            ]
            return float(rule.m_goal_share(*passed))

        return max(SHIFTS, key=lambda shift: (Points(shift), -abs(shift)))
    except Exception as exc:
        raise ValueError(f"the answer cannot be adjusted: {exc}") from exc
    finally:
        pass
