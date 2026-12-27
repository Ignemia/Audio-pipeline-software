"""Puts the three trait neurons between a network and its gate."""

import copy
import random
from pathlib import Path
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons
from tools.vad_training.gene_gates import GeneGates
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
    SPREAD: float = 0.5  # of the bias of a new neuron without neat's settings
    MEMORY: float = 3.0  # its time constant, in hops
    HISTORY: str = "history.jsonl"  # in a training that has generations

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
        """Return whether a training, or the one it is a part of, is of the noise sound."""
        try:
            for place in (Path(folder), Path(folder).parent):
                try:
                    if StepFolder(place).m_column == TrainingProgram.SOUNDS[-1]:
                        return True
                except ValueError:
                    continue  # not a training of a round
            return False
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Family(
        family: list[Any], settings: TrainingSettings, folder: Path, begins: bool
    ) -> list[Any]:
        """Wire the networks of a training that has no neat settings, as HYBRID; returns them.

        begins: the training starts now. Else they are wired when some of them already are.
        """
        try:
            used = (
                settings.m_get(AnswerWiring.SETTING) > 0 and NetworkShape.s_IsSingle()
                and (begins or any(getattr(one, "answers", ()) for one in family)))
            if used:
                keys = AnswerWiring.s_Keys(folder)
                for member in family:
                    AnswerWiring.s_Order(member, None, keys)
            return family
        except Exception as exc:
            raise ValueError(f"the trait neurons cannot be wired: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Gru(stack: Any, settings: TrainingSettings, folder: Path) -> Any:
        """Give a GRU its trait units when its training begins with them; returns it.

        Later in the training its stored values say that it has them.
        """
        try:
            if (not stack.m_traits and not (Path(folder) / AnswerWiring.HISTORY).is_file()
                    and settings.m_get(AnswerWiring.SETTING) > 0 and NetworkShape.s_IsSingle()):
                stack.m_start_traits(len(AnswerWiring.s_Keys(folder)))
            return stack
        except ValueError as exc:
            raise ValueError(f"the trait units cannot be given: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Order(
        genome: Any, config: Any, keys: tuple[int, ...] = AnswerNeurons.KEYS
    ) -> bool:
        """Make one network keep the rules; it gets the trait neurons when it has none.

        config is neat's genome settings; None: new parts are copies of the network's own.
        """
        try:
            genome.answers = keys  # what costs nothing, see NeuronPrice
            model = next(iter(genome.connections.values()), None)
            for key in keys:
                if key not in genome.nodes:
                    genome.nodes[key] = (
                        genome.create_node(config, key) if config is not None
                        else AnswerWiring.s_Node(genome, key))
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
                        AnswerWiring.s_Link(
                            genome, config, (source, to), abs(link.weight), model)
            inputs = (config.input_keys if config is not None
                      else range(-NetworkShape.s_Inputs(), 0))
            for key, role in zip(keys, AnswerNeurons.ROLES, strict=False):
                known = genome.connections.get((key, N.OPEN))
                strength = abs(known.weight) if known is not None else 1.0
                AnswerWiring.s_Link(
                    genome, config, (key, N.OPEN),
                    AnswerNeurons.SIGNS[role] * max(AnswerWiring.LEAST, strength), model)
                if not any(target == key and link.enabled
                           for (_, target), link in genome.connections.items()):
                    free = [one for one in (*inputs, *genome.nodes)
                            if one not in keys and not 0 <= one < N.OUTPUT_COUNT]
                    for source in random.sample(free, min(AnswerWiring.HEARS, len(free))):
                        AnswerWiring.s_Link(
                            genome, config, (source, key), random.gauss(0.0, 1.0), model)
            AnswerWiring.s_Place(genome, keys)
            return True
        except Exception as exc:
            raise ValueError(f"the trait neurons cannot be put in order: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Place(genome: Any, keys: tuple[int, ...]) -> bool:
        """In a network with planned layers the trait neurons stand in a last hidden one."""
        try:
            plan = getattr(genome, "layer_plan", None)
            if not plan:
                return False
            top = max((place for key, place in plan.items() if key not in keys), default=-1)
            genome.layer_plan = {**plan, **dict.fromkeys(keys, top + 1)}
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Node(genome: Any, key: int) -> Any:
        """Return a new neuron made like the network's output."""
        try:
            node = GeneGates.s_Plain(copy.deepcopy(genome.nodes[N.OPEN]))
            node.key, node.bias = key, random.gauss(0.0, AnswerWiring.SPREAD)
            node.time_constant = AnswerWiring.MEMORY
            return node
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Link(
        genome: Any, config: Any, ends: tuple[int, int], weight: float, model: Any = None
    ) -> bool:
        """Add a link, or set the weight of the one there is."""
        try:
            if ends not in genome.connections:
                if config is not None:
                    genome.connections[ends] = genome.create_connection(
                        config, *ends, config.innovation_tracker.get_innovation_number(
                            *ends, "add_connection"))
                else:
                    made = GeneGates.s_Plain(copy.deepcopy(model))
                    made.key = ends
                    genome.connections[ends] = made
            link = genome.connections[ends]
            link.weight, link.enabled = weight, True
            return True
        except Exception:
            raise
        finally:
            pass
