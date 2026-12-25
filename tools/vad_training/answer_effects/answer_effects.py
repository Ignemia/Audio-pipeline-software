"""Takes out of a network what its answers miss least."""

import math
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolved_torch_network import EvolvedTorchNetwork
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.hybrid_breeder import HybridBreeder
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.network_simplifier import NetworkSimplifier


class AnswerEffects:
    """Knows for every neuron and link how far the answers move without it.

    What goes is replaced by its average: that is added to the bias of whoever listened. Without
    it a neuron that is nearly constant would shift everything behind it when it goes, and a
    network loses whole answers. The weight alone says little about either.
    """

    COPIES: int = 12  # estimates of the effect, side by side
    SCENES: int = 48
    HOPS: int = 300

    def __init__(self, torch: Any, genome: Any, features: Any, device: Any) -> None:
        """Measure a network on some of the scenes in (scenes, hops, inputs)."""
        try:
            pick = torch.randperm(features.shape[0])[: self.SCENES]
            heard = features[pick.to(features.device), : self.HOPS].to(device).float()
            network = EvolvedTorchNetwork(
                torch, [genome] * self.COPIES, NetworkShape.s_Inputs(), device
            )
            burn = min(K.BURN_IN_HOPS, heard.shape[1] // 2)
            self.__m_genome: Any = genome
            self.__m_average, self.__m_links, self.__m_neurons = network.m_effects(
                heard, N.BAND_FIRST, burn
            )
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize AnswerEffects: {exc}") from exc
        finally:
            pass

    def m_smaller(self, neurons: float, links: float, fixed: set[int], kept: set[int]) -> Any:
        """Return a copy without these shares of its neurons and then of its links.

        Nothing that leads into a fixed neuron goes, and no kept neuron; neither count.
        """
        try:
            child = HybridBreeder.s_Copy(self.__m_genome)
            free = [key for key in child.nodes if key not in fixed | kept]
            free.sort(key=lambda key: self.__m_neurons[key])
            gone = set(free[: round(neurons * len(free))])
            for ends, link in child.connections.items():
                if ends[0] in gone and ends[1] not in gone:
                    for name in (GeneGates.VALUE, *GeneGates.KINDS):
                        self.__m_settle(child, ends, link, name)
            NetworkSimplifier.s_Drop(child, gone)
            strengths = [place for place in self.__m_links
                         if place[0] in child.connections and place[0][1] not in fixed]
            strengths.sort(key=lambda place: self.__m_links[place])
            for ends, name in strengths[: round(links * len(strengths))]:
                link = child.connections[ends]
                self.__m_settle(child, ends, link, name)
                setattr(link, name, 0.0)
                if not link.weight and not any(GeneGates.s_Of(link)):
                    del child.connections[ends]
            child.fitness = None
            return child
        except Exception as exc:
            raise ValueError(f"no smaller version: {exc}") from exc
        finally:
            pass

    def __m_settle(self, genome: Any, ends: tuple[int, int], link: Any, name: str) -> bool:
        """Add what a strength brings on average to the bias it leads into."""
        try:
            shift = getattr(link, name, 0.0) * self.__m_average[ends[0]]
            node, most = genome.nodes[ends[1]], EvolvedTorchNetwork.BIAS_LIMIT
            if not link.enabled or not shift:
                return False
            if name == GeneGates.VALUE:
                node.bias = min(most, max(-most, node.bias + shift))
            elif name == GeneGates.RESET:
                node.reset_bias = min(most, max(-most, GeneGates.s_Bias(node) + shift))
            else:
                hold = EvolvedTorchNetwork.s_HoldBias(1.0 / max(1.0, node.time_constant))
                longest = EvolvedTorchNetwork.TIME_CONSTANT_MAX
                node.time_constant = min(longest, 1.0 + math.exp(min(most, hold + shift)))
            return True
        except Exception:
            raise
        finally:
            pass
