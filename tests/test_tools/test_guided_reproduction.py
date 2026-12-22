"""FP1-T-14: hand-made networks enter as ordinary children, and nothing else changes."""

import pickle
import random
from pathlib import Path
from typing import Any

import pytest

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
            mine = [key for key in population.population if breeding.m_is_descendant(key)]
            assert len(mine) == 1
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

    def test_no_request_is_normal_neat(self, tmp_path: Path) -> None:
        """Same seed, no request: the same networks as neat-python's own reproduction."""
        try:
            outcomes = []
            for normal in (True, False):
                population = self.c_Population(tmp_path, normal)
                population.run(self.c_Score, 3)
                outcomes.append(
                    {key: sorted((link, gene.weight) for link, gene in g.connections.items())
                     for key, g in population.population.items()}
                )
            assert outcomes[0] == outcomes[1]
        except Exception:
            raise
        finally:
            pass
