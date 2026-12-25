"""The rating's measurements: as a training loss (torch) and as plain numbers (numpy)."""

from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.training_rating.training_rating import TrainingRating

SPEECH_FOUND: float = 0.90
PIECE_HEARD: float = 0.5  # of a whisper or a sung phrase; with less it counts as dropped
PIECE_HOPS: int = 10  # shorter pieces (under 200 ms) are not counted
SETTLE_HOPS: int = 50  # after a change of kind the right one is asked for only after a second
OTHER_VOICES: tuple[int, ...] = tuple(-int(kind) for kind in VoiceKind if kind > 0)
BAND_STRIDE: int = 5  # bands move slowly: every fifth hop (100 ms) is enough


def Rating_Band_Parts(lib: Any, values: Any, targets: Any) -> tuple[Any, Any]:
    """Return log placement and log width quality, shape (..., 5); lib is torch or numpy.

    values and targets are band outputs (..., 10). Placement falls with the distance of the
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


def Rating_Band_Gain(torch: Any, rating: TrainingRating, loss: Any, held: Any) -> Any:
    """Return what the error falls by for resonances: nothing for bands no better than average.

    loss is the mean of Rating_Band_Loss, held the weight of everything it is a mean of.
    """
    try:
        if not bool(held > 0.0):
            return loss * 0.0
        better = (2.0 * (torch.exp(-loss) - 0.5)).clamp(0.0, 1.0)
        return torch.log1p(rating.m_resonance_bonus * better)
    except Exception as exc:
        raise ValueError(f"resonances cannot be weighed: {exc}") from exc
    finally:
        pass


def Rating_Band_Bonus(
    torch: Any, rating: TrainingRating, answers: Any, kinds: Any, targets: Any
) -> Any:
    """Return each network's gain for its bands over the hops with speech (torch only)."""
    try:
        first = -(-K.BURN_IN_HOPS // BAND_STRIDE) * BAND_STRIDE
        values, wanted = answers[:, :, first::BAND_STRIDE, N.BAND_FIRST :], targets[:, None, :]
        spoken = kinds[:, first::BAND_STRIDE, None] == int(VoiceKind.SPEECH)
        use = torch.isfinite(wanted[..., 0::2]) & spoken
        error = Rating_Band_Loss(torch, rating, values, torch.nan_to_num(wanted))
        held = (use * torch.tensor(rating.m_formant_weights, device=answers.device)).sum()
        mean = (error * use).sum(dim=(1, 2, 3)) / held.clamp(min=1e-6)
        return Rating_Band_Gain(torch, rating, mean, held)
    except Exception:
        raise
    finally:
        pass


def Rating_Marks(torch: Any, kinds: Any, rating: TrainingRating | None = None) -> Any:
    """Return (4, ...) ones and zeros: where there is noise, speech, whisper and singing.

    For a specialist "speech" is its own sound, and "noise" all that it has to refuse. There the
    marks are weights: noise and the other voices have the importance of the rule in total.
    """
    try:
        marks = torch.stack([(kinds == int(kind)).float() for kind in VoiceKind])
        if rating is None or not rating.m_is_specialist():
            return marks
        others = [(kinds == -int(kind)).float() for kind in VoiceKind if kind != VoiceKind.NONE]
        others = [mark for mark in others if bool(mark.any())]
        _, voices, noise = rating.m_shares()
        shares = [(marks[0], noise if bool(marks[0].any()) else 0.0)]
        shares += [(mark, voices / len(others)) for mark in others]
        total = max(1e-9, sum(share for _, share in shares))
        marks[0] = sum(
            mark * (share / total * kinds.numel() / mark.sum().clamp(min=1.0))
            for mark, share in shares
        )
        return marks
    except Exception as exc:
        raise ValueError(f"bad labels: {exc}") from exc
    finally:
        pass


def Rating_Groups(torch: Any, kinds: Any) -> Any:
    """Return (5, ...) ones and zeros for a specialist's labels: noise, its sound, other voices."""
    try:
        return torch.stack([(kinds == label).float() for label in (0, 1, *OTHER_VOICES)])
    except Exception as exc:
        raise ValueError(f"bad labels: {exc}") from exc
    finally:
        pass


def Rating_Goal_Share(rating: TrainingRating, passed: Any, groups: Any) -> np.ndarray:
    """Return each network's points as a share, from the moments it let through in each group.

    passed is (networks, groups), groups as from Rating_Groups. Every other voice counts the same.
    """
    try:
        held = groups.sum(dim=(1, 2)).cpu().numpy()
        shares = passed.cpu().numpy().astype(np.float64) / np.maximum(1.0, held)
        others = [shares[:, place] for place in range(2, len(held)) if held[place] > 0.0]
        return np.asarray(rating.m_goal_share(
            shares[:, 1], sum(others) / len(others) if others else None,
            shares[:, 0] if held[0] > 0.0 else None,
        ))
    except Exception as exc:
        raise ValueError(f"goals cannot be weighed: {exc}") from exc
    finally:
        pass


def Rating_Sums(torch: Any, logit: Any, marks: Any) -> tuple[Any, Any, Any, Any]:
    """Return the summed errors of many moments; sums of several calls may be added up.

    logit is (networks, 4, moments): open and the three kinds; marks is (4, moments). The parts:
    voice not opened for (networks, 3 kinds), noise opened for (networks), a kind not recognised
    (networks, 3) and an output's yes to each kind (networks, 3 outputs, 3 kinds).
    """
    try:
        shut = torch.nn.functional.softplus(-logit)
        yes = torch.nn.functional.softplus(logit)
        noise, voices = marks[0], marks[1:]
        return (
            shut[:, 0] @ voices.T, yes[:, 0] @ noise,
            (shut[:, 1:] * voices).sum(dim=2), yes[:, 1:] @ voices.T,
        )
    except Exception as exc:
        raise ValueError(f"answers cannot be compared: {exc}") from exc
    finally:
        pass


def Rating_Kinds_Error(torch: Any, sums: tuple[Any, ...], held: Any) -> Any:
    """Return each network's error in naming the kind; every kind counts the same."""
    try:
        there = (held[1:] > 0.0).float()
        missed = sums[2] / held[1:].clamp(min=1.0)
        others = there * (1.0 - torch.eye(there.shape[0], device=there.device))
        wrong = (sums[3] / held[1:].clamp(min=1.0) * others).sum(dim=2)
        return 0.5 * (missed + wrong / others.sum(dim=1).clamp(min=1.0)).mean(dim=1)
    except Exception as exc:
        raise ValueError(f"kinds cannot be compared: {exc}") from exc
    finally:
        pass


def Rating_Error(
    torch: Any, rating: TrainingRating, sums: tuple[Any, ...], held: Any, penalty: Any
) -> Any:
    """Return each network's error by the rating's importances, before cuts and bonus.

    held is the number of moments of noise, speech, whisper and singing; penalty is added to the
    error of the opening. Every kind of voice counts the same, however rare it is.
    """
    try:
        there = (held[1:] > 0.0).float()
        missed, noise = sums[0] / held[1:].clamp(min=1.0), sums[1] / held[0].clamp(min=1.0)
        voice = (missed * there).sum(dim=1) / there.sum().clamp(min=1.0)
        kinds = rating.m_kinds_power * float(there.any())
        own = rating.m_shares()[0] if rating.m_is_specialist() else 0.5
        parts = [
            (rating.m_speech_power, own * voice + (1.0 - own) * noise + penalty),
            (rating.m_whisper_power * float(there[1]), 0.5 * (missed[:, 1] + noise)),
            (rating.m_singing_power * float(there[2]), 0.5 * (missed[:, 2] + noise)),
            (kinds, Rating_Kinds_Error(torch, sums, held)),
        ]
        return sum(power * error for power, error in parts) / sum(power for power, _ in parts)
    except Exception as exc:
        raise ValueError(f"no error: {exc}") from exc
    finally:
        pass


def Rating_Measure(
    outputs: np.ndarray, labels: np.ndarray, targets: np.ndarray,
    rating: TrainingRating | None = None,
) -> dict[str, Any]:
    """Return everything the rating asks about one network on given scenes.

    labels holds a VoiceKind per hop. opening_error is how often a moment of noise ranks above
    one of voice, each kind counting a third; speech, whisper_apart and singing_apart are the
    same the other way round for one kind (0.5 is guessing). kinds is how often each kind is
    recognised, a wrong yes and a wrong no counting the same.

    noise is the share of noise let through when 90 % of speech and whispers are found; whisper
    and singing are the shares dropped as noise at that same setting. The open_ values are the
    shares let through at the app's own setting. What the scenes do not hold is None.

    With a specialist's rule open_speech is its own sound, open_others the other voices, and
    opening_error the share of wrong answers at the app's own setting.
    """
    try:
        burn, kinds = K.BURN_IN_HOPS, labels.astype(np.int8)
        settled = Rating_Settled(kinds)[:, burn:]
        kinds, score = kinds[:, burn:], outputs[:, burn:, N.OPEN]
        marks = [kinds == int(kind) for kind in VoiceKind]
        apart = Rating_Apart(score, kinds)
        known = [share for share in apart if share is not None]
        steady = marks[1] | marks[2] if (marks[1] | marks[2]).any() else marks[3]
        heard = score > np.quantile(score[steady], 1.0 - SPEECH_FOUND)
        wanted = np.repeat(targets[:, None, :], kinds.shape[1], axis=1)
        placement, width = Rating_Band_Parts(np, outputs[:, burn:, N.BAND_FIRST :], wanted)
        use = marks[1][:, :, None] & np.isfinite(placement)
        parts = []
        for logs in (placement, width):
            total = np.where(use, np.nan_to_num(logs), 0.0).sum(axis=(0, 1))
            parts.append(np.exp(total / np.maximum(1, use.sum(axis=(0, 1)))).tolist())
        opened = [round(float((score[mark] > 0.0).mean()), 4) if mark.any() else None
                  for mark in marks]
        facts = {
            "opening_error": round(1.0 - sum(known) / len(known), 4) if known else float("nan"),
            "speech": apart[0],
            "whisper_apart": apart[1],
            "singing_apart": apart[2],
            "kinds": Rating_Kinds_Told(outputs[:, burn:, 1 : 1 + N.KIND_COUNT], kinds * settled),
            "noise": float(heard[marks[0]].mean()) if marks[0].any() else 0.0,
            "whisper": Rating_Dropped(heard, marks[2]),
            "singing": Rating_Dropped(heard, marks[3]),
            "open_speech": opened[1],
            "open_whisper": opened[2],
            "open_singing": opened[3],
            "open_noise": opened[0],
            "placement": [round(value, 4) for value in parts[0]],
            "width": [round(value, 4) for value in parts[1]],
        }
        if rating is not None and rating.m_is_specialist():
            others = [float((score[kinds == -int(kind)] > 0.0).mean())
                      for kind in VoiceKind if kind > 0 and (kinds == -int(kind)).any()]
            wrong = round(sum(others) / len(others), 4) if others else None
            refused = [None if share is None else 1.0 - share for share in (wrong, opened[0])]
            right = rating.m_right(opened[1], *refused)
            facts.update(open_others=wrong, opening_error=round(1.0 - right, 4))
        return facts
    except Exception as exc:
        raise ValueError(f"network cannot be measured: {exc}") from exc
    finally:
        pass


def Rating_Apart(score: np.ndarray, kinds: np.ndarray) -> list[float | None]:
    """Return how well speech, whispers and singing are each told from noise, (scenes, hops)."""
    try:
        silence = np.sort(score[kinds == int(VoiceKind.NONE)])
        return [Rating_Ranks(score[kinds == int(kind)], silence) for kind in VoiceKind][1:]
    except Exception:
        raise
    finally:
        pass


def Rating_Ranks(values: np.ndarray, noise: np.ndarray) -> float | None:
    """Return how often a value lies above one of the noise (sorted); None without either."""
    try:
        if values.size == 0 or noise.size == 0:
            return None
        below = np.searchsorted(noise, values, side="left").mean()
        level = np.searchsorted(noise, values, side="right").mean()
        return round(float((below + level) / (2.0 * noise.size)), 4)
    except Exception as exc:
        raise ValueError(f"values cannot be ranked: {exc}") from exc
    finally:
        pass


def Rating_Settled(kinds: np.ndarray) -> np.ndarray:
    """Return where no other kind of voice was heard within the last second, (scenes, hops)."""
    try:
        hops = np.arange(kinds.shape[1])
        last = np.maximum.accumulate(np.where(kinds > 0, hops, -1), axis=1)
        heard = np.where(last >= 0, np.take_along_axis(kinds, np.maximum(last, 0), axis=1), 0)
        before = np.concatenate([heard[:, :1], heard[:, :-1]], axis=1)
        changed = (heard != before) & (before > 0)
        since = np.maximum.accumulate(np.where(changed, hops, -SETTLE_HOPS), axis=1)
        return hops - since >= SETTLE_HOPS
    except Exception as exc:
        raise ValueError(f"changes cannot be found: {exc}") from exc
    finally:
        pass


def Rating_Kinds_Told(answers: np.ndarray, kinds: np.ndarray) -> list[float | None]:
    """Return how often speech, whisper and singing are recognised; None when not tested.

    answers is (scenes, hops, 3), kinds (scenes, hops) with 0 where nothing is asked. Half of a
    kind's share comes from its own moments, half from those of the other kinds.
    """
    try:
        marks = [kinds == int(kind) for kind in VoiceKind][1:]
        told: list[float | None] = []
        for place, mark in enumerate(marks):
            yes = answers[:, :, place] > 0.0
            others = [float((~yes[other]).mean()) for number, other in enumerate(marks)
                      if number != place and other.any()]
            if not mark.any() or not others:
                told.append(None)
                continue
            right = 0.5 * float(yes[mark].mean()) + 0.5 * sum(others) / len(others)
            told.append(round(right, 4))
        return told
    except Exception as exc:
        raise ValueError(f"kinds cannot be counted: {exc}") from exc
    finally:
        pass


def Rating_Dropped(heard: np.ndarray, marked: np.ndarray) -> float | None:
    """Return the share of marked pieces of which less than half is heard; None without any.

    heard and marked are (scenes, hops); a piece is an unbroken stretch of marks.
    """
    try:
        shares = []
        for scene in np.flatnonzero(marked.any(axis=1)):
            edges = np.flatnonzero(np.diff(np.r_[0, marked[scene].astype(np.int8), 0]))
            for begin, end in zip(edges[::2], edges[1::2], strict=True):
                if end - begin >= PIECE_HOPS:
                    shares.append(heard[scene, begin:end].mean())
        return float(np.mean(np.array(shares) < PIECE_HEARD)) if shares else None
    except Exception as exc:
        raise ValueError(f"pieces cannot be counted: {exc}") from exc
    finally:
        pass


def Rating_Average_Voice(
    train_targets: np.ndarray, labels: np.ndarray, targets: np.ndarray
) -> dict[str, Any]:
    """Return the measurements of fixed bands (the training voices' average): the floor to beat."""
    try:
        size = N.BAND_FIRST + train_targets.shape[1]
        outputs = np.zeros((*labels.shape, size), dtype=np.float32)
        outputs[:, :, N.BAND_FIRST :] = np.nanmean(train_targets, axis=0)
        return Rating_Measure(outputs, labels, targets)
    except Exception:
        raise
    finally:
        pass
