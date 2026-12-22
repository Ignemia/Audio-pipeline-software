"""FP1-T-14: hand-made networks enter as ordinary children, and nothing else changes."""

import random
from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.formant_neat_trainer.utils import Formant_Write_Settings
from tools.vad_training.genome_editor import GenomeEditor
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
