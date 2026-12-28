"""neat-python's reproduction plus manual children and likes; the population size stays."""

import copy
import itertools
import random
from typing import Any

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.champion_seeder.utils import Champion_Vary
from tools.vad_training.chance_breeder import ChanceBreeder
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.growth_surge import GrowthSurge
from tools.vad_training.leader_breeder import LeaderBreeder
from tools.vad_training.liked_breeder import LikedBreeder
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.pair_breeder import PairBreeder
from tools.vad_training.random_pool_breeder import RandomPoolBreeder
from tools.vad_training.torch_module_host import TorchModuleHost

neat: Any = TorchModuleHost().m_require("neat")


class GuidedReproduction(neat.DefaultReproduction):
    """Normal NEAT, but every network can be a parent, see ChanceBreeder.

    The guidance (descendants of hand-made networks, protected networks) lives on neat's
    reproduction settings, so checkpoints carry it.
    """

    LINEAGE: str = "guided_lineage"
    KEPT: str = "guided_kept"
    GROWTH: str = "growth"  # on neat's settings: how a growth surge goes

    def __init__(self, config: Any, reporters: Any, stagnation: Any) -> None:
        """Set up normal reproduction and pick up guidance stored in a checkpoint."""
        try:
            super().__init__(config, reporters, stagnation)
            self._adjust_spawn_exact: Any = self.s_Spread  # neat's own gives up too early
            self.__m_queue: list[ManualChildRequest] = []
            self.__m_newest: list[int] = []
            self.m_leaders: LeaderBreeder = LeaderBreeder(config)
            self.m_likes: LikedBreeder = LikedBreeder(config)
            self.m_randoms: RandomPoolBreeder = RandomPoolBreeder(config)
            self.__m_surge: GrowthSurge = GrowthSurge()
            for name, empty in ((self.LINEAGE, set()), (self.KEPT, [])):
                if not hasattr(config, name):
                    setattr(config, name, empty)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GuidedReproduction: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Spread(sizes: list[int], wanted: int, least: int) -> list[int]:
        """Return sizes of the species that add up to wanted; none falls below least.

        Missing networks go to the smallest species, spare ones leave the largest. neat's own
        version stops with an error when more than one network per species has to leave, which
        happens when many small species appear at once.
        """
        try:
            if len(sizes) * least > wanted:
                raise RuntimeError(
                    f"{len(sizes)} species of at least {least} do not fit into {wanted} networks"
                )
            spread = list(sizes)
            while (missing := wanted - sum(spread)) != 0:
                place = spread.index(min(spread) if missing > 0 else max(spread))
                spread[place] += 1 if missing > 0 else -1
            return spread
        except RuntimeError:
            raise
        finally:
            pass

    def m_queue(self, request: ManualChildRequest) -> bool:
        """Take part in the next generation."""
        try:
            self.__m_queue.append(request)
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_get_newest(self) -> list[int]:
        """Return the hand-made networks that joined with the latest generation."""
        try:
            return list(self.__m_newest)
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_is_guided(self) -> bool:
        """Return True once a hand-made network or a like has influenced this run."""
        try:
            return self.m_likes.m_is_used() or bool(
                getattr(self.reproduction_config, self.LINEAGE)
            )
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_is_descendant(self, genome_id: int) -> bool:
        """Return True for a hand-made network or anything bred from one."""
        try:
            return genome_id in getattr(self.reproduction_config, self.LINEAGE)
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def reproduce(
        self, config: Any, species: Any, pop_size: int, generation: int
    ) -> dict[int, Any]:
        """Breed normally, then let protected and hand-made networks replace ordinary children.

        The best network of all runs comes last, so nothing takes its places.
        Every species keeps its best networks. With very many species those alone would exceed the
        population, which ends a run in neat-python, so each keeps fewer then.
        """
        rules = self.reproduction_config
        usual = rules.elitism, rules.min_species_size
        try:
            most = max(1, pop_size // max(1, 2 * len(species.species)))
            rules.elitism, rules.min_species_size = (min(most, value) for value in usual)
            members = {
                key: member
                for group in species.species.values() for key, member in group.members.items()
            }
            self.__m_skip_taken(config.genome_config, members)
            fitness = {key: member.fitness for key, member in members.items()}
            children = ChanceBreeder.s_Breed(self, config, species, pop_size, generation)
            lineage = getattr(self.reproduction_config, self.LINEAGE)
            order = self.__m_replaceable(children, fitness)
            self.__m_insert_kept(children, order)
            self.__m_newest = []
            for request in self.__m_queue:
                if getattr(request, "m_mate", None) is not None:
                    self.__m_insert_bred(config.genome_config, children, order, members, request)
                    continue
                self.__m_insert(config.genome_config, children, order, members, request)
            self.__m_queue.clear()
            self.m_likes.m_breed(
                self, config.genome_config, children, order, members, self.__m_adopt
            )
            self.m_randoms.m_breed(self, config, children, order, members)
            self.__m_grow(config.genome_config, children, order, members)
            self.m_leaders.m_breed(self, config.genome_config, children, order, members)
            if lineage:
                for key in children:
                    if key not in fitness and set(self.ancestors.get(key, ())) & lineage:
                        lineage.add(key)
            return children
        except Exception:
            raise
        finally:
            rules.elitism, rules.min_species_size = usual

    def m_tell(self, rating: float) -> int:
        """Take the run's rating; returns the wave of large networks that will join."""
        try:
            growth = getattr(self.reproduction_config, self.GROWTH, None)
            return self.__m_surge.m_tell(rating, growth.__getitem__) if growth else 0
        except Exception:
            raise
        finally:
            pass

    def __m_grow(
        self, settings: Any, children: dict[int, Any], order: list[int], members: dict[int, Any]
    ) -> int:
        """Breed the best large networks and bring in larger ones; returns how many joined.

        They take the places of the newcomers that drop out, then of ordinary children.
        """
        try:
            growth = getattr(self.reproduction_config, self.GROWTH, None)
            ranked = sorted((m for m in members.values() if m.fitness is not None),
                            key=lambda genome: -genome.fitness)
            if not growth or not ranked:
                return 0
            size = len(children)

            def Join(child: Any, parents: tuple[Any, ...]) -> Any:
                """Number what is new, change it as usual and remember its parents."""
                known = {ends for parent in parents for ends in parent.connections}
                for ends, link in child.connections.items():
                    if ends not in known:
                        link.innovation = self.innovation_tracker.get_innovation_number(*ends)
                child.mutate(settings)
                child.key, child.fitness = next(self.genome_indexer), None
                self.ancestors[child.key] = tuple(parent.key for parent in parents)
                return child

            dropped, fresh = self.__m_surge.m_breed(
                ranked, size, lambda genome: settings.get_new_node_key(genome.nodes),
                growth.__getitem__, Join,
            )
            for genome in dropped:
                if children.pop(genome.key, None) is not None and genome.key in order:
                    order.remove(genome.key)
            for child in fresh:
                if len(children) >= size and order:
                    del children[order.pop(0)]
                children[child.key] = child
            return len(fresh)
        except Exception:
            raise
        finally:
            pass

    def m_found(self, genome: Any, generations: int) -> bool:
        """Protect a network of the first generation for a while."""
        try:
            getattr(self.reproduction_config, self.KEPT).append((genome, generations))
            return True
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def __m_insert_bred(
        self, settings: Any, children: dict[int, Any], order: list[int], members: dict[int, Any],
        request: ManualChildRequest,
    ) -> int:
        """Let changed children of two networks from elsewhere join; returns how many."""
        try:
            mate, guest = copy.deepcopy(request.m_mate), copy.deepcopy(request.m_genome)
            for genome in (mate, guest):
                PairBreeder.s_Settle(genome, members, settings, self.innovation_tracker)
            count = min(request.m_copies, len(order))
            for _ in range(count):
                child = PairBreeder.s_Cross(mate, guest, self.innovation_tracker)
                child.mutate(settings)
                child.key, child.fitness = next(self.genome_indexer), None
                del children[order.pop(0)]
                children[child.key] = child
                self.ancestors[child.key] = (request.m_parent_id,)
            return count
        except Exception:
            raise
        finally:
            pass

    def __m_replaceable(
        self, children: dict[int, Any], fitness: dict[int, float]
    ) -> list[int]:
        """Return this generation's new children, those of the lowest-scoring parents first."""
        try:
            def Parent_Score(key: int) -> float:
                """Mean fitness of a child's parents."""
                scores = [fitness[parent] for parent in self.ancestors[key] if parent in fitness]
                return sum(scores) / len(scores) if scores else 0.0

            return sorted((key for key in children if key not in fitness), key=Parent_Score)
        except Exception:
            raise
        finally:
            pass

    def __m_insert_kept(self, children: dict[int, Any], order: list[int]) -> bool:
        """Bring protected networks back when normal breeding dropped them."""
        try:
            still = []
            for genome, left in getattr(self.reproduction_config, self.KEPT):
                if genome.key not in children and order:
                    del children[order.pop(0)]
                    children[genome.key] = genome
                if left > 1:
                    still.append((genome, left - 1))
            setattr(self.reproduction_config, self.KEPT, still)
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_insert(
        self,
        settings: Any,
        children: dict[int, Any],
        order: list[int],
        members: dict[int, Any],
        request: ManualChildRequest,
    ) -> bool:
        """Put the copies of one request in place of ordinary children."""
        try:
            base = copy.deepcopy(request.m_genome)
            # once: all copies share their genes' numbers; it may come from another run
            PairBreeder.s_Settle(base, members, settings, self.innovation_tracker)
            self.__m_adopt(settings, base)
            dice = np.random.default_rng(random.getrandbits(32))
            for number in range(request.m_copies):
                if not order:
                    return False
                lowest = request.m_replace == ManualChildRequest.REPLACE_LOWEST
                gone = order.pop(0 if lowest else random.randrange(len(order)))
                key = next(self.genome_indexer)
                genome = copy.deepcopy(base)
                genome.key, genome.fitness = key, None
                if number and request.m_variant_step > 0.0:
                    Champion_Vary(genome, request.m_variant_step, dice)
                elif number and request.m_mutation is not None:
                    request.m_mutation.m_apply(genome, settings)
                elif number and request.m_mutate_copies:
                    genome.mutate(settings)
                if request.m_hand_made:  # also a changed copy may have lost its last link
                    GenomeEditor.s_RemoveLoose(genome)
                del children[gone]
                children[key] = genome
                self.ancestors[key] = (request.m_parent_id,)
                self.__m_newest.append(key)
                if request.m_hand_made and not number:
                    self.m_likes.m_insert(genome, request.m_keep_generations)
                if request.m_hand_made:
                    getattr(self.reproduction_config, self.LINEAGE).add(key)
                if request.m_keep_generations and (request.m_hand_made or not number):
                    getattr(self.reproduction_config, self.KEPT).append(
                        (genome, request.m_keep_generations)
                    )
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_skip_taken(self, settings: Any, members: dict[int, Any]) -> bool:
        """Never hand out a neuron number that a network already has: neat ends the run then."""
        try:
            if settings.node_indexer is None:
                return False
            highest = max((key for genome in members.values() for key in genome.nodes), default=0)
            following = next(settings.node_indexer)
            settings.node_indexer = itertools.count(max(following, highest + 1))
            return highest >= following
        except Exception:
            raise
        finally:
            pass

    def __m_adopt(self, settings: Any, genome: Any) -> bool:
        """Give neurons and links made in the editor real numbers of this run."""
        try:
            renamed = {}
            for old in [key for key in genome.nodes if key >= GenomeEditor.NEW_NODE_FIRST]:
                node = genome.nodes.pop(old)
                new = settings.get_new_node_key(genome.nodes)
                node.key, renamed[old] = new, new
                genome.nodes[new] = node
            plan = getattr(genome, "layer_plan", None) or {}
            genome.layer_plan = {renamed.get(key, key): place for key, place in plan.items()}
            links = {}
            for (source, target), link in genome.connections.items():
                key = (renamed.get(source, source), renamed.get(target, target))
                link.key = key
                if link.innovation < 0:
                    link.innovation = self.innovation_tracker.get_innovation_number(*key)
                links[key] = link
            genome.connections = links
            return True
        except Exception:
            raise
        finally:
            pass
