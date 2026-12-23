"""Turns a neat-python genome into the app's network arrays."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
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
        weights, hold, reset = np.zeros((3, len(order), inputs + len(order)))
        for (source, target), link in genome.connections.items():
            if not link.enabled or target not in slot:
                continue
            column = -source - 1 if source < 0 else inputs + slot.get(source, -1)
            if source >= 0 and source not in slot:
                continue
            weights[slot[target], column] = link.weight
            hold[slot[target], column], reset[slot[target], column] = GeneGates.s_Of(link)
        bias = np.array([genome.nodes[key].bias for key in order])
        leak = np.array([1.0 / max(1.0, genome.nodes[key].time_constant) for key in order])
        ranked = np.array([layers[key] for key in order])
        opened = np.array([GeneGates.s_Bias(genome.nodes[key]) for key in order])
        opened[~reset.any(axis=1)] = 0.0  # a neuron without that gate has no such value
        return SpeechNetworkWeights(
            mean, std, ranked, weights, bias, leak, output_count, (hold, reset, opened)
        )
    except Exception as exc:
        raise ValueError(f"cannot convert genome: {exc}") from exc
    finally:
        pass


def Population_Gates(
    networks: list[SpeechNetworkWeights | None], inputs: int, size: int, outputs: int
) -> tuple[np.ndarray, ...]:
    """Pack the neurons that have gates for PopulationEvaluator; empty when there are none.

    Returns the links (genomes, 3 x most gated neurons, inputs + size): those that carry the past
    into the value, those to the hold gate and those to the reset gate. Then per gated neuron its
    row, hold bias, reset bias, leak and whether it has each gate. Outputs are the first rows.
    """
    try:
        found = [
            np.flatnonzero(net.m_hold.any(axis=1) | net.m_reset.any(axis=1))
            if net is not None else np.zeros(0, dtype=np.intp) for net in networks
        ]
        most = max((nodes.shape[0] for nodes in found), default=0)
        if not most:
            return ()
        count = len(networks)
        links = np.zeros((count, 3, most, inputs + size), dtype=np.float32)
        rows = np.zeros((count, most, 1), dtype=np.int64)
        hold_bias, reset_bias, leak, has_hold, has_reset = np.zeros(
            (5, count, most, 1), dtype=np.float32
        )
        for index, (net, nodes) in enumerate(zip(networks, found, strict=True)):
            if net is None or not nodes.shape[0]:
                continue
            total, used = net.m_layers.shape[0], slice(0, nodes.shape[0])
            place = (np.arange(total) + outputs) % total  # row of a node: outputs come first
            columns = np.concatenate([np.arange(inputs), inputs + place])
            back = np.ones((nodes.shape[0], inputs + total), dtype=bool)
            back[:, :inputs] = False
            back[:, inputs:] = net.m_layers[None, :] >= net.m_layers[nodes, None]
            for kind, matrix in enumerate((net.m_weights[nodes] * back, net.m_hold[nodes],
                                           net.m_reset[nodes])):
                links[index, kind, used, :][:, columns] = matrix
            own = np.minimum(net.m_leak[nodes], N.GATED_LEAK_MAX)
            rows[index, used, 0] = place[nodes]
            hold_bias[index, used, 0] = np.log((1.0 - own) / own)
            reset_bias[index, used, 0] = net.m_reset_bias[nodes]
            leak[index, used, 0] = net.m_leak[nodes]
            has_hold[index, used, 0] = net.m_hold[nodes].any(axis=1)
            has_reset[index, used, 0] = net.m_reset[nodes].any(axis=1)
        packed = links.reshape(count, 3 * most, inputs + size)
        return packed, rows, hold_bias, reset_bias, leak, has_hold, has_reset
    except Exception as exc:
        raise ValueError(f"gates cannot be packed: {exc}") from exc
    finally:
        pass


def Population_Size(genome: Any) -> dict[str, int]:
    """Return the hidden neurons and the active connections of a genome, as the rating counts.

    Every weight to a gate counts as a connection too.
    """
    try:
        links = sum(GeneGates.s_Count(link) for link in genome.connections.values() if link.enabled)
        return {"neurons": len(genome.nodes) - N.OUTPUT_COUNT, "links": links}
    except Exception as exc:
        raise ValueError(f"cannot measure genome: {exc}") from exc
    finally:
        pass


def Population_Trained_Values(genome: Any) -> int:
    """Count links, also those to gates, biases and time constants of a genome."""
    try:
        links = sum(GeneGates.s_Count(link) for link in genome.connections.values() if link.enabled)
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
