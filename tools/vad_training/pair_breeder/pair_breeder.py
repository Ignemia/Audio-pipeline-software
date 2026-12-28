"""Children that carry something of both parents, even when the parents are no relatives."""

import copy
import random
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.middle_size_breeder import MiddleSizeBreeder
from tools.vad_training.population_evaluator.utils import Population_Trained_Values


class PairBreeder:
    """neat's own crossing drops every neuron that only the weaker parent has.

    Here the first parent is the frame. Shared neurons get their values from either parent, at
    least a few neurons come from the second one, and the child ends half way in size between both
    (MiddleSizeBreeder). A link is shared when both its ends and its innovation number agree.
    s_Extend only adds: a few neurons with their links, which speak at half strength.
    """

    GRAFTS: int = 3
    STRENGTH: float = 0.5
    SAMPLE: int = 300
    RELATED: float = 0.5  # share of known links from which a network belongs to this run

    @staticmethod
    def s_Settle(genome: Any, members: dict[int, Any], settings: Any, tracker: Any) -> bool:
        """Give a network from another run new numbers, so no neuron is mistaken for another.

        Returns False, and changes nothing, when the network is related to this population.
        """
        try:
            some = random.sample(list(members.values()), min(len(members), PairBreeder.SAMPLE))
            known = {(key, link.innovation) for member in some
                     for key, link in member.connections.items()}
            own = [(key, link.innovation) for key, link in genome.connections.items()]
            if not own or sum(pair in known for pair in own) >= PairBreeder.RELATED * len(own):
                return False
            return PairBreeder.s_Renumber(genome, {}, settings, tracker)
        except Exception as exc:
            raise ValueError(f"network cannot join this run: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Renumber(genome: Any, names: dict[int, int], settings: Any, tracker: Any) -> bool:
        """Give a network numbers of this run; names (old to new) is used and completed."""
        try:
            nodes = {k: n for k, n in genome.nodes.items() if k < N.OUTPUT_COUNT}
            for key in sorted(key for key in genome.nodes if key >= N.OUTPUT_COUNT):
                if key not in names:
                    names[key] = settings.get_new_node_key(nodes)
                nodes[names[key]] = genome.nodes[key]
                nodes[names[key]].key = names[key]
            links = {}
            for (source, target), link in genome.connections.items():
                link.key = (names.get(source, source), names.get(target, target))
                link.innovation = tracker.get_innovation_number(*link.key)
                links[link.key] = link
            plan = getattr(genome, "layer_plan", None) or {}
            genome.nodes, genome.connections = nodes, links
            genome.layer_plan = {names.get(key, key): place for key, place in plan.items()}
            return True
        except Exception as exc:
            raise ValueError(f"network cannot be numbered: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Extend(first: Any, second: Any, settings: Any, tracker: Any) -> Any:
        """Return the first network plus a few neurons of the second; its own values stay."""
        try:
            child = copy.deepcopy(first)
            known = {key for key in second.nodes if key >= N.OUTPUT_COUNT and key in first.nodes}
            only = [key for key in second.nodes if key >= N.OUTPUT_COUNT and key not in known]
            if only:
                PairBreeder.s_Graft(child, second, known, only, settings, tracker)
            return copy.deepcopy(first) if PairBreeder.s_IsLarge(child) else child
        except Exception as exc:
            raise ValueError(f"network cannot be extended: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_IsLarge(genome: Any) -> bool:
        """True above the limits of the app or of training."""
        try:
            many = len(genome.nodes) > K.MAX_NEURONS
            return many or Population_Trained_Values(genome) > K.MAX_TRAINED_VALUES
        except Exception as exc:
            return AppLog.s_Handled(exc, True)
        finally:
            pass

    @staticmethod
    def s_Cross(first: Any, second: Any, tracker: Any) -> Any:
        """Return a child of both; a plain copy of the first when it would become too large."""
        try:
            child = copy.deepcopy(first)
            shared = {
                key for key, link in first.connections.items()
                if key in second.connections and second.connections[key].innovation
                == link.innovation
            }
            for key, node in child.nodes.items():
                inputs = [ends for ends in shared if ends[1] == key]
                if key not in second.nodes or not inputs or random.random() < 0.5:
                    continue
                twin = second.nodes[key]  # a neuron is taken whole: its inputs belong together
                node.bias, node.time_constant = twin.bias, twin.time_constant
                GeneGates.s_TakeBias(node, twin)
                for ends in inputs:
                    GeneGates.s_Take(child.connections[ends], second.connections[ends])
                    child.connections[ends].weight = second.connections[ends].weight
                    child.connections[ends].enabled = second.connections[ends].enabled
            known = {end for ends in shared for end in ends if end >= N.OUTPUT_COUNT}
            only = [key for key in second.nodes if key >= N.OUTPUT_COUNT and key not in known]
            pairs = MiddleSizeBreeder(
                random.Random(random.getrandbits(32)), tracker.get_innovation_number
            )
            least = min(len(only), random.randint(1, PairBreeder.GRAFTS))
            pairs.m_fit(child, second, pairs.m_goal(first, second), known, least)
            return copy.deepcopy(first) if PairBreeder.s_IsLarge(child) else child
        except Exception as exc:
            raise ValueError(f"networks cannot be crossed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Graft(
        child: Any, second: Any, known: set[int], only: list[int], settings: Any, tracker: Any
    ) -> int:
        """Copy a few neurons, those with a way to the outputs first; returns how many."""
        try:
            speaking = [key for key in only if any(
                ends[0] == key and ends[1] < N.OUTPUT_COUNT and link.enabled
                for ends, link in second.connections.items()
            )]
            pool = speaking or only
            chosen = random.sample(pool, min(len(pool), random.randint(1, PairBreeder.GRAFTS)))
            names = {}
            for key in chosen:
                names[key] = settings.get_new_node_key(child.nodes)
                node = copy.deepcopy(second.nodes[key])
                node.key = names[key]
                child.nodes[names[key]] = node
            for (source, target), link in second.connections.items():
                if source not in names and target not in names:
                    continue
                ends = (names.get(source, source), names.get(target, target))
                there = all(end < N.OUTPUT_COUNT or old in names or end in known
                            for end, old in zip(ends, (source, target), strict=True))
                if not there or not link.enabled or (ends[0] >= 0 and ends[0] not in child.nodes):
                    continue
                new = copy.deepcopy(link)
                new.key, new.innovation = ends, tracker.get_innovation_number(*ends)
                if target not in names:
                    new.weight *= PairBreeder.STRENGTH
                    GeneGates.s_Change(new, lambda value: value * PairBreeder.STRENGTH)
                child.connections[ends] = new
            return len(chosen)
        except Exception:
            raise
        finally:
            pass
