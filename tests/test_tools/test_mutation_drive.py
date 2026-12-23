"""Networks that did badly have children that are changed more, each in the right way."""

import random
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Neat
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as Problem
from tools.vad_training.mutation_drive import MutationDrive
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")


class TestMutationDrive:
    """The factors, and what they do to children in NEAT and in HYBRID."""

    def test_error_sets_structure_and_score_sets_weights(self) -> None:
        """The best parent keeps the usual chances, the worst gets the strongest change."""
        try:
            family = [SimpleNamespace(fitness=-error) for error in (1.0, 2.0, 3.0)]
            MutationDrive(4.0).m_rank(family, [0.2, 0.9, 0.9])
            assert [MutationDrive.s_Of(one) for one in family] == [(1.0, 4.0), (2.0, 1.0),
                                                                   (4.0, 1.0)]
            child = SimpleNamespace()
            MutationDrive.s_Mix(child, family[0], family[2])
            assert MutationDrive.s_Of(child) == (2.0, 2.0)
            assert MutationDrive.s_Forget(child) and MutationDrive.s_Of(child) == (1.0, 1.0)
            MutationDrive(1.0).m_rank(family, [0.2, 0.9, 0.9])
            assert {MutationDrive.s_Of(one) for one in family} == {(1.0, 1.0)}, "switched off"
            assert MutationDrive(4.0).m_rank(family[:1], [0.5])
        except Exception:
            raise
        finally:
            pass

    def test_neat_children(self, tmp_path: Path) -> None:
        """Structure and weights change more, separately; neat's settings stay as they were."""
        try:
            population = Neat.c_Population(tmp_path)
            settings = population.config.genome_config
            settings.conn_add_prob = settings.node_add_prob = settings.gate_add_prob = 0.1
            usual = {name: getattr(settings, name) for name in (
                *MutationDrive.STRUCTURE, *MutationDrive.CHANCES, *MutationDrive.SIZES
            )}
            parent = next(iter(population.population.values()))
            parent.fitness = 1.0

            def Changes(drive: tuple[float, float]) -> tuple[float, float]:
                """Return the mean growth in neurons and the mean shift of a weight."""
                setattr(parent, MutationDrive.STORED, drive)
                random.seed(1)
                grown, moved = [], []
                for number in range(150):
                    child = type(parent)(1000 + number)
                    child.configure_crossover(parent, parent, settings)
                    child.mutate(settings)
                    assert MutationDrive.s_Of(child) == (1.0, 1.0), "it was the parents' result"
                    grown.append(len(child.nodes) - len(parent.nodes))
                    moved += [abs(child.connections[key].weight - link.weight)
                              for key, link in parent.connections.items()
                              if key in child.connections]
                return float(np.mean(np.abs(grown))), float(np.mean(moved))

            plain, shape, values = Changes((1.0, 1.0)), Changes((4.0, 1.0)), Changes((1.0, 4.0))
            assert shape[0] > 2.0 * plain[0] and shape[1] < 1.3 * plain[1]
            assert values[1] > 2.0 * plain[1] and values[0] < 1.8 * plain[0]
            assert {name: getattr(settings, name) for name in usual} == usual
            assert MutationDrive.STORED not in __import__("copy").deepcopy(parent).__dict__
        except Exception:
            raise
        finally:
            pass

    def test_hybrid_children(self, tmp_path: Path) -> None:
        """Bad parents of a HYBRID run change their shape or their values more."""
        try:
            from tools.vad_training.hybrid_breeder import HybridBreeder

            plan = TrainingSettings("hybrid")
            plan.m_change({"simpler": 0, "larger": 20, "add_neuron": 100, "change_layers": 0})
            breeder = HybridBreeder(plan, 3)
            parent = breeder.m_founders(self.c_Parents(tmp_path))[0]

            def Changes(drive: tuple[float, float]) -> tuple[float, float]:
                """Return the mean growth in neurons and the mean shift of a weight."""
                setattr(parent, MutationDrive.STORED, drive)
                children = [breeder.m_mutated(parent) for _ in range(120)]
                moved = [abs(child.connections[key].weight - link.weight) for child in children
                         for key, link in parent.connections.items() if key in child.connections]
                return (float(np.mean([len(c.nodes) - len(parent.nodes) for c in children])),
                        float(np.mean(moved)))

            plain, shape, values = Changes((1.0, 1.0)), Changes((4.0, 1.0)), Changes((1.0, 4.0))
            assert shape[0] > 3.0 * max(plain[0], 0.1) and shape[1] < 1.3 * plain[1]
            assert values[1] > 3.0 * plain[1] and values[0] < 2.5 * max(plain[0], 0.1)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Parents(folder: Path) -> Any:
        """A round before with one network."""
        try:
            from tools.vad_training.round_parents import RoundParents

            parents = RoundParents()
            parents.m_best = parents.m_note(Problem.c_Genome(folder), "one")
            return parents
        except Exception:
            raise
        finally:
            pass
