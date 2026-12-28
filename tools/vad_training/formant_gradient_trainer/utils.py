"""Loss and genome handling scoped to FormantGradientTrainer."""

import math
import pickle
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Model
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gru_converter import GruConverter
from tools.vad_training.population_evaluator.utils import Population_Genome_Weights
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import (
    Rating_Band_Bonus,
    Rating_Error,
    Rating_Marks,
    Rating_Sums,
)

BEST_MODEL: str = "best_model.json"
SOFT_OPEN_HOPS: int = 10
WARM_UP_STEPS: int = 100
DRAWN_UNITS: int = 14  # of each GRU layer: the most important ones


def Formant_Losses(
    torch: Any, rating: TrainingRating, answers: Any, kinds: Any, targets: Any, hard: bool
) -> Any:
    """Return the NEAT error of every network in (networks, scenes, hops, outputs) values.

    kinds holds a VoiceKind per hop. hard=True is exactly PopulationEvaluator's number (used to
    pick the model). For training the "did a quiet scene open" step is replaced by the mean of its
    most confident hops, open or closed by how sure the network is, and resonances are left out.
    """
    try:
        burn, count = K.BURN_IN_HOPS, N.BAND_FIRST
        logit = N.LOGIT_GAIN * answers[:, :, burn:, :count].float()
        marks = Rating_Marks(torch, kinds[:, burn:], rating)
        held, noise = marks.sum(dim=(1, 2)), marks[0]
        flat = logit.permute(0, 3, 1, 2).flatten(2)
        sums = Rating_Sums(torch, flat, marks.flatten(1))
        gate = logit[..., N.OPEN]
        opened = (gate > 0.0).float() if hard else torch.sigmoid(gate)
        leaked = (opened * noise).sum(dim=(1, 2)) / held[0].clamp(min=1.0)
        penalty = rating.m_open_time_penalty * leaked
        quiet = ~(kinds > 0).any(dim=1)
        if bool(quiet.any()):
            if hard:
                now = gate[:, quiet] > 0.0
                often = (now[..., 1:] & now[..., :-1]).any(dim=2).float()
            else:
                often = opened[:, quiet].topk(SOFT_OPEN_HOPS, dim=2).values.mean(dim=2)
            penalty = penalty + rating.m_opening_penalty * often.mean(dim=1)
        loss = Rating_Error(torch, rating, sums, held, penalty)
        # dropped voices cut the whole rating, like m_rate
        for kind, cut in (
            (VoiceKind.WHISPER, rating.m_whisper_cut), (VoiceKind.SINGING, rating.m_singing_cut),
        ):
            missed = ((1.0 - opened) * marks[int(kind)]).sum(dim=(1, 2))
            loss = loss + cut(missed / held[int(kind)].clamp(min=1.0))
        return loss - Rating_Band_Bonus(torch, rating, answers, kinds, targets) if hard else loss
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
    except Exception as exc:
        return AppLog.s_Handled(exc, start)
    finally:
        pass


def Formant_Gru_View(
    gru: dict[str, Any], head: dict[str, Any], note: dict[str, Any], traits: int | None = 0
) -> dict[str, Any]:
    """Describe a GRU for the monitor: each unit's main (candidate) links and the output links.

    The two gates that decide how much a unit remembers are left out of the drawing.
    A GRU with trait units (traits of them) is drawn as it decides: the units speak to the
    trait units, those open the gate as GruStack does, and no other output is shown.
    """
    try:
        def Main(name: str) -> np.ndarray:
            """The candidate part of a gate matrix."""
            whole = gru[name].detach().cpu().numpy()
            return whole[2 * (whole.shape[0] // 3) :]

        count = sum(1 for name in gru if name.startswith("weight_ih"))
        outward = head["weight"].detach().cpu().numpy()
        matrices, shown = [outward], [np.arange(outward.shape[0])]
        traits = traits or 0
        if traits:
            gate = np.array([[1.0] + [-1.0] * (traits - 1)]) * GruConverter.GATE
            matrices, shown = [outward[1 : 1 + traits], gate], [np.arange(traits), np.arange(1)]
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
            "outputs": len(shown[-1]),
            "read": outward.shape[0],  # rows of the last layer, for the size of the GRU
            "names": {
                str(starts[count] + place): title
                for place, title in enumerate(list(AnswerNeurons.TITLES.values())[:traits])
            },
            "layers": [level for level, members in enumerate(shown) for _ in members],
            "links": links,
            "units": [count, outward.shape[1]],
            "widths": [gru[f"weight_hh_l{layer}"].shape[1] for layer in range(count)],
            "kind": "gru",
            "dev_auc": note.get("dev_auc", 0.0),
            "facts": note.get("facts", {}),
        }
    except Exception as exc:
        raise ValueError(f"cannot describe the GRU: {exc}") from exc
    finally:
        pass
