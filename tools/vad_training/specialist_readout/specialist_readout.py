"""How the answers of four specialists become the gate and the kind of voice."""

import math
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class SpecialistReadout:
    """A detected voice always opens the gate; noise only helps to keep it closed without one.

    An answer above 0 means "detected". Per voice d = tanh(sharpness x answer + atanh(w)), so d
    lies above w exactly then. The gate opens for d1 + d2 + d3 + 2 > w x noise. The two other d
    are above -1 and noise is below 1, so one detected voice is always enough. With no voice near
    detection the left side is about -1, which even "surely no noise" cannot open. In between,
    for a voice just below detection, noise decides.
    """

    VOICES: tuple[VoiceKind, ...] = (VoiceKind.SPEECH, VoiceKind.WHISPER, VoiceKind.SINGING)
    SHARPNESS: tuple[float, ...] = (3.0, 4.0, 6.0, 8.0)  # 8 is the largest weight of a link
    KEEP_CLOSED: tuple[float, ...] = (0.125, 0.25, 0.5)  # w
    NOISE: str = "keep_closed"
    OPEN_GAIN: float = 3.0
    KIND_GAIN: float = 4.0
    NEW_NEURONS: int = len(VOICES)
    NEW_LINKS: int = 3 * len(VOICES) + 1  # to the d, from them to gate and kind, and noise

    @staticmethod
    def s_Name(kind: VoiceKind) -> str:
        """Return the name of a voice's sharpness in the setting."""
        try:
            return f"sharp_{kind.name.lower()}"
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Answers(answers: np.ndarray, setting: dict[str, float]) -> np.ndarray:
        """Return gate, speech, whisper and singing (..., 4) for answers (..., 4) by VoiceKind."""
        try:
            hold = setting[SpecialistReadout.NOISE]
            sharp = np.array([setting[SpecialistReadout.s_Name(kind)]
                              for kind in SpecialistReadout.VOICES])
            heard = np.tanh(sharp * answers[..., 1:] + math.atanh(hold))
            total = heard.sum(axis=-1, keepdims=True) + len(SpecialistReadout.VOICES) - 1.0
            gate = SpecialistReadout.OPEN_GAIN * (total - hold * answers[..., :1])
            kinds = SpecialistReadout.KIND_GAIN * (heard - hold)
            return np.tanh(np.concatenate([gate, kinds], axis=-1))
        except Exception as exc:
            raise ValueError(f"answers cannot be joined: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Fit(
        answers: np.ndarray, labels: np.ndarray, targets: np.ndarray, rule: TrainingRating
    ) -> dict[str, float]:
        """Return the best rated setting: first one sharpness for all, then one for each voice.

        answers is (scenes, hops, 4) by VoiceKind, targets the usual resonances of each scene.
        """
        try:
            def Rated(setting: dict[str, float]) -> float:
                """Rate the joined answers; resonances and size are not in question here."""
                outputs = np.zeros((*labels.shape, N.OUTPUT_COUNT))
                outputs[..., : N.BAND_FIRST] = SpecialistReadout.s_Answers(answers, setting)
                facts: dict[str, Any] = Rating_Measure(outputs, labels, targets)
                return rule.m_quality(facts)

            names = [SpecialistReadout.s_Name(kind) for kind in SpecialistReadout.VOICES]
            tried = [
                {**dict.fromkeys(names, sharp), SpecialistReadout.NOISE: hold}
                for sharp in SpecialistReadout.SHARPNESS for hold in SpecialistReadout.KEEP_CLOSED
            ]
            best = max(tried, key=Rated)
            for name in names:
                best = max(({**best, name: sharp} for sharp in SpecialistReadout.SHARPNESS),
                           key=Rated)
            return best
        except Exception as exc:
            raise ValueError(f"no setting can be found: {exc}") from exc
        finally:
            pass
