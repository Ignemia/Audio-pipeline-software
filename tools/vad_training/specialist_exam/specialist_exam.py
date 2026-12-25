"""How often a specialist is right, against the 95 % asked of it."""

from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.training_rating.utils import Rating_Settled


class SpecialistExam:
    """Recognising the own sound counts half, refusing the others the other half.

    So a network that always says no is right in 50 %, however rare its sound is. Every other
    sound counts the same. Within a second after a change of voice nothing is asked, like in the
    rating of the kinds.
    """

    GOAL: float = 0.95
    HOPED: float = 0.98

    @staticmethod
    def s_Measure(outputs: np.ndarray, labels: np.ndarray, kind: VoiceKind) -> dict[str, Any]:
        """Return the shares of right moments: "right", "own" and per other sound "refused".

        outputs is (scenes, hops, outputs) of the specialist, labels the usual VoiceKind per hop.
        A sound that the scenes do not hold is None and left out.
        """
        try:
            burn = K.BURN_IN_HOPS
            asked = (Rating_Settled(labels.astype(np.int8)) | (labels == 0))[:, burn:]
            told, yes = labels[:, burn:], outputs[:, burn:, N.OPEN] > 0.0
            shares: dict[VoiceKind, float | None] = {}
            for sound in VoiceKind:
                mark = asked & (told == int(sound))
                share = float(yes[mark].mean()) if mark.any() else None
                shares[sound] = share if sound == kind or share is None else 1.0 - share
            own = shares.pop(kind)
            others = [share for share in shares.values() if share is not None]
            known = own is not None and bool(others)
            right = 0.5 * (own or 0.0) + 0.5 * sum(others) / len(others) if known else None
            return {
                "right": right, "own": own,
                "refused": {sound.name.lower(): share for sound, share in shares.items()},
                "reached": right is not None and right >= SpecialistExam.GOAL,
            }
        except Exception as exc:
            raise ValueError(f"specialist cannot be measured: {exc}") from exc
        finally:
            pass
