"""How often a specialist is right, against the 95 % asked of it."""

from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.training_rating import TrainingRating


class SpecialistExam:
    """The same questions as in training, with the same importance, sound by sound.

    Every other voice counts the same, however rare it is. "later" asks once more, but only from
    a second after a voice began: a held note cannot be told from a word much earlier.
    """

    GOAL: float = 0.95
    HOPED: float = 0.98
    LATER_HOPS: int = 50

    @staticmethod
    def s_Measure(
        outputs: np.ndarray, labels: np.ndarray, kind: VoiceKind, rule: TrainingRating,
        apart_ms: float = 0.0,
    ) -> dict[str, Any]:
        """Return the shares of right moments: "right", "later", "own", per sound "refused".

        outputs is (scenes, hops, outputs) of the specialist, labels the usual VoiceKind per hop,
        rule the specialist's. A sound that the scenes do not hold is None and left out.
        """
        try:
            burn = K.BURN_IN_HOPS
            told = SpecialistFeatureStore.s_Labels(labels, kind, apart_ms)
            long = SpecialistFeatureStore.s_Since(labels) >= SpecialistExam.LATER_HOPS
            yes = outputs[:, burn:, N.OPEN] > 0.0

            def Shares(asked: np.ndarray) -> tuple[float | None, dict[str, float | None], Any]:
                """Return own share, refused shares and the share right of these moments."""
                own: float | None = None
                refused: dict[str, float | None] = {}
                for sound in VoiceKind:
                    code = SpecialistFeatureStore.MINE if sound == kind else -int(sound)
                    mark = (asked & (told == code) & (labels == int(sound)))[:, burn:]
                    share = float(yes[mark].mean()) if mark.any() else None
                    if sound == kind:
                        own = share
                    else:
                        refused[sound.name.lower()] = None if share is None else 1.0 - share
                noise = refused.get(VoiceKind.NONE.name.lower())
                voices = [share for name, share in refused.items()
                          if share is not None and name != VoiceKind.NONE.name.lower()]
                others = sum(voices) / len(voices) if voices else None
                known = own is not None and (others is not None or noise is not None)
                return own, refused, rule.m_right(own, others, noise) if known else None

            own, refused, right = Shares(np.ones(labels.shape, dtype=bool))
            _, _, later = Shares(long | (labels == 0))
            return {"right": right, "later": later, "own": own, "refused": refused,
                    "reached": right is not None and right >= SpecialistExam.GOAL}
        except Exception as exc:
            raise ValueError(f"specialist cannot be measured: {exc}") from exc
        finally:
            pass
