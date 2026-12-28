"""Turns a neat-python genome into the app's network arrays."""

from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import SpeechNetworkWeights
from tools.app_log import AppLog
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.neuron_price import NeuronPrice

SMALL_NEURONS: int = 48  # networks up to this size never need a run of their own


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
            mean, std, ranked, weights, bias, leak, output_count, (hold, reset, opened),
            NetworkShape.s_Lookback() if inputs == NetworkShape.s_Inputs() else (),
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


def Population_Size(genome: Any) -> dict[str, Any]:
    """Return the hidden neurons and the active connections of a genome, as the rating counts,
    and how every neuron is connected, for NeuronPrice.

    Every weight to a gate counts as a connection too, but not in the wiring. AnswerNeurons are
    left out.
    """
    try:
        free = set(getattr(genome, "answers", ())) & set(genome.nodes)  # cost nothing
        links = sum(GeneGates.s_Count(link) for ends, link in genome.connections.items()
                    if link.enabled and not free & set(ends))
        return {"neurons": len(genome.nodes) - N.OUTPUT_COUNT - len(free), "links": links,
                "wiring": NeuronPrice.s_Wiring(genome)}
    except Exception as exc:
        raise ValueError(f"cannot measure genome: {exc}") from exc
    finally:
        pass


def Population_Outliers(genomes: list[Any]) -> np.ndarray:
    """Return which networks are far larger than most: they get a run of their own.

    All networks of one run are filled up to the size of the largest, so a single large one
    would slow down all others.
    """
    try:
        sizes = np.array([len(genome.nodes) for genome in genomes])
        return np.asarray(sizes > max(SMALL_NEURONS, 2.0 * float(np.median(sizes))))
    except Exception as exc:
        raise ValueError(f"networks cannot be compared: {exc}") from exc
    finally:
        pass


def Population_Trained_Values(genome: Any) -> int:
    """Count links, also those to gates, biases and time constants of a genome."""
    try:
        links = sum(GeneGates.s_Count(link) for link in genome.connections.values() if link.enabled)
        return links + 2 * len(genome.nodes)
    except Exception as exc:
        return AppLog.s_Handled(exc, N.MAX_NODES * N.MAX_NODES)
    finally:
        pass


def Population_Answer_Rows(
    genomes: list[Any], valid: np.ndarray, outputs: int
) -> np.ndarray | None:
    """Return in which rows the trait neurons of every network are, (genomes, 3); None when no
    network has them. A row counts the outputs first, then the hidden neurons.
    """
    try:
        rows = np.zeros((len(genomes), len(AnswerNeurons.KEYS)), dtype=np.int64)
        found = False
        for place, genome in enumerate(genomes):
            keys = getattr(genome, "answers", ())
            if not keys or not valid[place] or any(key not in genome.nodes for key in keys):
                continue
            order = Population_Node_Order(genome, outputs)
            hidden = len(order) - outputs
            at = [order.index(key) for key in keys]
            found_rows = [outputs + one if one < hidden else one - hidden for one in at]
            missing = rows.shape[1] - len(found_rows)  # noise: its third is never weighed
            rows[place] = found_rows + found_rows[:1] * missing
            found = True
        return rows if found else None
    except Exception as exc:
        raise ValueError(f"the trait neurons cannot be found: {exc}") from exc
    finally:
        pass


def Population_Job_Values(on: Any, groups: Any) -> np.ndarray:
    """Return how well every trait neuron does its job, (networks, 3) from 0 to 1.

    on is (networks, 3, groups) moments in which the neuron is on, groups as Rating_Groups.
    """
    try:
        held = groups.sum(dim=(1, 2)).cpu().numpy()
        counts = on.cpu().numpy().astype(np.float64)
        roles = AnswerNeurons.ROLES[: None if held[0] > 0 else 2]  # noise sound: no third
        return np.stack([AnswerNeurons.s_Job(role, counts[:, place], held)
                         for place, role in enumerate(roles)], axis=1)
    except Exception as exc:
        raise ValueError(f"the jobs cannot be weighed: {exc}") from exc
    finally:
        pass
