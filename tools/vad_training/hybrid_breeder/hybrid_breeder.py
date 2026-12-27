"""Breeds the networks of a HYBRID run: most children become simpler and train again."""

import math
import pickle
import random
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.champion_seeder.utils import Champion_Vary
from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.growth_surge import GrowthSurge
from tools.vad_training.hybrid_breeder.utils import Hybrid_Random_Network, Hybrid_Ranked
from tools.vad_training.hybrid_likes import HybridLikes
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.middle_size_breeder import MiddleSizeBreeder
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.neuron_mutation import NeuronMutation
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
    Children of networks that did badly are changed more (MutationDrive); liked ones stay.
    After some generations without a new best error, neurons are added and removed much more often.
    """

    WHISPER: float = 0.01
    GATED_AT_ONCE: int = 3  # neurons that get a gate at once
    LINK_SHARE: float = 0.02
    CUT_LEAST: float = 0.1
    CUT_MOST: float = 0.9

    def __init__(self, plan: TrainingSettings, seed: int, folder: Path = Path()) -> None:
        """Bind the chances and limits; folder is the run's own."""
        try:
            self.__m_plan: TrainingSettings = plan
            self.__m_dice: random.Random = random.Random(seed)
            self.__m_noise: np.random.Generator = np.random.default_rng(seed)
            self.__m_next: int = GenomeEditor.NEW_NODE_FIRST
            self.__m_numbers: dict[tuple[int, int], int] = {}
            self.__m_named: int = 0
            self.__m_lowest: float = float("inf")
            self.__m_stale: int = 0  # generations without a new best error
            self.__m_neurons: NeuronMutation = NeuronMutation(self.__m_dice, self.m_new_key)
            self.__m_surge: GrowthSurge = GrowthSurge(self.__m_dice)
            self.m_likes: HybridLikes = HybridLikes(folder)
            self.__m_layers: LayerDepthBuilder = LayerDepthBuilder(
                int(plan.m_get("layer_neurons")), seed, self.m_new_key)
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
                if hasattr(genome, "parents"):
                    self.__m_named = max(self.__m_named, genome.key)
                else:  # saved before networks had numbers
                    self.__m_name(genome)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_name(self, genome: Any, *parents: Any) -> Any:
        """Give a new network its number and remember its parents."""
        try:
            self.__m_named += 1
            genome.key = self.__m_named
            genome.parents = tuple(parent.key for parent in parents)
            return genome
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
            return [self.__m_name(genome) for genome in family]
        except Exception as exc:
            raise ValueError(f"no first population: {exc}") from exc
        finally:
            pass

    def m_mixed(self, first: Any, second: Any) -> Any:
        """Return the first network with values and neurons of the second, half way in size."""
        try:
            numbers = self.__m_numbers
            tracker = SimpleNamespace(
                get_innovation_number=lambda *ends: numbers.setdefault(ends, -len(numbers) - 1))
            child = PairBreeder.s_Cross(first, second, tracker)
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

    def m_next(
        self, family: list[Any], lowest: float = 0.0, rating: float = 0.0, champion: Any = None
    ) -> list[Any]:
        """Return the next population; every network must have its fitness and its score.

        lowest is the lowest error the run has reached so far, rating that of its best network,
        champion that network: an exact copy of it is always part of the next population.
        """
        try:
            self.__m_stale = 0 if lowest < self.__m_lowest else self.__m_stale + 1
            self.__m_lowest = min(self.__m_lowest, lowest)
            count = int(self.__m_plan.m_get("population"))
            self.__m_surge.m_tell(rating, self.__m_plan.m_get)
            ranked = Hybrid_Ranked(family)
            dropped, fresh = self.__m_surge.m_breed(
                ranked, count, lambda _: self.m_new_key(), self.__m_plan.m_get, self.__m_join)
            ranked = [genome for genome in ranked if all(genome is not gone for gone in dropped)]
            for genome in family:
                MutationDrive.s_Forget(genome)
            MutationDrive(self.__m_plan.m_get("strongest")).m_rank(
                ranked, [getattr(parent, "score", 0.0) for parent in ranked])
            children = ranked[: min(count, int(self.__m_plan.m_get("elites")))]
            liked = self.m_likes.m_breed(
                ranked, round(count * self.__m_plan.m_get("liked_share") / 100.0),
                self.__m_enter, self.__m_child,
            )
            known = {genome.key for genome in children}
            children += [genome for genome in liked if genome.key not in known]
            children = children[: count - len(fresh)]
            chances = ChanceBreeder.s_Edges(ranked, self.__m_plan.m_get("advantage"), True)
            while len(children) < count - len(fresh):
                first, second = (self.__m_pick(ranked, chances) for _ in range(2))
                paired = first is not second and self.__m_happens("crossover")
                child = self.m_mutated(self.m_crossed(first, second) if paired else first)
                children.append(self.__m_name(child, first, *((second,) if paired else ())))
            children += fresh
            if champion is not None:
                spot = next((place for place, child in enumerate(children)
                             if child.key == champion.key), max(0, count - len(fresh) - 1))
                children[spot] = self.s_Copy(champion)
                children[spot].fitness = None
                MutationDrive.s_Forget(children[spot])
            self.m_likes.m_follow(children)
            return children
        except Exception as exc:
            raise ValueError(f"no next population: {exc}") from exc
        finally:
            pass

    def __m_join(self, genome: Any, parents: tuple[Any, ...]) -> Any:
        """Prepare a network of a growth surge: slightly changed, numbered and named."""
        try:
            MutationDrive.s_Forget(genome)
            step = self.__m_plan.m_get("seed_step") / 100.0
            Champion_Vary(genome, step, self.__m_noise)
            self.__m_number(genome)
            return self.__m_name(genome, *parents)
        except Exception:
            raise
        finally:
            pass

    def __m_enter(self, genome: Any, own: bool) -> Any:
        """Prepare a liked network that joins now; one from elsewhere gets numbers of this run."""
        try:
            fresh = self.s_Copy(genome) if own else self.__m_renumbered(genome, {})
            if own and not getattr(fresh, "layer_plan", None):
                fresh = self.__m_layers.m_build(fresh, LayerDepthBuilder.s_Depth(fresh))
            fresh.fitness = None
            self.__m_number(fresh)
            return self.__m_name(fresh)
        except Exception as exc:
            raise ValueError(f"liked network cannot join: {exc}") from exc
        finally:
            pass

    def __m_child(self, liked: Any, other: Any) -> Any:
        """Return a changed child of a liked network, alone or with another one."""
        try:
            if other is None:
                return self.__m_name(self.m_mutated(liked), liked)
            mixed = self.__m_fitting(liked, self.m_mixed(liked, other))
            MutationDrive.s_Mix(mixed, liked, other)
            return self.__m_name(self.m_mutated(mixed), liked, other)
        except Exception:
            raise
        finally:
            pass

    def m_crossed(self, first: Any, second: Any) -> Any:
        """Return a child with values of both, half way in size, wired like the fitter one."""
        try:
            child = MiddleSizeBreeder(self.__m_dice).m_cross(first, second)
            MutationDrive.s_Mix(child, first, second)
            self.__m_number(child)
            return child
        except Exception:
            raise
        finally:
            pass

    def m_mutated(self, parent: Any) -> Any:
        """Return a changed copy that keeps the limits.

        A structure factor raises the chance to change the shape, and how much of it changes.
        """
        try:
            child, way = self.s_Copy(parent), 100.0 * self.__m_dice.random()
            structure, weights = MutationDrive.s_Of(parent)
            simpler, larger = (self.__m_plan.m_get(name) for name in ("simpler", "larger"))
            chance = min(structure, 100.0 / max(1e-9, simpler + larger))
            if way < chance * simpler:
                child = self.__m_simpler(child, structure)
            elif way < chance * (simpler + larger):
                child = self.__m_fitting(parent, self.__m_larger(child, structure))
            if self.m_is_stuck():
                child = self.__m_fitting(child, self.__m_shake(self.s_Copy(child)))
            if self.__m_plan.m_get("gate_links") and self.__m_happens("gate_links"):
                child = self.__m_fitting(child, self.__m_add_gates(self.s_Copy(child)))
            if self.__m_happens("lose_neuron"):
                self.__m_shrink(child)
            if self.__m_happens("lose_link"):  # one, or a few of many
                least = 1.0 / max(1, len(child.connections))
                NetworkSimplifier.s_Cut(child, max(least, self.LINK_SHARE * self.__m_dice.random()))
            child.fitness = None
            MutationDrive.s_Forget(child)
            Champion_Vary(child, weights * self.__m_plan.m_get("seed_step") / 100.0, self.__m_noise)
            self.__m_number(child)
            return child
        except Exception as exc:
            raise ValueError(f"network cannot be changed: {exc}") from exc
        finally:
            pass

    def m_is_stuck(self) -> bool:
        """True when the best error has not fallen for the set number of generations."""
        try:
            after = self.__m_plan.m_get("stall_after")
            return bool(after) and self.__m_stale >= after
        except Exception:
            raise
        finally:
            pass

    def __m_shake(self, child: Any) -> Any:
        """Add and remove neurons with the chances of a stuck run."""
        try:
            over = self.__m_stale - self.__m_plan.m_get("stall_after")
            for name, rise, change in (
                ("stall_add_neuron", "rise_add", self.__m_grow),
                ("stall_remove_neuron", "rise_remove", self.__m_shrink),
            ):
                first = self.__m_plan.m_get(name)
                most = self.__m_plan.m_get("rise_most") * first
                chance = min(most, first + self.__m_plan.m_get(rise) * over)
                if 100.0 * self.__m_dice.random() < chance:
                    change(child)
            return child
        except Exception:
            raise
        finally:
            pass

    def __m_shrink(self, genome: Any) -> bool:
        """Remove weak neurons, unless a needed layer would be lost."""
        try:
            before = self.s_Copy(genome)
            if not self.__m_neurons.m_remove(genome):
                return False
            if LayerDepthBuilder.s_Depth(genome) >= self.__m_limits()[0]:
                return True
            genome.nodes, genome.connections = before.nodes, before.connections
            genome.layer_plan = before.layer_plan
            return False
        except Exception:
            raise
        finally:
            pass

    def __m_grow(self, genome: Any) -> bool:
        """Add one to a few neurons with a share of the possible links."""
        try:
            share = self.__m_plan.m_get("new_links") / 100.0
            at_once = int(self.__m_plan.m_get("new_at_once"))
            return self.__m_neurons.m_add(genome, at_once, share)
        except Exception:
            raise
        finally:
            pass

    def __m_add_gates(self, child: Any) -> Any:
        """Give a few neurons a hold or a reset gate that hears what they hear.

        The gates start almost without effect; training makes them useful, or they are cut later.
        """
        try:
            keys = sorted({ends[1] for ends, link in child.connections.items() if link.enabled})
            count = min(len(keys), self.__m_dice.randint(1, self.GATED_AT_ONCE))
            chosen, kind = self.__m_dice.sample(keys, count), self.__m_dice.choice(GeneGates.KINDS)
            for ends, link in child.connections.items():
                if ends[1] in chosen and link.enabled and not getattr(link, kind):
                    setattr(link, kind, self.__m_dice.gauss(0.0, self.WHISPER))
            return child
        except Exception:
            raise
        finally:
            pass

    def __m_simpler(self, child: Any, strength: float) -> Any:
        """Cut a large part of the weakest links, sometimes also neurons or a layer."""
        try:
            low, _ = self.__m_limits()
            if self.__m_happens("change_layers") and LayerDepthBuilder.s_Depth(child) > low:
                child = self.__m_layers.m_build(child, LayerDepthBuilder.s_Depth(child) - 1)
            before = self.s_Copy(child)
            if not self.m_is_stuck() and self.__m_happens("remove_neuron"):
                self.__m_neurons.m_remove(child)
            most = min(self.CUT_MOST, math.sqrt(strength) * self.__m_plan.m_get("cut_most") / 100.0)
            most = max(self.CUT_LEAST, most)
            NetworkSimplifier.s_Cut(child, self.__m_dice.uniform(self.CUT_LEAST, most))
            return child if LayerDepthBuilder.s_Depth(child) >= low else before
        except Exception:
            raise
        finally:
            pass

    def __m_larger(self, child: Any, strength: float) -> Any:
        """Add neurons or links, sometimes also a layer."""
        try:
            _, high = self.__m_limits()
            depth = LayerDepthBuilder.s_Depth(child)
            if self.__m_happens("change_layers") and depth < high:
                child = self.__m_layers.m_build(child, depth + 1)
            if not self.m_is_stuck() and self.__m_happens("add_neuron"):
                share = self.__m_plan.m_get("new_links") / 100.0
                self.__m_neurons.m_add(child, int(self.__m_plan.m_get("new_at_once")), share)
            else:
                self.__m_add_links(child, strength * self.LINK_SHARE)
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

    def __m_pick(self, parents: list[Any], chances: np.ndarray) -> Any:
        """Return one of the parents; chances are added up, so the last one is 1."""
        try:
            return parents[min(len(parents) - 1, int(chances.searchsorted(self.__m_dice.random())))]
        except Exception:
            raise
        finally:
            pass

    def __m_fitting(self, parent: Any, child: Any) -> Any:
        """Return the child, or a copy of its parent when it became too large.

        A parent above the limits (a GRU that could not be cut down) may keep its size.
        """
        try:
            most = max(K.MAX_TRAINED_VALUES, Population_Trained_Values(parent))
            fits = len(child.nodes) <= max(K.MAX_NEURONS, len(parent.nodes))
            fits = fits and Population_Trained_Values(child) <= most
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

    def __m_add_links(self, genome: Any, share: float) -> bool:
        """Connect neurons that were not connected; backwards means memory."""
        try:
            hidden = list(genome.layer_plan)
            sources = [*LayerDepthBuilder.s_Bands(genome), *hidden]
            targets = [*hidden, *LayerDepthBuilder.s_Driven(genome)]
            for _ in range(max(1, round(share * len(genome.connections)))):
                ends = (self.__m_dice.choice(sources), self.__m_dice.choice(targets))
                if ends not in genome.connections:
                    self.__m_neurons.m_link(genome, *ends, self.WHISPER)
            return True
        except Exception:
            raise
        finally:
            pass
