"""Loss and genome handling scoped to FormantGradientTrainer."""

import copy
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Node_Order

WEIGHT_LIMIT: float = 8.0
BIAS_LIMIT: float = 6.0
TIME_CONSTANT_MAX: float = 60.0
SOFT_OPEN_HOPS: int = 10


def Formant_Gradient_Loss(
    torch: Any, outputs: Any, truth: Any, targets: Any, hard: bool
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
        wanted = targets[:, None, :]
        use = torch.isfinite(wanted) & speech[:, :, None]
        error = (outputs[:, burn:, 1:] - torch.nan_to_num(wanted)) ** 2
        loss = loss + K.BAND_LOSS_WEIGHT * (error * use).sum() / use.sum().clamp(min=1)
        quiet = ~truth.any(dim=1)
        if bool(quiet.any()):
            if hard:
                now = logit[quiet] > 0.0
                opened = (now[:, 1:] & now[:, :-1]).any(dim=1).float()
            else:
                opened = torch.sigmoid(logit[quiet]).topk(SOFT_OPEN_HOPS, dim=1).values.mean(1)
            loss = loss + K.OPEN_PENALTY * opened.mean()
        return loss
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
