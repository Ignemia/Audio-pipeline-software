"""Cuts the best network of all down to the one answer a specialist gives."""

import copy
from typing import Any

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.population_evaluator.utils import Population_Node_Layers


class SpecialistFounder:
    """The answer stands at the output that opens; whatever does not lead to it is removed.

    Outputs without links stay as empty places, so every tool can still read the network, and
    evolution gives them no links either.
    """

    BOTH: float = 2.0  # strength of the links from the two old outputs to a voice's answer
    MARGIN: float = -1.0  # so that one of the two alone is not enough

    @staticmethod
    def s_Make(best: Any, kind: VoiceKind) -> Any:
        """Return a network whose first output answers "is this my sound?".

        Noise starts from the output that opens, turned round. The outputs that name a voice mean
        nothing while there is only noise, so a voice starts from two of them: yes when the gate
        would open and this voice is named. Links that read any other output are lost.
        """
        try:
            made = copy.deepcopy(best)
            layers = Population_Node_Layers(best, N.OUTPUT_COUNT)
            made.layer_plan = {key: at for key, at in layers.items() if key >= N.OUTPUT_COUNT}
            blank = GeneGates.s_Plain(copy.deepcopy(best.nodes[N.OPEN]))
            blank.bias, blank.time_constant = 0.0, 1.0
            first = max(GenomeEditor.NEW_NODE_FIRST, *(key + 1 for key in best.nodes))
            names = {N.OPEN: N.OPEN}
            if kind != VoiceKind.NONE:
                names = {N.OPEN: first, int(kind): first + 1}
            links = {}
            for (source, target), link in made.connections.items():
                if link.enabled and all(end in names or not 0 <= end < N.OUTPUT_COUNT
                                        for end in (source, target)):
                    link.key = (names.get(source, source), names.get(target, target))
                    links[link.key] = link
            pattern = next(iter(links.values()))
            for old, fresh in names.items():
                made.nodes[fresh] = copy.deepcopy(best.nodes[old])
                made.nodes[fresh].key = fresh
            for key in set(range(N.OUTPUT_COUNT)) - set(names.values()):
                made.nodes[key] = copy.deepcopy(blank)
                made.nodes[key].key = key
            made.connections, made.fitness = links, None
            if kind == VoiceKind.NONE:
                SpecialistFounder.s_Turn(made)
            else:
                made.nodes[N.OPEN].bias = SpecialistFounder.MARGIN
                for fresh in names.values():
                    link = GeneGates.s_Plain(copy.deepcopy(pattern))
                    link.key, link.weight = (fresh, N.OPEN), SpecialistFounder.BOTH
                    links[link.key] = link
                    made.layer_plan[fresh] = layers[N.OPEN]
            for number, link in enumerate(links.values()):
                link.innovation = -number - 1
            unheard = {key for key in made.nodes if key >= N.OUTPUT_COUNT}
            NetworkSimplifier.s_Drop(made, unheard - SpecialistFounder.s_Useful(made))
            return made
        except Exception as exc:
            raise ValueError(f"no specialist can be made: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Single(genome: Any) -> Any:
        """Empty every output but the one that opens, and drop what leads nowhere; returns it."""
        try:
            for ends in [ends for ends in genome.connections
                         if any(N.OPEN < end < N.OUTPUT_COUNT for end in ends)]:
                del genome.connections[ends]
            for key in range(N.OPEN + 1, N.OUTPUT_COUNT):
                genome.nodes[key].bias = 0.0
            unheard = {key for key in genome.nodes if key >= N.OUTPUT_COUNT}
            NetworkSimplifier.s_Drop(genome, unheard - SpecialistFounder.s_Useful(genome))
            return genome
        except Exception as exc:
            raise ValueError(f"outputs cannot be emptied: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Turn(genome: Any) -> bool:
        """Turn the answer round: every yes becomes a no, and nothing else changes."""
        try:
            genome.nodes[N.OPEN].bias *= -1.0
            for (source, target), link in genome.connections.items():
                if (source == N.OPEN) != (target == N.OPEN):  # its own past turns with it
                    link.weight *= -1.0
                if source == N.OPEN:  # a gate that reads the answer must hear what it heard
                    GeneGates.s_Change(link, lambda value: -value)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Useful(genome: Any) -> set[int]:
        """Return the hidden neurons from which a path leads to the answer."""
        try:
            useful, fresh = {N.OPEN}, {N.OPEN}
            while fresh:
                fresh = {source for source, target in genome.connections
                         if target in fresh and source >= 0} - useful
                useful |= fresh
            return useful - {N.OPEN}
        except Exception:
            raise
        finally:
            pass
