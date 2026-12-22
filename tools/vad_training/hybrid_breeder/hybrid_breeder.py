"""Breeds the networks of a HYBRID run: most children become simpler and train again."""

import copy
import pickle
import random
from types import SimpleNamespace
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder.utils import Champion_Vary
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.hybrid_breeder.utils import Hybrid_Random_Network, Hybrid_Ranked
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.pair_breeder import PairBreeder
from tools.vad_training.population_evaluator.utils import Population_Trained_Values
from tools.vad_training.round_founders import RoundFounders
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_settings import TrainingSettings


class HybridBreeder:
    """A child gets simpler (most of them), grows (few) or only changes its values.

    Simpler means to lose 10 % up to half of the links at once, weakest first, sometimes neurons
    or a layer too. Training then repairs what still can be repaired, and selection does the rest.

    All networks of a run share one numbering, so the same number is the same neuron in both
    parents. New parts start almost silent; the parts that matter least are removed first.
    """

    WHISPER: float = 0.01
    STRENGTH: float = 0.15
    NEURONS_AT_ONCE: int = 3
    LINK_SHARE: float = 0.02
    WEAKEST: float = 0.25
    CUT_LEAST: float = 0.1

    def __init__(self, plan: TrainingSettings, seed: int) -> None:
        """Bind the chances and limits."""
        try:
            self.__m_plan: TrainingSettings = plan
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_noise: np.random.Generator = np.random.default_rng(seed)
            self.__m_next: int = GenomeEditor.NEW_NODE_FIRST
            self.__m_numbers: dict[tuple[int, int], int] = {}
            self.__m_layers: LayerDepthBuilder = LayerDepthBuilder(
                int(plan.m_get("layer_neurons")), seed, self.m_new_key
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize HybridBreeder") from exc
        finally:
            pass

    def m_new_key(self) -> int:
        """Return a neuron number that no network of this run has had."""
        try:
            self.__m_next += 1
            return self.__m_next - 1
        except Exception:
            raise
        finally:
            pass

    def m_adopt(self, family: list[Any]) -> bool:
        """Take over networks from elsewhere: their numbers are taken from now on."""
        try:
            for genome in family:
                self.__m_next = max(self.__m_next, *(key + 1 for key in genome.nodes))
                self.__m_number(genome)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_founders(self, parents: RoundParents) -> list[Any]:
        """Return the first population: the user's recipe, then random small networks."""
        try:
            parents.m_renew(self.__m_renumbered)
            if parents.m_best is None:
                raise ValueError("no network to start from")
            count = int(self.__m_plan.m_get("population"))
            made = RoundFounders(
                self.m_mixed, self.m_mutated, self.s_Copy, self.__m_dice
            ).m_build(parents, count)
            family = [genome for genome, _ in made]
            low, _ = self.__m_limits()
            for _ in range(count - len(family)):
                fresh = Hybrid_Random_Network(parents.m_best, self.m_new_key, self.__m_dice)
                if low > 1:
                    fresh = self.__m_layers.m_build(fresh, low)
                self.__m_number(fresh)
                family.append(fresh)
            return family
        except Exception as exc:
            raise ValueError(f"no first population: {exc}") from exc
        finally:
            pass

    def m_mixed(self, first: Any, second: Any) -> Any:
        """Return the first network with values and a few neurons of the second."""
        try:
            numbers = self.__m_numbers
            child = PairBreeder.s_Cross(
                first, second, SimpleNamespace(get_new_node_key=lambda _: self.m_new_key()),
                SimpleNamespace(get_innovation_number=lambda *ends: numbers.setdefault(
                    ends, -len(numbers) - 1
                )),
            )
            last = max(child.layer_plan.values(), default=0)
            for key in child.nodes:
                if key >= N.OUTPUT_COUNT:
                    child.layer_plan.setdefault(key, last)
            child.fitness = None
            return child
        except Exception as exc:
            raise ValueError(f"networks cannot be mixed: {exc}") from exc
        finally:
            pass

    def __m_renumbered(self, genome: Any, names: dict[int, int]) -> Any:
        """Return a copy with numbers of this run; names (old to new) belongs to its runner."""
        try:
            child = self.s_Copy(genome)
            for key in sorted(key for key in child.nodes if key >= N.OUTPUT_COUNT):
                if key not in names:
                    names[key] = self.m_new_key()
            nodes, links = {}, {}
            for key, node in child.nodes.items():
                node.key = names.get(key, key)
                nodes[node.key] = node
            for (source, target), link in child.connections.items():
                link.key = (names.get(source, source), names.get(target, target))
                links[link.key] = link
            plan = getattr(child, "layer_plan", None) or {}
            child.nodes, child.connections, child.fitness = nodes, links, None
            child.layer_plan = {names.get(key, key): place for key, place in plan.items()}
            low, high = self.__m_limits()
            depth = min(high, max(low, LayerDepthBuilder.s_Depth(child)))
            child = self.__m_layers.m_build(child, depth)
            self.__m_number(child)
            return child
        except Exception:
            raise
        finally:
            pass

    def m_next(self, family: list[Any]) -> list[Any]:
        """Return the next population; every network must have its fitness."""
        try:
            count = int(self.__m_plan.m_get("population"))
            ranked = Hybrid_Ranked(family)
            share = self.__m_plan.m_get("survivors") / 100.0
            parents = ranked[: max(2, round(share * len(ranked)))]
            children = ranked[: min(count, int(self.__m_plan.m_get("elites")))]
            while len(children) < count:
                first, second = self.__m_pick(parents), self.__m_pick(parents)
                if first is not second and self.__m_happens("crossover"):
                    first = self.m_crossed(first, second)
                children.append(self.m_mutated(first))
            return children
        except Exception as exc:
            raise ValueError(f"no next population: {exc}") from exc
        finally:
            pass

    def m_crossed(self, first: Any, second: Any) -> Any:
        """Return a child with the shape of the fitter parent and values of both."""
        try:
            fitter, other = (first, second) if first.fitness >= second.fitness else (second, first)
            child = self.s_Copy(fitter)
            for key, node in child.nodes.items():
                twin = other.nodes.get(key)
                if twin is None or self.__m_dice.random() < 0.5:
                    continue
                # a neuron is taken whole: its inputs were trained to work together
                node.bias, node.time_constant = twin.bias, twin.time_constant
                for link in (link for ends, link in child.connections.items() if ends[1] == key):
                    known = other.connections.get(link.key)
                    link.weight = known.weight if known is not None else link.weight
            return child
        except Exception:
            raise
        finally:
            pass

    def m_mutated(self, parent: Any) -> Any:
        """Return a changed copy that keeps the limits."""
        try:
            child, way = self.s_Copy(parent), 100.0 * self.__m_dice.random()
            child.fitness = None
            simpler = self.__m_plan.m_get("simpler")
            if way < simpler:
                child = self.__m_simpler(child)
            elif way < simpler + self.__m_plan.m_get("larger"):
                child = self.__m_fitting(parent, self.__m_larger(child))
            child.fitness = None
            Champion_Vary(child, self.__m_plan.m_get("seed_step") / 100.0, self.__m_noise)
            self.__m_number(child)
            return child
        except Exception as exc:
            raise ValueError(f"network cannot be changed: {exc}") from exc
        finally:
            pass

    def __m_simpler(self, child: Any) -> Any:
        """Cut a large part of the weakest links, sometimes also neurons or a layer."""
        try:
            low, _ = self.__m_limits()
            if self.__m_happens("change_layers") and LayerDepthBuilder.s_Depth(child) > low:
                child = self.__m_layers.m_build(child, LayerDepthBuilder.s_Depth(child) - 1)
            before = self.s_Copy(child)
            if self.__m_happens("remove_neuron"):
                self.__m_remove_neurons(child)
            most = max(self.CUT_LEAST, self.__m_plan.m_get("cut_most") / 100.0)
            NetworkSimplifier.s_Cut(child, self.__m_dice.uniform(self.CUT_LEAST, most))
            return child if LayerDepthBuilder.s_Depth(child) >= low else before
        except Exception:
            raise
        finally:
            pass

    def __m_larger(self, child: Any) -> Any:
        """Add neurons or links, sometimes also a layer."""
        try:
            _, high = self.__m_limits()
            depth = LayerDepthBuilder.s_Depth(child)
            if self.__m_happens("change_layers") and depth < high:
                child = self.__m_layers.m_build(child, depth + 1)
            if self.__m_happens("add_neuron"):
                self.__m_add_neurons(child)
            else:
                self.__m_add_links(child)
            return child
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Copy(genome: Any) -> Any:
        """Return an independent copy (much faster than copy.deepcopy)."""
        try:
            return pickle.loads(pickle.dumps(genome))
        except Exception:
            raise
        finally:
            pass

    def __m_limits(self) -> tuple[int, int]:
        """Return the fewest and most hidden layers."""
        try:
            return int(self.__m_plan.m_get("layers_min")), int(self.__m_plan.m_get("layers_max"))
        except Exception:
            raise
        finally:
            pass

    def __m_happens(self, name: str) -> bool:
        """Throw the dice for a chance in percent."""
        try:
            return 100.0 * self.__m_dice.random() < self.__m_plan.m_get(name)
        except Exception:
            raise
        finally:
            pass

    def __m_pick(self, parents: list[Any]) -> Any:
        """Return one of the ranked parents, better ones more often."""
        try:
            return parents[min(self.__m_dice.randrange(len(parents)) for _ in range(2))]
        except Exception:
            raise
        finally:
            pass

    def __m_fitting(self, parent: Any, child: Any) -> Any:
        """Return the child, or a copy of its parent when it became too large."""
        try:
            values = Population_Trained_Values(child)
            fits = len(child.nodes) <= N.MAX_NODES and values <= K.MAX_TRAINED_VALUES
            return child if fits else self.s_Copy(parent)
        except Exception:
            raise
        finally:
            pass

    def __m_number(self, genome: Any) -> bool:
        """Give the same link the same number everywhere; NEAT replaces negative ones later."""
        try:
            for ends, link in genome.connections.items():
                link.innovation = self.__m_numbers.setdefault(ends, -len(self.__m_numbers) - 1)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_link(self, genome: Any, source: int, target: int, strength: float) -> bool:
        """Add a weak random link; its number follows at the end."""
        try:
            link = copy.copy(next(iter(genome.connections.values())))
            link.key, link.enabled = (source, target), True
            link.weight = self.__m_dice.gauss(0.0, strength)
            genome.connections[(source, target)] = link
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_add_neurons(self, genome: Any) -> bool:
        """Put new neurons into one layer: they hear bands and the layer before."""
        try:
            layers = genome.layer_plan
            place = self.__m_dice.choice(sorted(set(layers.values())))
            before = [key for key, depth in layers.items() if depth == place - 1]
            after = [key for key, depth in layers.items() if depth == place + 1]
            after += LayerDepthBuilder.s_Driven(genome)
            for _ in range(self.__m_dice.randint(1, self.NEURONS_AT_ONCE)):
                node, key = copy.copy(genome.nodes[0]), self.m_new_key()
                node.key, node.bias = key, 0.0
                node.time_constant = 10.0 ** self.__m_dice.random()
                genome.nodes[key], layers[key] = node, place
                for source in (*LayerDepthBuilder.s_Bands(genome), *before, key):
                    self.__m_link(genome, source, key, self.STRENGTH)
                for target in after:
                    self.__m_link(genome, key, target, self.WHISPER)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_remove_neurons(self, genome: Any) -> bool:
        """Remove some of the neurons that others listen to least; one always stays."""
        try:
            influence = dict.fromkeys(genome.layer_plan, 0.0)
            for (source, target), link in genome.connections.items():
                if source in influence and source != target and link.enabled:
                    influence[source] += abs(link.weight)
            ranked = sorted(influence, key=influence.__getitem__)
            weak = ranked[: max(1, round(self.WEAKEST * len(ranked)))]
            most = max(self.NEURONS_AT_ONCE, round(self.WEAKEST * len(ranked) / 2))
            count = min(self.__m_dice.randint(1, most), len(ranked) - 1, len(weak))
            gone = set(self.__m_dice.sample(weak, max(0, count)))
            return bool(gone) and NetworkSimplifier.s_Drop(genome, gone)
        except Exception:
            raise
        finally:
            pass

    def __m_add_links(self, genome: Any) -> bool:
        """Connect neurons that were not connected; backwards means memory."""
        try:
            hidden = list(genome.layer_plan)
            sources = [*LayerDepthBuilder.s_Bands(genome), *hidden]
            targets = [*hidden, *LayerDepthBuilder.s_Driven(genome)]
            for _ in range(max(1, round(self.LINK_SHARE * len(genome.connections)))):
                ends = (self.__m_dice.choice(sources), self.__m_dice.choice(targets))
                if ends not in genome.connections:
                    self.__m_link(genome, *ends, self.WHISPER)
            return True
        except Exception:
            raise
        finally:
            pass
