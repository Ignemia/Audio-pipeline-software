"""Copies a GRU into a network of gated neurons and back."""

import copy
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.gru_converter.utils import (
    GATES,
    Gru_Influence,
    Gru_Parts,
    Gru_Relu,
    Gru_Watch,
)
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Node_Layers


class GruConverter:
    """A GRU unit and a neuron with both gates do the same.

    So a GRU becomes such a network without loss. The way back is nearly exact: a GRU has only two
    layers of memory units, and only links between them carry the present.
    """

    PASS: float = 0.05  # units that hand a band on use the straight part of tanh
    LEVEL: float = 1.25  # tanh(1.25 x) is close to x for an output
    SHUT: float = 5.0  # a gate with this bias is as good as open or closed
    GATE: float = 2.0  # of "own sound" to the gate, as GruStack makes its gate

    @staticmethod
    def s_ToEvolved(
        stored: dict[str, Any], pattern: Any, sound: np.ndarray, units: tuple[int, ...] = ()
    ) -> Any:
        """Return the GRU as a network; pattern only lends its genes.

        PyTorch puts a second bias inside the reset gate, which neurons do not have: it is added
        with the mean opening of that gate, measured on sound. units: how many of each layer's
        most important units are copied (default: all).
        """
        try:
            seen, layers = Gru_Watch(stored, sound), Gru_Parts(stored)
            influence = Gru_Influence(stored, [one[1] for one in seen])
            genome = GenomeEditor.s_Blank(pattern)
            link_gene = GeneGates.s_Plain(copy.deepcopy(next(iter(pattern.connections.values()))))
            # pairs of neuron and unit
            before = [(-band - 1, band) for band in range(NetworkShape.s_Inputs())]
            following = GenomeEditor.NEW_NODE_FIRST
            for place, (inward, own, bias_in, bias_own) in enumerate(layers):
                count = units[place] if units else own.shape[1]
                chosen = np.sort(np.argsort(-influence[place])[:count])
                mine = [(following + number, int(unit)) for number, unit in enumerate(chosen)]
                following += len(mine)
                bias = bias_in + bias_own * np.stack(
                    [np.ones(own.shape[1]), np.ones(own.shape[1]), seen[place][0]]
                )
                for key, unit in mine:
                    node = GeneGates.s_Plain(copy.deepcopy(pattern.nodes[0]))
                    node.key, node.bias = key, GruConverter.s_Limited(bias[2, unit])
                    node.time_constant = float(
                        1.0 + np.exp(np.clip(bias[1, unit], -4.5, np.log(GenomeEditor.MEMORY_LIMIT
                                                                         - 1.0)))
                    )
                    node.reset_bias = GruConverter.s_Limited(bias[0, unit])
                    genome.nodes[key], genome.layer_plan[key] = node, place
                    for sources, weights in ((before, inward), (mine, own)):
                        for source, column in sources:
                            GruConverter.s_Link(
                                genome, link_gene, (source, key), weights[:, unit, column]
                            )
                before = mine
            head, bias = (
                stored["head"][name].detach().cpu().numpy() for name in ("weight", "bias")
            )
            traits = int(stored.get("traits") or 0)
            if traits:
                rows = head[1 : 1 + traits], bias[1 : 1 + traits]
                told = np.tanh(seen[-1][2] @ rows[0].T + rows[1])  # what the trait units say
                GruConverter.s_Goals(
                    genome, link_gene, before, rows, len(layers), Gru_Relu(told[..., 1:]))
            for output in range(0 if traits else N.OUTPUT_COUNT):
                genome.nodes[output].bias = GruConverter.s_Limited(bias[output])
                for source, column in before:
                    GruConverter.s_Link(
                        genome, link_gene, (source, output), (0.0, 0.0, head[output, column])
                    )
            return genome
        except Exception as exc:
            raise ValueError(f"GRU cannot be copied: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Goals(
        genome: Any, link_gene: Any, before: list[tuple[int, int]],
        head: tuple[np.ndarray, np.ndarray], layer: int, lines: tuple[np.ndarray, np.ndarray],
    ) -> bool:
        """Make every trait unit its own goal neuron; the gate hears them alone. Return True.

        head holds the rows and biases of the trait units, "own sound" first. The gate of such a
        GRU is own less what the others refuse. Neurons cannot leave out what is below zero, so
        lines tells the slope and height that come closest to that for every refusing unit.
        """
        try:
            weights, biases = head
            genome.answers = AnswerNeurons.KEYS[: len(biases)]
            slopes, heights = lines
            for place, key in enumerate(genome.answers):
                node = GeneGates.s_Plain(copy.deepcopy(genome.nodes[N.OPEN]))
                node.key, node.time_constant = key, 1.0
                node.bias = GruConverter.s_Limited(biases[place])
                genome.nodes[key], genome.layer_plan[key] = node, layer
                for source, column in before:
                    GruConverter.s_Link(
                        genome, link_gene, (source, key), (0.0, 0.0, weights[place, column]))
                GruConverter.s_Link(
                    genome, link_gene, (key, N.OPEN),
                    (0.0, 0.0, GruConverter.GATE * (-slopes[place - 1] if place else 1.0)))
            for output in range(N.OUTPUT_COUNT):
                genome.nodes[output].bias = 0.0
            genome.nodes[N.OPEN].bias = GruConverter.s_Limited(-GruConverter.GATE * sum(heights))
            return True
        except Exception as exc:
            raise ValueError(f"the trait units cannot be copied: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_FromEvolved(torch: Any, genome: Any) -> dict[str, Any]:
        """Return a network as the values of a GRU with two layers, no larger than needed.

        The first layer hands the bands on and holds a copy of every neuron, whose links within
        one step arrive one step late. The second one repeats the outputs and all neurons behind
        the first hidden layer, with bands and first layer in time.
        """
        try:
            depth = Population_Node_Layers(genome, N.OUTPUT_COUNT)
            keys = sorted(depth)
            first = {key: NetworkShape.s_Inputs() + place for place, key in enumerate(keys)}
            late = [key for key in keys if key < N.OUTPUT_COUNT or depth[key] >= 1]
            second = {key: place for place, key in enumerate(late)}
            units = NetworkShape.s_Inputs() + len(keys)
            inward = [np.zeros((GATES, units, size)) for size in (NetworkShape.s_Inputs(), units)]
            own = [np.zeros((GATES, units, units)) for _ in range(2)]
            bias = [np.zeros((GATES, units)) for _ in range(2)]
            for band in range(NetworkShape.s_Inputs()):
                inward[0][2, band, band], bias[0][1, band] = GruConverter.PASS, -GruConverter.SHUT
            has_hold, has_reset = GeneGates.s_Neurons(genome)
            for layer, places in enumerate((first, second)):
                for key, unit in places.items():
                    node = genome.nodes[key]
                    most = N.GATED_LEAK_MAX if key in has_hold else 1.0 - 1e-6
                    leak = min(most, 1.0 / max(1.0, node.time_constant))
                    hold = np.log((1.0 - leak) / leak)
                    if key not in has_hold:
                        hold = max(-GruConverter.SHUT, hold)
                    opened = GeneGates.s_Bias(node) if key in has_reset else GruConverter.SHUT
                    bias[layer][:, unit] = opened, hold, node.bias
            for (source, target), link in genome.connections.items():
                if not link.enabled or target not in first or (source >= 0 and source not in first):
                    continue
                hold, reset = GeneGates.s_Of(link)
                strengths = np.array([reset, hold, link.weight])
                if source < 0:
                    band = -source - 1
                    inward[0][:, first[target], band] += strengths
                    if target in second:
                        inward[1][:, second[target], band] += strengths / GruConverter.PASS
                    continue
                own[0][:, first[target], first[source]] += strengths
                if target in second and source in second:
                    own[1][:, second[target], second[source]] += strengths
                elif target in second:
                    inward[1][:, second[target], first[source]] += strengths
            gru: dict[str, Any] = {}
            for layer in range(2):
                for name, value in (("weight_ih", inward[layer]), ("weight_hh", own[layer]),
                                    ("bias_ih", bias[layer]), ("bias_hh", 0.0 * bias[layer])):
                    flat = np.concatenate(list(value)).astype(np.float32)
                    gru[f"{name}_l{layer}"] = torch.from_numpy(flat)
            head = np.zeros((N.OUTPUT_COUNT, units), dtype=np.float32)
            for output in range(N.OUTPUT_COUNT):
                head[output, second[output]] = GruConverter.LEVEL
            return {"gru": gru, "head": {
                "weight": torch.from_numpy(head), "bias": torch.zeros(N.OUTPUT_COUNT),
            }}
        except Exception as exc:
            raise ValueError(f"network cannot become a GRU: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Beside(torch: Any, parts: list[dict[str, Any]], shares: np.ndarray) -> dict[str, Any]:
        """Return one GRU in which several work side by side without hearing each other.

        shares is (parts, outputs): how much each one says about an output.
        """
        try:
            gru: dict[str, Any] = {}
            for name in parts[0]["gru"]:
                blocks = []
                for gate in range(GATES):
                    pieces = [part["gru"][name].chunk(GATES)[gate] for part in parts]
                    joined = pieces[0].dim() == 1 or name == "weight_ih_l0"
                    blocks.append(torch.cat(pieces) if joined else torch.block_diag(*pieces))
                gru[name] = torch.cat(blocks)
            weight = torch.from_numpy(shares.astype(np.float32)).to(parts[0]["head"]["weight"])
            heads = [part["head"] for part in parts]
            extra = {name: value for part in parts for name, value in part.items()}
            return {**extra, "gru": gru, "head": {
                "weight": torch.cat([weight[place][:, None] * head["weight"]
                                     for place, head in enumerate(heads)], dim=1),
                "bias": sum(weight[place] * head["bias"] for place, head in enumerate(heads)),
            }}
        except Exception as exc:
            raise ValueError(f"GRUs cannot be joined: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Limited(value: float, limit: float = GenomeEditor.BIAS_LIMIT) -> float:
        """Return a value within the limits evolution has."""
        try:
            return float(min(limit, max(-limit, value)))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Link(genome: Any, gene: Any, ends: tuple[int, int], strengths: Any) -> bool:
        """Add a link with its strengths to the reset gate, the hold gate and the value."""
        try:
            link = copy.copy(gene)
            reset, hold, weight = (
                GruConverter.s_Limited(value, GenomeEditor.WEIGHT_LIMIT) for value in strengths
            )
            link.key, link.enabled, link.weight = ends, True, weight
            link.innovation = -len(genome.connections) - 1
            GeneGates.s_Set(link, hold, reset)
            genome.connections[ends] = link
            return True
        except Exception:
            raise
        finally:
            pass
