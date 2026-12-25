"""Puts four specialists side by side, complete and unchanged, into one network."""

import copy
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

    Each specialist's answer becomes a hidden neuron. Behind them stand the four neurons of
    SpecialistReadout, then the usual fourteen outputs. Specialists may look back differently far:
    the whole hears the bands once and the inputs of every such time once.
    """

    @staticmethod
    def s_Lookback(times: dict[VoiceKind, tuple[float, ...]]) -> tuple[float, ...]:
        """Return the lookback times that the joined network needs, each once."""
        try:
            return tuple(sorted({time for some in times.values() for time in some}))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Join(
        parts: dict[VoiceKind, Any], setting: dict[str, float], bands: np.ndarray,
        times: dict[VoiceKind, tuple[float, ...]] | None = None,
    ) -> Any:
        """Return one network; bands are the ten fixed resonance outputs, within -1 and 1.

        times are the lookback times of each specialist.
        """
        try:
            missing = [kind.name.lower() for kind in VoiceKind if kind not in parts]
            if missing:
                raise ValueError(f"no network yet for {', '.join(missing)}")
            whole = copy.deepcopy(parts[VoiceKind.SPEECH])
            pattern = GeneGates.s_Plain(copy.deepcopy(next(iter(whole.connections.values()))))
            blank = GeneGates.s_Plain(copy.deepcopy(whole.nodes[N.OPEN]))
            whole.nodes, whole.connections, whole.fitness = {}, {}, None
            whole.layer_plan = {}
            known = times or {}
            every = SpecialistJoiner.s_Lookback(known)
            ends = {
                kind: SpecialistJoiner.s_Take(
                    whole, parts[kind], tuple(every.index(time) for time in known.get(kind, ()))
                ) for kind in VoiceKind
            }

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

            level = SpecialistReadout.s_Level(setting[SpecialistReadout.SURE])
            voices = SpecialistReadout.VOICES
            gain, tell = SpecialistReadout.OPEN_GAIN, SpecialistReadout.KIND_GAIN
            last = max(whole.layer_plan.values()) + 1
            Neuron(N.OPEN, gain * (len(voices) - 1.0))
            shut = Neuron(max(whole.nodes) + 1, SpecialistReadout.NOISE_BIAS)
            whole.layer_plan[shut] = last
            Link(ends[VoiceKind.NONE], shut, SpecialistReadout.NOISE_GAIN)
            for kind in voices:
                sharp = setting[SpecialistReadout.s_Name(kind)]
                heard = Neuron(max(whole.nodes) + 1, -0.5 * sharp * level)
                whole.layer_plan[heard] = last + 1
                Link(ends[kind], heard, sharp)
                Link(shut, heard, -0.5 * sharp * level)
                Link(heard, N.OPEN, gain)
                Link(ends[kind], Neuron(int(kind), 0.0), tell)
            for place, value in enumerate(bands):
                Neuron(N.BAND_FIRST + place, float(np.arctanh(np.clip(value, -0.999, 0.999))))
            for number, link in enumerate(whole.connections.values()):
                link.innovation = -number - 1
            if len(whole.nodes) > N.MAX_NODES or last + 3 > N.MAX_LAYERS:
                raise ValueError(
                    f"{len(whole.nodes)} neurons in {last + 3} layers; the app takes "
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
            links = list(whole.connections)
            voices = {source for source, target in links if target in kinds}
            heard = {source for source, target in links if target == N.OPEN}
            shut = {source for source, target in links if target in heard} - voices
            noise = {source for source, target in links if target in shut}
            return set(range(N.OUTPUT_COUNT)) | heard | shut, voices | noise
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
    def s_Take(whole: Any, part: Any, places: tuple[int, ...] = ()) -> int:
        """Copy a specialist into the whole network; returns the number of its answer.

        places says for each of its lookback times which one of the whole network's that is.
        """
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
                band = -source - 1
                if band >= N.INPUT_COUNT:  # behind the bands: 32 inputs for each time
                    place, rest = divmod(band - N.INPUT_COUNT, 2 * N.INPUT_COUNT)
                    source = -(N.INPUT_COUNT * (1 + 2 * places[place]) + rest) - 1
                copied = copy.deepcopy(link)
                copied.key = (names.get(source, source), names[target])
                whole.connections[copied.key] = copied
            return names[N.OPEN]
        except Exception:
            raise
        finally:
            pass
