"""Puts the three trait neurons between a network and its gate."""

import random
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_settings import TrainingSettings


class AnswerWiring:
    """Only the trait neurons speak to the gate, each with its sign, and to nothing else. What
    another neuron or an input wanted to tell the gate goes to the trait neuron with the same
    effect.
    """

    PLACE: str = "answer_neurons"  # on neat's genome settings, so checkpoints carry it
    SETTING: str = "trait_jobs"
    LEAST: float = 0.1  # weight of a trait neuron's link to the gate
    HEARS: int = 2  # links that a trait neuron gets when it hears nothing

    @staticmethod
    def s_Prepare(
        members: list[Any], config: Any, settings: TrainingSettings, folder: Path,
        generation: int,
    ) -> float:
        """Wire the networks of a generation when their training has trait neurons; returns what
        the jobs of these count, 1 as much as all other points together.

        config is neat's genome settings. A training gets them when it begins: one that already
        runs without them goes on without them. The noise sound has no "refuses noise", as
        noise is its own sound.
        """
        try:
            weight = settings.m_get(AnswerWiring.SETTING) / 100.0
            used = (
                weight > 0.0 and NetworkShape.s_IsSingle()
                and (generation == 0 or hasattr(config, AnswerWiring.PLACE)))
            if not used:
                for member in members:
                    if getattr(member, "answers", ()):
                        member.answers = ()  # from now on they are neurons like all others
                return 0.0
            keys = AnswerWiring.s_Keys(folder)
            setattr(config, AnswerWiring.PLACE, keys)
            for member in members:
                AnswerWiring.s_Order(member, config, keys)
            return float(weight)
        except Exception as exc:
            raise ValueError(f"the trait neurons cannot be wired: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Keys(folder: Path) -> tuple[int, ...]:
        """Return the trait neurons of the sound that a training is for."""
        try:
            return AnswerNeurons.KEYS[:2] if AnswerWiring.s_IsNoise(folder) else (
                AnswerNeurons.KEYS)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_IsNoise(folder: Path) -> bool:
        """Return whether a training is one of the noise sound."""
        try:
            return StepFolder(folder).m_column == TrainingProgram.SOUNDS[-1]
        except ValueError:
            return False  # not a training of a round
        finally:
            pass

    @staticmethod
    def s_Order(
        genome: Any, config: Any, keys: tuple[int, ...] = AnswerNeurons.KEYS
    ) -> bool:
        """Make one network keep the rules; it gets the trait neurons when it has none."""
        try:
            genome.answers = keys  # what costs nothing, see NeuronPrice
            for key in keys:
                if key not in genome.nodes:
                    genome.nodes[key] = genome.create_node(config, key)
            own, *refusing = keys
            for ends, link in list(genome.connections.items()):
                source, target = ends
                if source in keys and target != N.OPEN or N.OPEN < target < N.OUTPUT_COUNT:
                    del genome.connections[ends]
                elif target == N.OPEN and source not in keys:
                    del genome.connections[ends]
                    to = own if link.weight > 0.0 else random.choice(refusing)
                    if link.enabled and link.weight and source != N.OPEN and (
                        source, to) not in genome.connections:
                        AnswerWiring.s_Link(genome, config, (source, to), abs(link.weight))
            for key, role in zip(keys, AnswerNeurons.ROLES, strict=False):
                known = genome.connections.get((key, N.OPEN))
                strength = abs(known.weight) if known is not None else 1.0
                AnswerWiring.s_Link(
                    genome, config, (key, N.OPEN),
                    AnswerNeurons.SIGNS[role] * max(AnswerWiring.LEAST, strength))
                if not any(target == key and link.enabled
                           for (_, target), link in genome.connections.items()):
                    free = [one for one in (*config.input_keys, *genome.nodes)
                            if one not in keys and not 0 <= one < N.OUTPUT_COUNT]
                    for source in random.sample(free, min(AnswerWiring.HEARS, len(free))):
                        AnswerWiring.s_Link(genome, config, (source, key), random.gauss(0.0, 1.0))
            return True
        except Exception as exc:
            raise ValueError(f"the trait neurons cannot be put in order: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Link(genome: Any, config: Any, ends: tuple[int, int], weight: float) -> bool:
        """Add a link, or set the weight of the one there is."""
        try:
            if ends not in genome.connections:
                genome.connections[ends] = genome.create_connection(
                    config, *ends, config.innovation_tracker.get_innovation_number(
                        *ends, "add_connection"))
            link = genome.connections[ends]
            link.weight, link.enabled = weight, True
            return True
        except Exception:
            raise
        finally:
            pass
