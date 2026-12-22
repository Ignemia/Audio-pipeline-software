"""Loss and genome handling scoped to FormantGradientTrainer."""

import copy
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Node_Order
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import BAND_STRIDE, Rating_Band_Loss

WEIGHT_LIMIT: float = 8.0
BIAS_LIMIT: float = 6.0
TIME_CONSTANT_MAX: float = 60.0
SOFT_OPEN_HOPS: int = 10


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
        inward = gru["weight_ih_l0"].detach().cpu().numpy()
        hidden = inward.shape[0] // 3
        inputs = inward.shape[1]
        inward = inward[2 * hidden :]
        looped = gru["weight_hh_l0"].detach().cpu().numpy()[2 * hidden :]
        outward = head["weight"].detach().cpu().numpy()
        links = []
        for target in range(hidden):
            links += [[target, column, float(inward[target, column])] for column in range(inputs)]
            links += [
                [target, inputs + unit, float(looped[target, unit])] for unit in range(hidden)
            ]
        for row in range(outward.shape[0]):
            links += [
                [hidden + row, inputs + unit, float(outward[row, unit])] for unit in range(hidden)
            ]
        kept = []
        for node in range(hidden + outward.shape[0]):  # the strongest links of every node
            mine = sorted((x for x in links if x[0] == node), key=lambda x: -abs(x[2]))
            kept += mine[: max(3, round(0.4 * len(mine)))]
        return {
            "inputs": inputs,
            "outputs": outward.shape[0],
            "layers": [0] * hidden + [1] * outward.shape[0],
            "links": kept,
            "kind": "gru",
            "dev_auc": note["dev_auc"],
            "facts": note["facts"],
        }
    except Exception as exc:
        raise ValueError(f"cannot describe the GRU: {exc}") from exc
    finally:
        pass
