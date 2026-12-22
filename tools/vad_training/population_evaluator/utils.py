"""Turns a neat-python genome into the app's network arrays."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.training_rating.utils import SPEECH_FOUND, WHISPER_HEARD, WHISPER_HOPS


def Population_Node_Layers(genome: Any, output_count: int) -> dict[int, int]:
    """Give every node a layer: hidden nodes by their longest forward path, outputs last.

    Links into the same or an earlier layer are memory (previous hop). A network that was built
    with a number of layers carries a plan for its neurons; only later neurons follow their links.
    The depth is capped, so loops end.
    """
    try:
        hidden = [key for key in genome.nodes if key >= output_count]
        links = [key for key, link in genome.connections.items() if link.enabled]
        plan = getattr(genome, "layer_plan", None) or {}
        layers = {key: plan.get(key, 0) for key in hidden}
        deepest = max(K.FREE_HIDDEN_LAYERS - 1, *layers.values()) if layers else 0
        for _ in range(len(hidden)):
            before = dict(layers)
            for source, target in links:
                forward = source in layers and target in layers and source != target
                forward = forward and target not in plan
                if forward and layers[target] <= layers[source] < deepest:
                    layers[target] = layers[source] + 1
            if layers == before:
                break
        last = max(layers.values()) + 1 if layers else 0
        layers.update(dict.fromkeys(range(output_count), last))
        return layers
    except Exception as exc:
        raise ValueError(f"cannot layer genome: {exc}") from exc
    finally:
        pass


def Population_Node_Order(genome: Any, output_count: int) -> list[int]:
    """Return the genome's node keys in the app's order: by layer, outputs last by their number."""
    try:
        layers = Population_Node_Layers(genome, output_count)
        return sorted(layers, key=lambda key: (layers[key], key < output_count, key))
    except Exception as exc:
        raise ValueError(f"cannot order genome: {exc}") from exc
    finally:
        pass


def Population_Genome_Weights(
    genome: Any, mean: np.ndarray, std: np.ndarray, output_count: int
) -> SpeechNetworkWeights:
    """Build the app's validated network from a genome (input keys are -1, -2, ...)."""
    try:
        inputs = mean.shape[0]
        layers = Population_Node_Layers(genome, output_count)
        order = Population_Node_Order(genome, output_count)
        slot = {key: index for index, key in enumerate(order)}
        weights = np.zeros((len(order), inputs + len(order)))
        for (source, target), link in genome.connections.items():
            if not link.enabled or target not in slot:
                continue
            column = -source - 1 if source < 0 else inputs + slot.get(source, -1)
            if source >= 0 and source not in slot:
                continue
            weights[slot[target], column] = link.weight
        bias = np.array([genome.nodes[key].bias for key in order])
        leak = np.array([1.0 / max(1.0, genome.nodes[key].time_constant) for key in order])
        ranked = np.array([layers[key] for key in order])
        return SpeechNetworkWeights(mean, std, ranked, weights, bias, leak, output_count)
    except Exception as exc:
        raise ValueError(f"cannot convert genome: {exc}") from exc
    finally:
        pass


def Population_Size(genome: Any) -> dict[str, int]:
    """Return the hidden neurons and the active connections of a genome, as the rating counts."""
    try:
        links = sum(1 for link in genome.connections.values() if link.enabled)
        return {"neurons": len(genome.nodes) - N.OUTPUT_COUNT, "links": links}
    except Exception as exc:
        raise ValueError(f"cannot measure genome: {exc}") from exc
    finally:
        pass


def Population_Trained_Values(genome: Any) -> int:
    """Count links, biases and time constants of a genome."""
    try:
        links = sum(1 for link in genome.connections.values() if link.enabled)
        return links + 2 * len(genome.nodes)
    except Exception:
        return N.MAX_NODES * N.MAX_NODES
    finally:
        pass


def Population_Whispers_Dropped(
    torch: Any, scores: Any, labels: np.ndarray, bands: np.ndarray
) -> Any:
    """Return the share of whispers every genome drops, counted like Rating_Whispers_Dropped.

    scores is (genomes, scenes, hops after the burn-in). A whisper is dropped when less than half
    of it is heard at the setting that finds 90 % of all speech.
    """
    try:
        truth = labels[:, -scores.shape[2] :]
        spoken = scores[:, torch.from_numpy(truth).to(scores.device)]
        if spoken.shape[1] == 0:
            return torch.zeros(scores.shape[0], device=scores.device)
        place = max(1, round((1.0 - SPEECH_FOUND) * spoken.shape[1]))
        threshold = spoken.kthvalue(place, dim=1).values
        shares = []
        for scene in np.flatnonzero(truth.any(axis=1) & ~np.isfinite(bands).any(axis=1)):
            edges = np.flatnonzero(np.diff(np.r_[0, truth[scene].astype(np.int8), 0]))
            heard = (scores[:, scene] > threshold[:, None]).float()
            for begin, end in zip(edges[::2], edges[1::2], strict=True):
                if end - begin >= WHISPER_HOPS:
                    shares.append(heard[:, begin:end].mean(dim=1))
        if not shares:
            return torch.zeros(scores.shape[0], device=scores.device)
        return (torch.stack(shares) < WHISPER_HEARD).float().mean(dim=0)
    except Exception as exc:
        raise ValueError(f"whispers cannot be counted: {exc}") from exc
    finally:
        pass


def Population_Speech_Found(torch: Any, scores: Any, labels: np.ndarray) -> Any:
    """Return how well every genome separates speech from the rest, like Formant_Activation_Auc.

    scores is (genomes, scenes, hops after the burn-in); 0.5 is guessing and 1 perfect.
    """
    try:
        truth = torch.from_numpy(labels[:, -scores.shape[2] :]).to(scores.device)
        spoken, other = scores[:, truth].contiguous(), scores[:, ~truth].contiguous()
        if spoken.shape[1] == 0 or other.shape[1] == 0:
            return torch.full((scores.shape[0],), 0.5, device=scores.device)
        order = other.sort(dim=1).values
        below = torch.searchsorted(order, spoken).double().mean(dim=1)
        level = torch.searchsorted(order, spoken, right=True).double().mean(dim=1)
        return ((below + level) / (2.0 * other.shape[1])).float()
    except Exception as exc:
        raise ValueError(f"speech cannot be compared: {exc}") from exc
    finally:
        pass
