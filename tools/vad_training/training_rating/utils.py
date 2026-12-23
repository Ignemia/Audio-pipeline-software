"""The rating's measurements: as a training loss (torch) and as plain numbers (numpy)."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.training_rating.training_rating import TrainingRating

SPEECH_FOUND: float = 0.90
WHISPER_HEARD: float = 0.5  # of a whisper; with less it counts as dropped
WHISPER_HOPS: int = 10  # shorter pieces (under 200 ms) are not counted
BAND_STRIDE: int = 5  # bands move slowly: every fifth hop (100 ms) is enough


def Rating_Band_Parts(lib: Any, values: Any, targets: Any) -> tuple[Any, Any]:
    """Return log placement and log width quality, shape (..., 5); lib is torch or numpy.

    values and targets are network outputs (..., 10). Placement falls with the distance of the
    band centres in half true widths; width is the smaller width over the larger one.
    """
    try:
        edges = []
        for bands in (values, targets):
            places = []
            for formant in range(N.FORMANT_COUNT):
                for part, limits in enumerate((N.BASE_LIMITS_HZ, N.RANGE_LIMITS_HZ)):
                    low, high = limits[formant]
                    position = (bands[..., 2 * formant + part] + 1.0) / 2.0
                    places.append(low * lib.exp(position * float(np.log(high / low))))
            edges.append((lib.stack(places[0::2], -1), lib.stack(places[1::2], -1)))
        (base, width), (true_base, true_width) = edges
        away = lib.abs(base + width / 2.0 - true_base - true_width / 2.0)
        return -away / (0.5 * true_width), -lib.abs(lib.log(width / true_width))
    except Exception as exc:
        raise ValueError(f"bands cannot be compared: {exc}") from exc
    finally:
        pass


def Rating_Band_Loss(lib: Any, rating: TrainingRating, values: Any, targets: Any) -> Any:
    """Return -log of the resonance score per formant (..., 5), weighted; 0 is perfect."""
    try:
        placement, width = Rating_Band_Parts(lib, values, targets)
        share = rating.m_placement_share
        scale = float(np.log(2.0)) / rating.m_floor_error()
        loss = -scale * (share * placement + (1.0 - share) * width)
        parts = [loss[..., i] * w for i, w in enumerate(rating.m_formant_weights)]
        return lib.stack(parts, -1)
    except Exception:
        raise
    finally:
        pass


def Rating_Band_Mean(
    torch: Any, rating: TrainingRating, answers: Any, truth: Any, targets: Any
) -> Any:
    """Return each network's mean band loss over the hops with voiced speech (torch only)."""
    try:
        first = -(-K.BURN_IN_HOPS // BAND_STRIDE) * BAND_STRIDE
        values = answers[:, :, first::BAND_STRIDE, 1:]
        wanted = targets[:, None, :]
        use = torch.isfinite(wanted[..., 0::2]) & truth[:, first::BAND_STRIDE, None]
        error = Rating_Band_Loss(torch, rating, values, torch.nan_to_num(wanted))
        shares = torch.tensor(rating.m_formant_weights, device=answers.device)
        return (error * use).sum(dim=(1, 2, 3)) / (use * shares).sum().clamp(min=1e-6)
    except Exception:
        raise
    finally:
        pass


def Rating_Measure(
    outputs: np.ndarray, labels: np.ndarray, targets: np.ndarray
) -> dict[str, Any]:
    """Return speech, noise, placement and width (per formant) of one network on given scenes.

    noise is the share of other sound let through when 90 % of the speech is found, whisper the
    share of whispers dropped as noise at that same setting, whisper_apart how well whispers are
    told from noise at any setting: 0.5 is guessing, 1 perfect (both None without whispers).
    open_speech, open_whisper and open_noise are the shares let through at the app's own setting.
    """
    try:
        from tools.vad_training.formant_neat_trainer.utils import Formant_Activation_Auc

        burn = K.BURN_IN_HOPS
        truth, score = labels[:, burn:], outputs[:, burn:, 0]
        threshold = np.quantile(score[truth], 1.0 - SPEECH_FOUND)
        wanted = np.repeat(targets[:, None, :], truth.shape[1], axis=1)
        placement, width = Rating_Band_Parts(np, outputs[:, burn:, 1:], wanted)
        use = truth[:, :, None] & np.isfinite(placement)
        parts = []
        for logs in (placement, width):
            total = np.where(use, np.nan_to_num(logs), 0.0).sum(axis=(0, 1))
            parts.append(np.exp(total / np.maximum(1, use.sum(axis=(0, 1)))).tolist())
        whispered = truth & ~np.isfinite(targets).any(axis=1)[:, None]
        opened = [round(float((score[part] > 0.0).mean()), 4) if part.any() else None
                  for part in (truth & ~whispered, whispered, ~truth)]
        return {
            "speech": Formant_Activation_Auc(outputs, labels),
            "noise": float((score > threshold)[~truth].mean()),
            "whisper": Rating_Whispers_Dropped(score > threshold, truth, targets),
            "whisper_apart": Rating_Whispers_Apart(score, truth, targets),
            "open_speech": opened[0],
            "open_whisper": opened[1],
            "open_noise": opened[2],
            "placement": [round(value, 4) for value in parts[0]],
            "width": [round(value, 4) for value in parts[1]],
        }
    except Exception as exc:
        raise ValueError(f"network cannot be measured: {exc}") from exc
    finally:
        pass


def Rating_Whispers_Dropped(
    heard: np.ndarray, truth: np.ndarray, targets: np.ndarray
) -> float | None:
    """Return the share of whispers of which less than half is heard; None without whispers.

    heard and truth are (scenes, hops). A whispered scene has speech but no resonance bands.
    """
    try:
        shares = []
        for scene in np.flatnonzero(truth.any(axis=1) & ~np.isfinite(targets).any(axis=1)):
            edges = np.flatnonzero(np.diff(np.r_[0, truth[scene].astype(np.int8), 0]))
            for begin, end in zip(edges[::2], edges[1::2], strict=True):
                if end - begin >= WHISPER_HOPS:
                    shares.append(heard[scene, begin:end].mean())
        return float(np.mean(np.array(shares) < WHISPER_HEARD)) if shares else None
    except Exception as exc:
        raise ValueError(f"whispers cannot be counted: {exc}") from exc
    finally:
        pass


def Rating_Whispers_Apart(
    score: np.ndarray, truth: np.ndarray, targets: np.ndarray
) -> float | None:
    """Return how often a moment of whisper scores above one of noise; None without either."""
    try:
        whispered = truth & ~np.isfinite(targets).any(axis=1)[:, None]
        spoken, noise = score[whispered], np.sort(score[~truth])
        if spoken.size == 0 or noise.size == 0:
            return None
        below = np.searchsorted(noise, spoken, side="left").mean()
        level = np.searchsorted(noise, spoken, side="right").mean()
        return round(float((below + level) / (2.0 * noise.size)), 4)
    except Exception as exc:
        raise ValueError(f"whispers cannot be compared: {exc}") from exc
    finally:
        pass


def Rating_Average_Voice(
    train_targets: np.ndarray, labels: np.ndarray, targets: np.ndarray
) -> dict[str, Any]:
    """Return the measurements of fixed bands (the training voices' average): the floor to beat."""
    try:
        outputs = np.zeros((*labels.shape, 1 + train_targets.shape[1]), dtype=np.float32)
        outputs[:, :, 1:] = np.nanmean(train_targets, axis=0)
        return Rating_Measure(outputs, labels, targets)
    except Exception:
        raise
    finally:
        pass
