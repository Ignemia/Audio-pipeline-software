"""Puts four specialists side by side, complete and unchanged, into one network."""

import copy
import math
from typing import Any

import numpy as np

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.population_evaluator.utils import Population_Node_Layers
from tools.vad_training.specialist_readout import SpecialistReadout


class SpecialistJoiner:
    """Every neuron keeps its layer, so each part sees the same moments as it did alone.

    Each specialist's answer becomes a hidden neuron. Behind them stand the three neurons of
    SpecialistReadout, then the usual fourteen outputs.
    """

    @staticmethod
    def s_Join(parts: dict[VoiceKind, Any], setting: dict[str, float], bands: np.ndarray) -> Any:
        """Return one network; bands are the ten fixed resonance outputs, within -1 and 1."""
        try:
            missing = [kind.name.lower() for kind in VoiceKind if kind not in parts]
            if missing:
                raise ValueError(f"no network yet for {', '.join(missing)}")
            whole = copy.deepcopy(parts[VoiceKind.SPEECH])
            pattern = GeneGates.s_Plain(copy.deepcopy(next(iter(whole.connections.values()))))
            blank = GeneGates.s_Plain(copy.deepcopy(whole.nodes[N.OPEN]))
            whole.nodes, whole.connections, whole.fitness = {}, {}, None
            whole.layer_plan = {}
            ends = {kind: SpecialistJoiner.s_Take(whole, parts[kind]) for kind in VoiceKind}

            def Neuron(key: int, bias: float) -> int:
                """Add a neuron without memory."""
                node = copy.deepcopy(blank)
                node.key, node.bias, node.time_constant = key, bias, 1.0
                whole.nodes[key] = node
                return key

            def Link(source: int, target: int, weight: float) -> bool:
                """Add a link."""
                link = copy.deepcopy(pattern)
                link.key, link.enabled, link.weight = (source, target), True, weight
                whole.connections[link.key] = link
                return True

            hold, voices = setting[SpecialistReadout.NOISE], SpecialistReadout.VOICES
            gain, tell = SpecialistReadout.OPEN_GAIN, SpecialistReadout.KIND_GAIN
            last = max(whole.layer_plan.values()) + 1
            Neuron(N.OPEN, gain * (len(voices) - 1.0))
            Link(ends[VoiceKind.NONE], N.OPEN, -gain * hold)
            for kind in voices:
                heard = Neuron(max(whole.nodes) + 1, math.atanh(hold))
                whole.layer_plan[heard] = last
                Link(ends[kind], heard, setting[SpecialistReadout.s_Name(kind)])
                Link(heard, N.OPEN, gain)
                Link(heard, Neuron(int(kind), -tell * hold), tell)
            for place, value in enumerate(bands):
                Neuron(N.BAND_FIRST + place, float(np.arctanh(np.clip(value, -0.999, 0.999))))
            for number, link in enumerate(whole.connections.values()):
                link.innovation = -number - 1
            if len(whole.nodes) > N.MAX_NODES or last + 2 > N.MAX_LAYERS:
                raise ValueError(
                    f"{len(whole.nodes)} neurons in {last + 2} layers; the app takes "
                    f"{N.MAX_NODES} in {N.MAX_LAYERS}"
                )
            return whole
        except Exception as exc:
            raise ValueError(f"specialists cannot be joined: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Frame(whole: Any) -> tuple[set[int], set[int]]:
        """Return what makes a voice override noise: neurons, and the answers they listen to.

        The first set holds the outputs and the neurons between them and the answers. Nothing that
        leads into those may change; the answers themselves may, but have to stay.
        """
        try:
            kinds = {int(kind) for kind in SpecialistReadout.VOICES}
            heard = {source for source, target in whole.connections if target in kinds}
            asked = {source for source, target in whole.connections
                     if target in heard or target == N.OPEN}
            return set(range(N.OUTPUT_COUNT)) | heard, asked - heard
        except Exception as exc:
            raise ValueError(f"not a joined network: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Restore(version: Any, whole: Any) -> Any:
        """Give a smaller version exactly the frame of the whole network; returns it."""
        try:
            fixed, _ = SpecialistJoiner.s_Frame(whole)
            for ends in [ends for ends in version.connections if ends[1] in fixed]:
                del version.connections[ends]
            for ends, link in whole.connections.items():
                if ends[1] in fixed:
                    version.connections[ends] = copy.deepcopy(link)
            for key in fixed:
                version.nodes[key] = copy.deepcopy(whole.nodes[key])
            return version
        except Exception as exc:
            raise ValueError(f"the frame cannot be restored: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Take(whole: Any, part: Any) -> int:
        """Copy a specialist into the whole network; returns the number of its answer."""
        try:
            layers = Population_Node_Layers(part, N.OUTPUT_COUNT)
            kept = sorted(key for key in part.nodes if key >= N.OUTPUT_COUNT) + [N.OPEN]
            first = max(GenomeEditor.NEW_NODE_FIRST, *(key + 1 for key in (0, *whole.nodes)))
            names = {key: first + place for place, key in enumerate(kept)}
            for key, fresh in names.items():
                node = copy.deepcopy(part.nodes[key])
                node.key = fresh
                whole.nodes[fresh], whole.layer_plan[fresh] = node, layers[key]
            for (source, target), link in part.connections.items():
                if not link.enabled or target not in names:
                    continue
                if source >= 0 and source not in names:  # an output without a meaning here
                    continue
                copied = copy.deepcopy(link)
                copied.key = (names.get(source, source), names[target])
                whole.connections[copied.key] = copied
            return names[N.OPEN]
        except Exception:
            raise
        finally:
            pass
