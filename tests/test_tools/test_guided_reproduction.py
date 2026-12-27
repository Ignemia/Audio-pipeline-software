"""FP1-T-14: hand-made networks enter as ordinary children, and nothing else changes."""

import pickle
import random
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.child_mutation import ChildMutation
from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.manual_child_request import ManualChildRequest

neat = pytest.importorskip("neat")


class TestGuidedReproduction:
    """Fitness is the genome's number, so the lowest-scoring parents are known."""

    @staticmethod
    def c_Population(folder: Path, normal: bool = False) -> Any:
        """A population of 60 in one species."""
        try:
            from tools.vad_training.formant_genome import FormantGenome
            from tools.vad_training.guided_reproduction import GuidedReproduction

            random.seed(7)
            settings = Formant_Write_Settings(folder / "neat.cfg", 60)
            text = settings.read_text().replace("threshold = 3.0", "threshold = 99.0")
            kind = GuidedReproduction
            if normal:
                text, kind = text.replace("[Guided", "[Default"), neat.DefaultReproduction
            settings.write_text(text)
            return neat.Population(
                neat.Config(
                    FormantGenome, kind, neat.DefaultSpeciesSet, neat.DefaultStagnation,
                    str(settings),
                )
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Score(genomes: list[tuple[int, Any]], config: Any) -> bool:
        """Later genomes are better."""
        try:
            for key, genome in genomes:
                genome.fitness = float(key)
            return bool(config)
        except Exception:
            raise
        finally:
            pass

    def test_species_always_fill_the_population(self) -> None:
        """Many small species at once: neat's own arithmetic gives up here."""
        try:
            from tools.vad_training.guided_reproduction import GuidedReproduction

            sizes = [6] * 9 + [30]
            with pytest.raises(RuntimeError, match="Internal error"):
                neat.DefaultReproduction._adjust_spawn_exact(None, list(sizes), 60, 6)
            assert GuidedReproduction.s_Spread(sizes, 60, 6) == [6] * 10
            assert GuidedReproduction.s_Spread([6, 8], 17, 6) == [9, 8]
            with pytest.raises(RuntimeError, match="do not fit"):
                GuidedReproduction.s_Spread([6] * 11, 60, 6)
        except Exception:
            raise
        finally:
            pass

    def test_manual_child_rules(self, tmp_path: Path) -> None:
        """One request, one exact child; copies vary; kept networks survive; size is constant."""
        try:
            population = self.c_Population(tmp_path)
            editor = GenomeEditor(population.population[1])
            source, target = next(iter(editor.m_get_genome().connections))
            assert editor.m_set_weight(source, target, 7.25).m_is_ok()
            assert editor.m_split_link(source, target).m_is_ok()
            design = editor.m_get_genome()
            breeding = population.reproduction
            assert breeding.m_queue(ManualChildRequest(design, 1, keep_generations=3))
            population.run(self.c_Score, 1)
            assert len(population.population) == 60 and breeding.m_is_guided()
            mine = breeding.m_get_newest()
            assert len(mine) == 1 and breeding.m_is_descendant(mine[0])
            bred = [key for key in population.population if mine[0] in breeding.ancestors[key]]
            assert len(bred) == 7 and all(map(breeding.m_is_descendant, bred)), "it breeds at once"
            assert sum(len(breeding.ancestors[key]) == 2 for key in bred) == 4, "with the winner"
            assert not breeding.m_likes.m_is_family(bred[0]), "inserted is not liked"
            child = population.population[mine[0]]
            assert len(child.nodes) == len(design.nodes)
            assert 7.25 in [link.weight for link in child.connections.values()]
            assert max(child.nodes) < GenomeEditor.NEW_NODE_FIRST
            assert all(link.innovation > 0 for link in child.connections.values())
            assert all(key == link.key for key, link in child.connections.items())
            for _ in range(3):
                for genome in population.population.values():
                    genome.fitness = None
                population.run(self.c_Score, 1)
                assert mine[0] in population.population, "it is protected for three generations"
                assert len(population.population) == 60
            assert breeding.m_queue(ManualChildRequest(design, 1, copies=4))
            before = set(population.population)
            population.run(self.c_Score, 1)
            new = [key for key in population.population if key not in before]
            copies = [key for key in new if breeding.ancestors[key] == (1,)]
            assert len(population.population) == 60 and len(copies) == 4
        except Exception:
            raise
        finally:
            pass

    def test_each_kind_of_mutation_alone(self, tmp_path: Path) -> None:
        """A switch changes only its own kind; the first copy stays exact."""
        try:
            def Facts(genome: Any) -> tuple[int, int, int, list[float]]:
                """Neurons, all links, links that are on, weights."""
                links = [link for _, link in sorted(genome.connections.items())]
                return (len(genome.nodes), len(links), sum(link.enabled for link in links),
                        [link.weight for link in links])

            population = self.c_Population(tmp_path)
            settings = population.config.genome_config
            settings.innovation_tracker = population.reproduction.innovation_tracker
            editor = GenomeEditor(population.population[1])
            for source, target in list(editor.m_get_genome().connections)[:2]:
                assert editor.m_split_link(source, target).m_is_ok()
            design, results = editor.m_get_genome(), {}
            nodes, links, active, weights = Facts(design)
            for kind in ("change", "flip", "links_off", "links_on", "add_neuron", "remove_neuron"):
                genome = pickle.loads(pickle.dumps(design))
                chosen = {"change": False, kind: True}
                assert ChildMutation(0.2, 0.1, **chosen).m_apply(genome, settings)
                results[kind] = Facts(genome)
            hit = max(1, round(0.1 * active))
            for kind in ("change", "flip"):
                assert results[kind][:3] == (nodes, links, active)
                pairs = zip(weights, results[kind][3], strict=True)
                moved = [(old, new) for old, new in pairs if old != new]
                assert len(moved) == hit
                assert kind == "change" or all(old == -new for old, new in moved)
            assert results["links_off"] == (nodes, links, active - hit, weights)
            assert results["links_on"][0] == nodes and results["links_on"][2] > active
            assert results["add_neuron"][0] == nodes + 1
            assert results["remove_neuron"][0] == nodes - 1
            request = ManualChildRequest(
                design, 1, copies=3, mutation=ChildMutation(0.5, 1.0, flip=True)
            )
            assert population.reproduction.m_queue(request)
            population.run(self.c_Score, 1)
            newest = population.reproduction.m_get_newest()
            found = [sorted(Facts(population.population[key])[3]) for key in newest]
            assert found[0] == sorted(weights) and sorted(weights) not in found[1:]
        except Exception:
            raise
        finally:
            pass

    def test_liked_network_survives_and_grows(self, tmp_path: Path) -> None:
        """It stays unchanged for its time, its children only grow, then it must earn its place."""
        try:
            population = self.c_Population(tmp_path)
            breeding, rules = population.reproduction, population.config.reproduction_config
            rules.liked_share, rules.liked_keep = 0.2, 4
            liked = LikedNetwork(pickle.loads(pickle.dumps(population.population[1])), "test")
            assert breeding.m_likes.m_like(liked) and not breeding.m_likes.m_like(liked), "once"
            size = (len(liked.m_genome.nodes), len(liked.m_genome.connections))
            grown = 0
            for left in (3, 2, 1, 0):
                before = set(population.population)
                population.run(self.c_Score, 1)
                state = rules.guided_liked[liked.m_mark]
                key = state["genome"].key
                assert len(population.population) == 60 and state["left"] == left
                assert LikedNetwork.s_Mark(population.population[key]) == liked.m_mark
                new = [k for k in population.population if k not in before
                       and set(breeding.ancestors[k]) & state["family"]]
                assert len(new) >= 12, "a fifth of the generation, and what is bred normally"
                family = [population.population[k] for k in state["family"]]
                grown = max(grown, *(len(genome.nodes) for genome in family))
                assert breeding.m_likes.m_is_family(key) and breeding.m_is_guided()
            assert grown > size[0], "neurons were added"
            assert len(pickle.loads(pickle.dumps(rules)).guided_liked) == 1, "in checkpoints too"
            for _ in range(3):
                population.run(self.c_Score, 1)
            assert key not in population.population, "its time is over and others are better"
            assert not breeding.m_likes.m_like(liked), "a restart does not begin it again"
            assert breeding.m_likes.m_report()["networks"] == 0
            assert breeding.m_likes.m_forget(liked.m_mark) and breeding.m_likes.m_like(liked)
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("stranger", [False, True])
    def test_children_carry_both_parents(self, tmp_path: Path, stranger: bool) -> None:
        """Relatives mix the values of shared neurons; strangers pass on whole neurons."""
        try:
            from tools.vad_training.pair_breeder import PairBreeder
            from tools.vad_training.population_evaluator import PopulationEvaluator

            population = self.c_Population(tmp_path)
            population.run(self.c_Score, 2)
            settings, members = population.config.genome_config, population.population
            tracker = population.reproduction.innovation_tracker
            first = next(iter(members.values()))
            second = pickle.loads(pickle.dumps(first))
            for link in second.connections.values():
                link.weight, link.enabled = 5.0, True
                link.innovation += 100_000 if stranger else 0
            editor = GenomeEditor(second)
            assert editor.m_split_link(*next(iter(second.connections))).m_is_ok()
            second = editor.m_get_genome()
            population.reproduction._GuidedReproduction__m_adopt(settings, second)
            before = LikedNetwork.s_Mark(second)
            assert PairBreeder.s_Settle(second, members, settings, tracker) == stranger
            assert stranger or before == LikedNetwork.s_Mark(second)
            old = {key for key in first.nodes if key >= N.OUTPUT_COUNT} & set(second.nodes)
            assert not (stranger and old), "no neuron is mistaken for another"
            sizes, mixed = set(), 0
            judge = PopulationEvaluator(np.zeros(16), np.ones(16), "cpu")
            for _ in range(30):
                child = PairBreeder.s_Cross(first, second, tracker)
                sizes.add(len(child.nodes) - len(first.nodes))
                weights = [link.weight for link in child.connections.values()]
                mixed += any(w in (5.0, 2.5) for w in weights)
                for (source, target), link in child.connections.items():
                    assert link.key == (source, target) and target in child.nodes
                    assert source < 0 or source in child.nodes
                assert judge.m_compile([child])
            assert sizes == {0, 1}, "half way between n and n + 1 neurons"
            assert mixed >= 25, "a neuron without a likeness in the frame starts silent"
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("joined_before", [False, True])
    def test_network_of_another_run_does_not_end_this_one(
        self, tmp_path: Path, joined_before: bool
    ) -> None:
        """Its neuron numbers lie ahead of the counter: they must never be given out twice."""
        try:
            population = self.c_Population(tmp_path)
            settings = population.config.genome_config
            settings.node_add_prob = 1.0
            population.run(self.c_Score, 1)
            design = pickle.loads(pickle.dumps(next(iter(population.population.values()))))
            first = settings.get_new_node_key({}) + 5
            hidden = sorted(key for key in design.nodes if key >= N.OUTPUT_COUNT)
            names = {key: first + 3 * place for place, key in enumerate(hidden)}
            design.nodes = {names.get(key, key): node for key, node in design.nodes.items()}
            for key, node in design.nodes.items():
                node.key = key
            links = list(design.connections.values())
            for place, link in enumerate(links):
                link.key = tuple(names.get(end, end) for end in link.key)
                link.innovation = 5_000_000 + place
            design.connections = {link.key: link for link in links}
            if joined_before:  # a run that was saved before foreign networks got new numbers
                for key in sorted(population.population)[-30:]:
                    population.population[key].nodes = pickle.loads(pickle.dumps(design.nodes))
                    population.population[key].connections = pickle.loads(
                        pickle.dumps(design.connections)
                    )
            else:
                request = ManualChildRequest(design, 1, copies=30, keep_generations=3)
                assert population.reproduction.m_queue(request)
            population.run(self.c_Score, 1)
            if not joined_before:
                mine = population.population[population.reproduction.m_get_newest()[0]]
                assert len(mine.nodes) == len(design.nodes), "the design itself is unchanged"
                assert sorted(link.weight for link in mine.connections.values()) == sorted(
                    link.weight for link in links
                )
                assert not set(names.values()) & set(mine.nodes), "it has numbers of this run"
            population.run(self.c_Score, 4)
            assert len(population.population) == 60
        except Exception:
            raise
        finally:
            pass

    def test_inserted_design_has_no_loose_neurons(self, tmp_path: Path) -> None:
        """A neuron stays with a way from an input or to an output, also over other neurons."""
        try:
            population = self.c_Population(tmp_path)
            editor = GenomeEditor(population.population[1])
            for _ in range(6):
                ends = next(key for key in editor.m_get_genome().connections if key[0] < 0)
                assert editor.m_split_link(*ends).m_is_ok()
            design = editor.m_get_genome()
            fed, behind, speaks, lonely, pair, other = sorted(design.nodes)[-6:]
            sample = next(iter(design.connections.values()))
            for ends in [e for e in design.connections if set(e) & set(sorted(design.nodes)[-6:])]:
                del design.connections[ends]
            for place, (ends, enabled) in enumerate({
                (-1, fed): True, (fed, behind): True, (speaks, 0): True, (-2, lonely): False,
                (pair, other): True, (other, pair): True,
            }.items()):
                link = pickle.loads(pickle.dumps(sample))
                link.key, link.enabled, link.innovation = ends, enabled, -100 - place
                design.connections[ends] = link
            size = len(design.nodes)
            assert population.reproduction.m_queue(ManualChildRequest(design, 1))
            population.run(self.c_Score, 1)
            child = population.population[population.reproduction.m_get_newest()[0]]
            assert len(child.nodes) == size - 3, "the lonely one and the closed pair are gone"
            assert all(end < 0 or end in child.nodes for ends in child.connections for end in ends)
            assert len(design.nodes) == size, "the saved design stays as it is"
            assert GenomeEditor.s_RemoveLoose(child) == 0
        except Exception:
            raise
        finally:
            pass

    def test_every_network_may_breed(self, tmp_path: Path) -> None:
        """Without a request: the best ones stay, all others are children of any network, and the
        same seed gives the same networks.
        """
        try:
            outcomes = []
            for _ in range(2):
                population = self.c_Population(tmp_path)
                population.run(self.c_Score, 1)
                before = dict(population.population)
                population.run(self.c_Score, 1)
                outcomes.append(
                    {key: sorted((link, gene.weight) for link, gene in g.connections.items())
                     for key, g in population.population.items()}
                )
            assert outcomes[0] == outcomes[1] and len(outcomes[0]) == len(before)
            ranked = sorted(before.values(), key=lambda one: -one.fitness)
            assert ranked[0].key in population.population
            bred = population.reproduction.ancestors
            parents = {one for key in population.population if key not in before
                       for one in bred[key]}
            half = {one.key for one in ranked[len(ranked) // 2 :]}
            assert parents <= set(before) and parents & half, "also some of the worse half"
        except Exception:
            raise
        finally:
            pass

    def test_very_many_species_do_not_end_a_run(self, tmp_path: Path) -> None:
        """With a species for nearly every network each keeps fewer, for that generation only."""
        try:
            population = self.c_Population(tmp_path)
            config = population.config
            config.species_set_config.compatibility_threshold = 0.01
            config.reproduction_config.elitism = 24
            population.species = neat.DefaultSpeciesSet(
                config.species_set_config, population.reporters
            )
            population.species.speciate(config, population.population, 0)
            assert len(population.species.species) > 30
            population.run(self.c_Score, 3)
            assert len(population.population) == 60
            assert config.reproduction_config.elitism == 24
        except Exception:
            raise
        finally:
            pass
