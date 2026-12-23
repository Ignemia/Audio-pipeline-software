"""FP1-T-15: every edit gives a usable network, undo restores it, limits are kept."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.population_evaluator.utils import Population_Genome_Weights

pytest.importorskip("neat")


class TestGenomeEditor:
    """Edits work on a copy."""

    @staticmethod
    def c_Values(genome: Any) -> tuple:
        """Everything an edit can change."""
        try:
            nodes = sorted((k, n.bias, n.time_constant) for k, n in genome.nodes.items())
            links = sorted((k, c.weight, c.enabled) for k, c in genome.connections.items())
            return nodes, links
        except Exception:
            raise
        finally:
            pass

    def test_edits_undo_and_checks(self, tmp_path: Path) -> None:
        """Each edit can be scored and crossed; undoing all of them restores the original."""
        try:
            population = Breeding.c_Population(tmp_path)
            original = population.population[1]
            before = pickle.dumps(self.c_Values(original))
            editor = GenomeEditor(original)
            hidden = [key for key in original.nodes if key >= N.OUTPUT_COUNT]
            node = editor.m_add_node(1).m_get_data()
            assert node is not None and editor.m_get_layers()[node] == 1
            assert editor.m_add_link(node, 0, 2.0).m_is_ok()
            assert editor.m_add_link(node, hidden[0], -1.0).m_is_ok(), "back in time is allowed"
            assert editor.m_add_layer(-1, 2).m_is_ok()
            assert editor.m_split_link(node, 0).m_is_ok()
            assert editor.m_set_weight(node, hidden[0], 99.0).m_is_ok()
            assert editor.m_get_genome().connections[(node, hidden[0])].weight == 8.0
            assert editor.m_set_node(node, 1.0, 500.0).m_is_ok()
            assert editor.m_get_genome().nodes[node].time_constant == 60.0
            assert editor.m_remove((hidden[1],)).m_is_ok()
            assert editor.m_check().m_is_ok()
            edited = editor.m_get_genome()
            weights = Population_Genome_Weights(edited, np.zeros(16), np.ones(16), N.OUTPUT_COUNT)
            assert weights.m_layers.shape[0] == len(edited.nodes)
            child = type(edited)(5000)
            edited.fitness, population.population[2].fitness = 2.0, 1.0
            settings = population.config.genome_config
            child.configure_crossover(edited, population.population[2], settings)
            assert set(child.nodes) >= set(range(N.OUTPUT_COUNT))
            after = pickle.dumps(self.c_Values(edited))
            while editor.m_undo():
                pass
            assert pickle.dumps(self.c_Values(editor.m_get_genome())) == before
            assert pickle.dumps(self.c_Values(original)) == before
            while editor.m_redo():
                pass
            assert pickle.dumps(self.c_Values(editor.m_get_genome())) == after
        except Exception:
            raise
        finally:
            pass

    def test_refusals_change_nothing(self, tmp_path: Path) -> None:
        """Impossible edits give a reason and leave the network and the undo list alone."""
        try:
            editor = GenomeEditor(Breeding.c_Population(tmp_path).population[1])
            assert editor.m_remove((0,)).m_is_err()
            assert editor.m_add_link(1, 0).m_is_err()
            assert editor.m_add_link(-1, 0).m_is_err(), "already connected"
            assert editor.m_add_link(-99, 0).m_is_err()
            assert editor.m_add_node(3).m_is_err()
            assert not editor.m_is_changed()
            last = editor.m_add_node(0)
            for _ in range(K.MAX_NEURONS):
                last = editor.m_add_node(0)
            assert last.m_is_err() and len(editor.m_get_genome().nodes) == K.MAX_NEURONS
        except Exception:
            raise
        finally:
            pass
