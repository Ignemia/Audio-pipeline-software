"""Neurons with gates in evolution: old networks stay valid and gates are never lost."""

import copy
import pickle
import random
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.gene_gates import GeneGates
from tools.vad_training.genome_editor import GenomeEditor
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.population_log import PopulationLog
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")


class TestGatedNeurons:
    """A link may lead to the value, the hold gate and the reset gate of a neuron."""

    @staticmethod
    def c_Gates(genome: Any) -> dict[tuple[int, int], tuple[float, float]]:
        """Return the gate strengths of all links that have any."""
        try:
            links = genome.connections.items()
            return {ends: GeneGates.s_Of(link) for ends, link in links if any(GeneGates.s_Of(link))}
        except Exception:
            raise
        finally:
            pass

    def test_old_networks_join(self, tmp_path: Path) -> None:
        """A network saved with neat-python's own genes gets ours and keeps values and mark."""
        try:
            from tools.vad_training.formant_connection_gene import FormantConnectionGene

            genome = Networks.c_Genomes(tmp_path, 8)[7]
            mark = LikedNetwork.s_Mark(genome)
            for place, link in list(genome.connections.items()):
                old = neat.genes.DefaultConnectionGene(link.key, link.innovation)
                old.weight, old.enabled = link.weight, link.enabled
                genome.connections[place] = old
            again = pickle.loads(pickle.dumps(genome))
            assert all(type(link) is FormantConnectionGene for link in again.connections.values())
            assert LikedNetwork.s_Mark(again) == mark and not self.c_Gates(again)
            GeneGates.s_Set(next(iter(again.connections.values())), 0.5, 0.0)
            assert LikedNetwork.s_Mark(again) != mark
        except Exception:
            raise
        finally:
            pass

    def test_gates_are_inherited_and_change(self, tmp_path: Path) -> None:
        """Copies, crosses and mutated children keep gates; without the setting none appear."""
        try:
            plain = Networks.c_Genomes(tmp_path, 12)
            assert not any(self.c_Gates(genome) for genome in plain)
            genome = Networks.c_Genomes(tmp_path, 12, 0.8)[11]
            gates = self.c_Gates(genome)
            assert gates and self.c_Gates(copy.deepcopy(genome)) == gates
            link = genome.connections[next(iter(gates))]
            other = copy.deepcopy(link)
            GeneGates.s_Set(other, 9.0, -9.0)
            random.seed(1)
            taken = {GeneGates.s_Of(link.crossover(other)) for _ in range(20)}
            assert taken == {GeneGates.s_Of(link), (9.0, -9.0)}, "both strengths of one parent"
            config = SimpleNamespace(compatibility_weight_coefficient=0.5)
            assert link.distance(other, config) > link.distance(link, config) == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_gates_count_and_are_cut(self, tmp_path: Path) -> None:
        """Each strength is a link of its own for the size and for the cutting."""
        try:
            genome = Networks.c_Genomes(tmp_path, 12, 0.8)[11]
            links = [link for link in genome.connections.values() if link.enabled]
            before = Population_Size(genome)["links"]
            assert before == sum(GeneGates.s_Count(link) for link in links) > len(links)
            for link in links:
                GeneGates.s_Set(link, *(1e-6 * bool(value) for value in GeneGates.s_Of(link)))
            weak = before - len(links)
            NetworkSimplifier.s_Cut(genome, weak / before)
            left = {target for _, target in self.c_Gates(genome)}
            assert left <= {N.OPEN}, "the weakest strengths go, except those that open"
        except Exception:
            raise
        finally:
            pass

    def test_editor_and_log(self, tmp_path: Path) -> None:
        """The design tab sets gates by hand, and the log gives every generation back whole."""
        try:
            genomes = Networks.c_Genomes(tmp_path, 12, 0.8)
            editor = GenomeEditor(genomes[3])
            ends = next(iter(editor.m_get_genome().connections))
            assert editor.m_set_weight(ends[0], ends[1], 0.75, GeneGates.HOLD).m_is_ok()
            assert GeneGates.s_Of(editor.m_get_genome().connections[ends])[0] == 0.75
            assert editor.m_undo()
            assert self.c_Gates(editor.m_get_genome()) == self.c_Gates(genomes[3])
            log = PopulationLog(tmp_path / "run")
            for place, genome in enumerate(genomes):
                genome.key, genome.fitness = place + 1, -float(place)
            assert log.m_write(0, genomes, {"parents": {}, "mark": {}})
            again = log.m_network(0, 12, genomes[0])
            assert self.c_Gates(again).keys() == self.c_Gates(genomes[11]).keys()
            for key, pair in self.c_Gates(genomes[11]).items():
                assert self.c_Gates(again)[key] == pytest.approx(pair, rel=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_hybrid_adds_and_keeps_gates(self, tmp_path: Path) -> None:
        """Children get gates where the setting says so, and only there."""
        try:
            from tools.vad_training.hybrid_breeder import HybridBreeder

            parents = [Networks.c_Genomes(tmp_path, 12, gates)[11] for gates in (0.0, 0.8)]
            for share in (0.0, 100.0):
                plan = TrainingSettings("hybrid")
                plan.m_change({"gate_links": share, "simpler": 0, "larger": 0})
                plain, gated = (HybridBreeder(plan, 0).m_mutated(parent) for parent in parents)
                assert bool(self.c_Gates(plain)) == bool(share)
                assert self.c_Gates(gated).keys() >= self.c_Gates(parents[1]).keys()
        except Exception:
            raise
        finally:
            pass
