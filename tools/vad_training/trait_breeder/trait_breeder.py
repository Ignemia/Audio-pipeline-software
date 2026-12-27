"""Decides which traits of its parents a child has."""

import copy
import random
from collections.abc import Callable
from typing import Any

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.trait import Trait
from tools.vad_training.trait_reader import TraitReader


class TraitBreeder:
    """A dominant trait of either parent is passed on nearly always. When there is no room its
    neurons take the places of the least important ones. A recessive trait of one parent is
    discarded. One that both parents have is kept, unless a dominant trait of the child wants
    something else from the same input, or unless the child would become larger than both parents.
    """

    WEIGHT: tuple[float, float] = (0.25, 4.0)  # of a new link to the gate
    BESIDES: int = 8  # inputs that a passed on neuron has at most, those of the trait included
    TRIES: int = 4  # places in a network that may have the same trait

    def __init__(
        self, traits: list[Trait], carriers: dict[str, dict[int, tuple[int, ...]]],
        chance: float, new_key: Callable[[Any], int], number: Callable[[int, int], int],
    ) -> None:
        """Bind the traits; carriers tells by trait which neurons of a parent have it, by its key.

        chance is that of a dominant trait, 0 to 1; new_key and number give new neurons and links
        their numbers.
        """
        try:
            order = sorted(traits, key=lambda one: -abs(one.m_sure))
            self.__m_strong: list[Trait] = [one for one in order if one.m_effect > 0.0]
            self.__m_weak: list[Trait] = [one for one in order if one.m_effect <= 0.0]
            self.__m_carriers: dict[str, dict[int, tuple[int, ...]]] = carriers
            self.__m_chance: float = chance
            self.__m_new_key: Callable[[Any], int] = new_key
            self.__m_number: Callable[[int, int], int] = number
        except Exception as exc:
            raise RuntimeError("Failed to initialize TraitBreeder") from exc
        finally:
            pass

    def m_pass(self, child: Any, first: Any, second: Any) -> bool:
        """Give the child its traits, before it mutates; returns whether it was changed."""
        try:
            changed = False
            room = max(self.s_Count(first), self.s_Count(second))
            held: list[Trait] = []
            for trait in (*self.__m_strong, *self.__m_weak):
                known = self.__m_carriers.get(trait.m_key(), {})
                parents = [one for one in (first, second) if one.key in known]
                strong = trait.m_effect > 0.0
                goal = TraitReader.s_Goal(child, trait.m_job)
                if not parents or goal is None:
                    continue
                has = TraitReader.s_Match(TraitReader.s_Graph(child, goal), trait) is not None
                keep = strong or (len({one.key for one in parents}) > 1 or first is second) and (
                    not any(trait.m_is_against(other) for other in held))
                if keep and not has:
                    size = self.s_Count(child) + trait.m_neurons()
                    if strong and random.random() >= self.__m_chance or not strong and size > room:
                        continue
                    if any(trait.m_is_against(other) for other in held):
                        continue  # a stronger dominant one was first
                    giver = random.choice(parents)
                    self.__m_give(child, giver, known[giver.key], trait)
                    self.__m_make_room(child, held + [trait], room)
                elif has and not keep:
                    self.__m_take_away(child, trait)
                elif strong and has:
                    held.append(trait)
                    continue
                else:
                    continue
                changed = True
                if strong:
                    held.append(trait)
            return changed
        except Exception as exc:
            raise ValueError(f"traits cannot be passed on: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Count(genome: Any) -> int:
        """Return the hidden neurons of a network."""
        try:
            return sum(key >= N.OUTPUT_COUNT for key in genome.nodes)
        except Exception:
            raise
        finally:
            pass

    def __m_give(self, child: Any, parent: Any, neurons: tuple[int, ...], trait: Trait) -> int:
        """Copy the neurons of a trait with the links between them and their strongest inputs.

        Those that speak to no other neuron of the trait speak to the gate themselves, as strongly
        as all their ways there did.
        """
        try:
            names: dict[int, int] = {}
            goal = TraitReader.s_Goal(child, trait.m_job) or N.OPEN
            for neuron in neurons:
                names[neuron] = neuron if neuron not in child.nodes else (
                    self.__m_new_key(child.nodes))
                child.nodes[names[neuron]] = copy.deepcopy(parent.nodes[neuron])
                child.nodes[names[neuron]].key = names[neuron]
            wanted = {(source if source < 0 else neurons[source - 1],
                       neurons[target - 1] if target else goal)
                      for source, target, _ in trait.m_links}
            links = {ends: link for ends, link in parent.connections.items() if link.enabled}
            for ends in wanted:  # what the trait neuron itself hears
                if ends[0] < 0 and ends[1] == goal and ends in links:
                    self.__m_link(child, links[ends], ends)
            for neuron in neurons:
                heard = sorted((ends for ends in links if ends[1] == neuron and ends[0] < 0),
                               key=lambda one: (one not in wanted, -abs(links[one].weight)))
                asked = sum(ends in wanted for ends in heard)
                for ends in heard[: max(asked, self.BESIDES)]:
                    self.__m_link(child, links[ends], (ends[0], names[neuron]))
            for ends in links:
                if ends[0] in names and (ends[1] in names or ends in wanted):
                    self.__m_link(child, links[ends], (
                        names[ends[0]], names.get(ends[1], ends[1])))
            ways, model = TraitReader.s_Influence(parent, goal), next(iter(links.values()))
            low, high = self.WEIGHT
            for neuron, key in names.items():
                if not any(source == key and target != key for source, target in child.connections):
                    way = ways[neuron]
                    self.__m_link(child, model, (key, goal),
                                  (1.0 if way > 0.0 else -1.0) * min(high, max(low, abs(way))))
            return len(names)
        except Exception as exc:
            raise ValueError(f"the neurons cannot be copied: {exc}") from exc
        finally:
            pass

    def __m_link(
        self, child: Any, model: Any, ends: tuple[int, int], weight: float | None = None
    ) -> bool:
        """Add a link like another one, or with another weight."""
        try:
            link = copy.deepcopy(model)
            link.key, link.enabled = ends, True
            link.weight = link.weight if weight is None else weight
            link.innovation = self.__m_number(*ends)
            child.connections[ends] = link
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_make_room(self, child: Any, held: list[Trait], room: int) -> bool:
        """Remove the neurons that move the gate least and have none of these traits, until there
        are no more than there is room for; False: some stay too many.
        """
        try:
            while self.s_Count(child) > room:
                safe: set[int] = set()
                for trait in held:
                    goal = TraitReader.s_Goal(child, trait.m_job)
                    if goal is not None:
                        graph = TraitReader.s_Graph(child, goal)
                        safe.update(TraitReader.s_Match(graph, trait) or ())
                ways = TraitReader.s_Influence(child)
                free = sorted((key for key in ways if key not in safe),
                              key=lambda one: abs(ways[one]))
                if not any(NetworkSimplifier.s_Drop(child, {key}) for key in free):
                    return False
            return True
        except Exception as exc:
            raise ValueError(f"there is no room: {exc}") from exc
        finally:
            pass

    def __m_take_away(self, child: Any, trait: Trait) -> bool:
        """Break a trait: its weakest link goes, wherever the network has it. The last
        way to the gate always stays.
        """
        try:
            for _ in range(self.TRIES):
                goal = TraitReader.s_Goal(child, trait.m_job)
                if goal is None:
                    return True
                neurons = TraitReader.s_Match(TraitReader.s_Graph(child, goal), trait)
                if neurons is None:
                    return True
                ends = min(((source if source < 0 else neurons[source - 1],
                             neurons[target - 1] if target else goal)
                            for source, target, _ in trait.m_links),
                           key=lambda one: abs(child.connections[one].weight))
                if ends[1] == goal and sum(one[1] == goal for one in child.connections) < 2:
                    return False
                del child.connections[ends]
            return False
        except Exception as exc:
            raise ValueError(f"the trait cannot be removed: {exc}") from exc
        finally:
            pass
