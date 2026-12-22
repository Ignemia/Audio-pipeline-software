"""Loss and genome handling scoped to FormantGradientTrainer."""

import copy
import math
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.champion_seeder.utils import Champion_Variants
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Node_Order
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import BAND_STRIDE, Rating_Band_Loss
from tools.vad_training.training_settings import TrainingSettings

WEIGHT_LIMIT: float = 8.0
BIAS_LIMIT: float = 6.0
TIME_CONSTANT_MAX: float = 60.0
SOFT_OPEN_HOPS: int = 10
WARM_UP_STEPS: int = 100
DRAWN_UNITS: int = 14  # of each GRU layer: the most important ones


def Formant_Gradient_Loss(
    torch: Any, rating: TrainingRating, outputs: Any, truth: Any, targets: Any, hard: bool
) -> Any:
    """The NEAT loss on (scenes, hops, 11) network values.

    hard=True is exactly PopulationEvaluator's number (used to pick the model). For training the
    "did a quiet scene open" step is replaced by the mean of its most confident hops.
    """
    try:
        burn = K.BURN_IN_HOPS
        logit = N.LOGIT_GAIN * outputs[:, burn:, 0]
        speech = truth[:, burn:]
        positive = (torch.nn.functional.softplus(-logit) * speech).sum()
        negative = (torch.nn.functional.softplus(logit) * ~speech).sum()
        loss = 0.5 * (
            positive / speech.sum().clamp(min=1) + negative / (~speech).sum().clamp(min=1)
        )
        quiet = ~truth.any(dim=1)
        if bool(quiet.any()):
            if hard:
                now = logit[quiet] > 0.0
                opened = (now[:, 1:] & now[:, :-1]).any(dim=1).float()
            else:
                opened = torch.sigmoid(logit[quiet]).topk(SOFT_OPEN_HOPS, dim=1).values.mean(1)
            loss = loss + rating.m_opening_penalty * opened.mean()
        first = -(-burn // BAND_STRIDE) * BAND_STRIDE
        values = outputs[:, first::BAND_STRIDE, 1:]
        wanted = targets[:, None, :]
        use = torch.isfinite(wanted[..., 0::2]) & truth[:, first::BAND_STRIDE, None]
        error = Rating_Band_Loss(torch, rating, values, torch.nan_to_num(wanted))
        shares = torch.tensor(rating.m_formant_weights, device=outputs.device)
        bands = (error * use).sum() / (use * shares).sum().clamp(min=1e-6)
        return (rating.m_speech_power * loss + bands) / (rating.m_speech_power + 1.0)
    except Exception as exc:
        raise RuntimeError(f"loss failed: {exc}") from exc
    finally:
        pass


def Formant_Keep_Limits(torch: Any, weights: Any, bias: Any, leak: Any) -> bool:
    """Keep the tuned values of an evolved network inside the limits evolution has."""
    try:
        with torch.no_grad():
            weights.clamp_(-WEIGHT_LIMIT, WEIGHT_LIMIT)
            bias.clamp_(-BIAS_LIMIT, BIAS_LIMIT)
            leak.clamp_(1.0 / TIME_CONSTANT_MAX, 1.0)
        return True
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


def Formant_First_Genome(
    link: EvolutionRunFolder, plan: TrainingSettings, rating: TrainingRating, train: Any,
    genome_path: str, seed: int,
) -> Any:
    """Return the best start: the champion, one of its variants, or the NEAT network given."""
    try:
        family, champion = [], link.m_read_file(ChampionSeeder.GENOME)
        if champion is not None and plan.m_get("seeds") >= 1:
            step = plan.m_get("seed_step") / 100.0
            family = Champion_Variants(champion, int(plan.m_get("seeds")), step, seed)
        if genome_path and Path(genome_path).is_file():
            own = EvolutionRunFolder(Path(genome_path).parent)
            family.append(own.m_read_file(Path(genome_path).name))
        family = [genome for genome in family if genome is not None]
        if not family:
            raise ValueError("no network to start from")
        if len(family) == 1:
            return family[0]
        mean = np.zeros(K.BAND_COUNT)
        judge = PopulationEvaluator(mean, mean + 1.0, rating=rating)
        judge.m_compile(family)
        count = int(plan.m_get("scenes"))
        batch = [part[:count].cpu() for part in train]
        batch[0] = batch[0].float()
        return family[int(np.argmin(judge.m_evaluate(*[part.numpy() for part in batch])))]
    except Exception:
        raise
    finally:
        pass


def Formant_Teacher_Answers(torch: Any, path: str, features: Any) -> Any:
    """Return what a stored GRU answers on every scene."""
    try:
        stored = torch.load(path, weights_only=False, map_location="cpu")  # our own file
        units = stored["head"]["weight"].shape[1]
        layers = sum(1 for name in stored["gru"] if name.startswith("weight_ih"))
        gru = torch.nn.GRU(K.BAND_COUNT, units, layers, batch_first=True).to(features.device)
        head = torch.nn.Linear(units, N.OUTPUT_COUNT).to(features.device)
        gru.load_state_dict(stored["gru"])
        head.load_state_dict(stored["head"])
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


def Formant_Genome_Links(genome: Any, inputs: int) -> tuple[list[int], np.ndarray]:
    """Return the app's node order and a mask of the genome's enabled links."""
    try:
        order = Population_Node_Order(genome, N.OUTPUT_COUNT)
        slot = {key: index for index, key in enumerate(order)}
        mask = np.zeros((len(order), inputs + len(order)), dtype=bool)
        for (source, target), link in genome.connections.items():
            if link.enabled and target in slot and (source < 0 or source in slot):
                column = -source - 1 if source < 0 else inputs + slot[source]
                mask[slot[target], column] = True
        return order, mask
    except Exception as exc:
        raise ValueError(f"cannot read genome links: {exc}") from exc
    finally:
        pass


def Formant_Tuned_Genome(
    genome: Any, order: list[int], weights: np.ndarray, bias: np.ndarray, leak: np.ndarray
) -> Any:
    """Return a copy of the genome carrying gradient-tuned weights, biases and time constants."""
    try:
        tuned = copy.deepcopy(genome)
        slot = {key: index for index, key in enumerate(order)}
        inputs = weights.shape[1] - len(order)
        for (source, target), link in tuned.connections.items():
            if link.enabled and target in slot and (source < 0 or source in slot):
                column = -source - 1 if source < 0 else inputs + slot[source]
                link.weight = float(weights[slot[target], column])
        for key, index in slot.items():
            tuned.nodes[key].bias = float(bias[index])
            tuned.nodes[key].time_constant = float(1.0 / leak[index])
        return tuned
    except Exception as exc:
        raise ValueError(f"cannot store tuned values: {exc}") from exc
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
