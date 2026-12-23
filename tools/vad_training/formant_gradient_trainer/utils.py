"""Loss and genome handling scoped to FormantGradientTrainer."""

import math
import pickle
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Model
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Genome_Weights
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import BAND_STRIDE, Rating_Band_Loss

BEST_MODEL: str = "best_model.json"
SOFT_OPEN_HOPS: int = 10
WARM_UP_STEPS: int = 100
DRAWN_UNITS: int = 14  # of each GRU layer: the most important ones


def Formant_Losses(
    torch: Any, rating: TrainingRating, answers: Any, truth: Any, targets: Any, hard: bool
) -> Any:
    """Return the NEAT loss of every network in (networks, scenes, hops, 11) values.

    hard=True is exactly PopulationEvaluator's number (used to pick the model). For training the
    "did a quiet scene open" step is replaced by the mean of its most confident hops, and open or
    closed by how sure the network is.
    """
    try:
        burn = K.BURN_IN_HOPS
        logit = N.LOGIT_GAIN * answers[:, :, burn:, 0]
        speech = truth[:, burn:]
        positive = (torch.nn.functional.softplus(-logit) * speech).sum(dim=(1, 2))
        negative = (torch.nn.functional.softplus(logit) * ~speech).sum(dim=(1, 2))
        loss = 0.5 * (
            positive / speech.sum().clamp(min=1) + negative / (~speech).sum().clamp(min=1)
        )
        quiet = ~truth.any(dim=1)
        if bool(quiet.any()):
            if hard:
                now = logit[:, quiet] > 0.0
                opened = (now[..., 1:] & now[..., :-1]).any(dim=2).float()
            else:
                likely = torch.sigmoid(logit[:, quiet])
                opened = likely.topk(SOFT_OPEN_HOPS, dim=2).values.mean(dim=2)
            loss = loss + rating.m_opening_penalty * opened.mean(dim=1)
        leaking = (logit > 0.0).float() if hard else torch.sigmoid(logit)
        leaked = (leaking * ~speech).sum(dim=(1, 2)) / (~speech).sum().clamp(min=1)
        loss = loss + rating.m_open_time_penalty * leaked
        whispered = speech & ~torch.isfinite(targets).any(dim=1)[:, None]
        missed = (logit <= 0.0).float() if hard else torch.sigmoid(-logit)
        dropped = (missed * whispered).sum(dim=(1, 2)) / whispered.sum().clamp(min=1)
        first = -(-burn // BAND_STRIDE) * BAND_STRIDE
        values = answers[:, :, first::BAND_STRIDE, 1:]
        wanted = targets[:, None, :]
        use = torch.isfinite(wanted[..., 0::2]) & truth[:, first::BAND_STRIDE, None]
        error = Rating_Band_Loss(torch, rating, values, torch.nan_to_num(wanted))
        shares = torch.tensor(rating.m_formant_weights, device=answers.device)
        bands = (error * use).sum(dim=(1, 2, 3)) / (use * shares).sum().clamp(min=1e-6)
        unsure = (torch.nn.functional.softplus(-logit) * whispered).sum(dim=(1, 2))
        unsure = unsure / whispered.sum().clamp(min=1)
        apart = 0.5 * (unsure + negative / (~speech).sum().clamp(min=1))
        reward = rating.m_whisper_power * whispered.any()  # an excerpt may hold no whisper
        loss = rating.m_speech_power * loss + reward * apart + bands
        loss = loss / (rating.m_speech_power + reward + 1.0)
        return loss + rating.m_whisper_cut(dropped)  # cuts the whole rating, like m_rate
    except Exception as exc:
        raise RuntimeError(f"loss failed: {exc}") from exc
    finally:
        pass


def Formant_Store_Evolved(
    folder: Path, tuned: Any, scale: tuple[np.ndarray, np.ndarray], score: float,
    note: dict[str, Any],
) -> str:
    """Write a network for the app and for NEAT, replacing each file whole."""
    try:
        weights = Population_Genome_Weights(tuned, *scale, N.OUTPUT_COUNT)
        path = folder / BEST_MODEL
        partial = Formant_Write_Model(path.with_suffix(".tmp"), weights, note)
        EvolutionRunFolder.s_Swap(partial, path)
        stored = folder / EvolutionRunFolder.FRONT_RUNNER
        EvolutionRunFolder.s_Write(stored, pickle.dumps((score, tuned)))
        return str(path)
    except Exception:
        raise
    finally:
        pass


def Formant_Pace(start: float, step: int, used: float) -> float:
    """Return the learning rate: a short warm-up, then falling to 1 % over the whole time."""
    try:
        share = min(1.0, max(0.0, used))
        falling = 0.5 * (1.0 + math.cos(math.pi * share))
        return start * min(1.0, (step + 1) / WARM_UP_STEPS) * (0.01 + 0.99 * falling)
    except Exception:
        return start
    finally:
        pass


def Formant_Teacher(torch: Any, path: str, device: Any) -> tuple[Any, Any]:
    """Return a stored GRU as (memory, output) modules."""
    try:
        stored = torch.load(path, weights_only=False, map_location="cpu")  # our own file
        units = stored["head"]["weight"].shape[1]
        layers = sum(1 for name in stored["gru"] if name.startswith("weight_ih"))
        gru = torch.nn.GRU(K.BAND_COUNT, units, layers, batch_first=True).to(device)
        head = torch.nn.Linear(units, N.OUTPUT_COUNT).to(device)
        gru.load_state_dict(stored["gru"])
        head.load_state_dict(stored["head"])
        return gru, head
    except Exception as exc:
        raise RuntimeError(f"teacher cannot be loaded: {exc}") from exc
    finally:
        pass


def Formant_Teacher_Answers(torch: Any, path: str, features: Any) -> Any:
    """Return what a stored GRU answers on every scene."""
    try:
        gru, head = Formant_Teacher(torch, path, features.device)
        with torch.no_grad():
            return torch.cat(
                [
                    torch.tanh(head(gru(part.float())[0])).to(features.dtype)
                    for part in features.split(256)
                ]
            )
    except Exception as exc:
        raise RuntimeError(f"teacher cannot be asked: {exc}") from exc
    finally:
        pass


def Formant_Gru_View(
    gru: dict[str, Any], head: dict[str, Any], note: dict[str, Any]
) -> dict[str, Any]:
    """Describe a GRU for the monitor: each unit's main (candidate) links and the output links.

    The two gates that decide how much a unit remembers are left out of the drawing.
    """
    try:
        def Main(name: str) -> np.ndarray:
            """The candidate part of a gate matrix."""
            whole = gru[name].detach().cpu().numpy()
            return whole[2 * (whole.shape[0] // 3) :]

        count = sum(1 for name in gru if name.startswith("weight_ih"))
        outward = head["weight"].detach().cpu().numpy()
        matrices, shown = [outward], [np.arange(outward.shape[0])]
        for layer in reversed(range(count)):  # keep the units the next layer listens to most
            weight = np.abs(matrices[0][shown[0]]).sum(axis=0)
            shown.insert(0, np.sort(np.argsort(-weight)[:DRAWN_UNITS]))
            matrices.insert(0, Main(f"weight_ih_l{layer}"))
        inputs = matrices[0].shape[1]
        starts, links = [inputs], []
        for members in shown:
            starts.append(starts[-1] + len(members))
        for level, members in enumerate(shown):
            sources = np.arange(inputs) if level == 0 else shown[level - 1]
            first = 0 if level == 0 else starts[level - 1]
            for row, unit in enumerate(members):
                mine = [[first + i, matrices[level][unit, s]] for i, s in enumerate(sources)]
                if level < count:
                    loop = Main(f"weight_hh_l{level}")
                    mine += [[starts[level] + i, loop[unit, s]] for i, s in enumerate(members)]
                mine.sort(key=lambda link: -abs(link[1]))
                target = starts[level] + row - inputs
                links += [[target, column, float(value)]
                          for column, value in mine[: max(3, round(0.4 * len(mine)))]]
        return {
            "inputs": inputs,
            "outputs": outward.shape[0],
            "layers": [level for level, members in enumerate(shown) for _ in members],
            "links": links,
            "units": [count, outward.shape[1]],
            "kind": "gru",
            "dev_auc": note["dev_auc"],
            "facts": note["facts"],
        }
    except Exception as exc:
        raise ValueError(f"cannot describe the GRU: {exc}") from exc
    finally:
        pass
