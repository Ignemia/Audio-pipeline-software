"""How the answers of four specialists become the gate and the kind of voice."""

import math
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure


class SpecialistReadout:
    """A sure voice always opens the gate; a sure noise only holds back an unsure voice.

    An answer above 0 means "more likely than not". shut is about 0 while the noise network says
    no and about 1 when it is sure. Per voice d = tanh(sharpness x (answer - level x shut)), where
    level is the answer of a voice that is sure enough. So d is above 0 for a voice that is
    detected, or, against a sure noise, for one above the level. The gate opens for
    d1 + d2 + d3 + 2 > 0: the two other d are above -1, so one such voice is always enough, and
    noise alone can neither open the gate nor override a sure voice. The kind of voice is told by
    the answers themselves.
    """

    VOICES: tuple[VoiceKind, ...] = (VoiceKind.SPEECH, VoiceKind.WHISPER, VoiceKind.SINGING)
    SHARPNESS: tuple[float, ...] = (3.0, 4.0, 6.0, 8.0)  # 8 is the largest weight of a link
    SURE: str = "sure"  # certainty from which a voice needs no consent, 0.5 to 0.99
    STANDARD_SURE: float = 0.8
    NOISE_GAIN: float = 8.0  # shut = (tanh(gain x noise + bias) + 1) / 2
    NOISE_BIAS: float = -2.0  # half shut at 73 % certainty, 0.02 at 50 %
    OPEN_GAIN: float = 3.0
    KIND_GAIN: float = 4.0
    NEW_NEURONS: int = len(VOICES) + 1  # the d, and shut
    # answers to the d and to the kinds, shut to the d, the d to the gate, noise to shut
    NEW_LINKS: int = 4 * len(VOICES) + 1

    @staticmethod
    def s_Level(sure: float) -> float:
        """Return the answer (-1 to 1) of a network that is so certain."""
        try:
            if not 0.5 <= sure < 1.0:
                raise ValueError(f"{sure} is not a certainty from 0.5 to 0.99")
            return min(1.0, math.log(sure / (1.0 - sure)) / N.LOGIT_GAIN)
        except ValueError:
            raise
        finally:
            pass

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
            sharp = np.array([setting[SpecialistReadout.s_Name(kind)]
                              for kind in SpecialistReadout.VOICES])
            noise = SpecialistReadout.NOISE_GAIN * answers[..., :1] + SpecialistReadout.NOISE_BIAS
            shut = 0.5 * (np.tanh(noise) + 1.0)
            level = SpecialistReadout.s_Level(setting[SpecialistReadout.SURE])
            heard = np.tanh(sharp * (answers[..., 1:] - level * shut))
            total = heard.sum(axis=-1, keepdims=True) + len(SpecialistReadout.VOICES) - 1.0
            gate = SpecialistReadout.OPEN_GAIN * total
            kinds = SpecialistReadout.KIND_GAIN * answers[..., 1:]
            return np.tanh(np.concatenate([gate, kinds], axis=-1))
        except Exception as exc:
            raise ValueError(f"answers cannot be joined: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Fit(
        answers: np.ndarray, labels: np.ndarray, targets: np.ndarray, rule: TrainingRating,
        sure: float = STANDARD_SURE,
    ) -> dict[str, float]:
        """Return the best rated setting: first one sharpness for all, then one for each voice.

        sure is not fitted: how much noise may say is the user's decision.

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
                {**dict.fromkeys(names, sharp), SpecialistReadout.SURE: sure}
                for sharp in SpecialistReadout.SHARPNESS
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
