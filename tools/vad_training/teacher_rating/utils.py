"""A GRU's training error, scoped to TeacherRating."""

from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.teacher_rating.teacher_rating import TeacherRating
from tools.vad_training.training_rating.utils import Rating_Band_Mean


def Teacher_Open_Noise(answers: Any, truth: Any) -> Any:
    """Return each network's share of noise let through at the app's setting."""
    try:
        noise = ~truth[:, K.BURN_IN_HOPS :]
        opened = answers[:, :, K.BURN_IN_HOPS :, 0] > 0.0
        return (opened & noise).sum(dim=(1, 2)) / noise.sum().clamp(min=1)
    except Exception as exc:
        raise ValueError(f"noise cannot be counted: {exc}") from exc
    finally:
        pass


def Teacher_Losses(
    torch: Any, rating: TeacherRating, answers: Any, truth: Any, targets: Any, hard: bool
) -> Any:
    """Return the error of every network in (networks, scenes, hops, 11) values.

    Speech and whispers count the same, however few whispers there are. Noise let through counts
    an eighth; only the part above the limit costs the full penalty for time open on noise.
    """
    try:
        burn = K.BURN_IN_HOPS
        logit = N.LOGIT_GAIN * answers[:, :, burn:, 0]
        speech = truth[:, burn:]
        whispered = speech & ~torch.isfinite(targets).any(dim=1)[:, None]
        closed, parts = torch.nn.functional.softplus(-logit), []
        for wanted in (speech & ~whispered, whispered):
            if bool(wanted.any()):
                parts.append((closed * wanted).sum(dim=(1, 2)) / wanted.sum())
        missed = torch.stack(parts).mean(dim=0) if parts else closed.mean(dim=(1, 2)) * 0.0
        noise = (~speech).sum().clamp(min=1)
        leaked = (torch.nn.functional.softplus(logit) * ~speech).sum(dim=(1, 2)) / noise
        if hard:
            share = Teacher_Open_Noise(answers, truth)
        else:
            share = (torch.sigmoid(logit) * ~speech).sum(dim=(1, 2)) / noise
        over = (share - (rating.LOUDEST if hard else rating.CALM)).clamp(min=0.0)
        voice = missed + rating.NOISE_SHARE * leaked + rating.m_open_time_penalty * over
        bands = Rating_Band_Mean(torch, rating, answers, truth, targets)
        return (rating.m_speech_power * voice + bands) / (rating.m_speech_power + 1.0)
    except Exception as exc:
        raise RuntimeError(f"loss failed: {exc}") from exc
    finally:
        pass
