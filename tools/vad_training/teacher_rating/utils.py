"""A GRU's training error, scoped to TeacherRating."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.teacher_rating.teacher_rating import TeacherRating
from tools.vad_training.training_rating.utils import (
    Rating_Kinds_Error,
    Rating_Marks,
    Rating_Sums,
)


def Teacher_Open_Noise(answers: Any, kinds: Any) -> Any:
    """Return each network's share of noise let through at the app's setting."""
    try:
        noise = kinds[:, K.BURN_IN_HOPS :] == 0
        opened = answers[:, :, K.BURN_IN_HOPS :, N.OPEN] > 0.0
        return (opened & noise).sum(dim=(1, 2)) / noise.sum().clamp(min=1)
    except Exception as exc:
        raise ValueError(f"noise cannot be counted: {exc}") from exc
    finally:
        pass


def Teacher_Losses(
    torch: Any, rating: TeacherRating, answers: Any, kinds: Any, hard: bool
) -> Any:
    """Return the error of every network in (networks, scenes, hops, outputs) values.

    Speech, whispers and singing count the same, however few there are of one. Noise let through
    counts an eighth; only the part above the limit costs the full penalty for time open on noise.
    Naming the right kind has the importance of the Rating tab. Resonances are not trained for.
    """
    try:
        burn = K.BURN_IN_HOPS
        logit = N.LOGIT_GAIN * answers[:, :, burn:, : N.BAND_FIRST].float()
        marks = Rating_Marks(torch, kinds[:, burn:], rating)
        held = marks.sum(dim=(1, 2))
        there = (held[1:] > 0.0).float()
        flat = logit.permute(0, 3, 1, 2).flatten(2)
        sums = Rating_Sums(torch, flat, marks.flatten(1))
        missed = (sums[0] / held[1:].clamp(min=1.0) * there).sum(dim=1)
        missed = missed / there.sum().clamp(min=1.0)
        leaked = sums[1] / held[0].clamp(min=1.0)
        if rating.m_is_specialist():
            own = rating.m_shares()[0]
            return own * missed + (1.0 - own) * leaked
        if hard:
            share = Teacher_Open_Noise(answers, kinds)
        else:
            opened = torch.sigmoid(logit[..., N.OPEN]) * marks[0]
            share = opened.sum(dim=(1, 2)) / held[0].clamp(min=1.0)
        over = (share - rating.m_gru_noise_most * (1.0 if hard else rating.CALM)).clamp(min=0.0)
        voice = missed + rating.m_gru_noise_error * leaked + rating.m_open_time_penalty * over
        power, named = rating.m_speech_power, rating.m_kinds_power
        error = power * voice + named * Rating_Kinds_Error(torch, sums, held)
        return error / (power + named)
    except Exception as exc:
        raise RuntimeError(f"loss failed: {exc}") from exc
    finally:
        pass
