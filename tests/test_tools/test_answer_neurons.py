"""Three neurons with one job each in front of the output, and the chip that calculates them."""

import itertools
import random
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.answer_neurons import AnswerNeurons as Answers
from tools.vad_training.answer_wiring import AnswerWiring
from tools.vad_training.chip_population import ChipPopulation
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.neuron_price import NeuronPrice
from tools.vad_training.population_evaluator import PopulationEvaluator
from tools.vad_training.population_evaluator.utils import Population_Size

neat = pytest.importorskip("neat")
pytest.importorskip("torch")


class TestAnswerNeurons:
    """The networks are random; nothing trains."""

    KEYS: tuple[int, ...] = Answers.KEYS

    @staticmethod
    def c_Config() -> Any:
        """Return what a genome asks of neat's settings."""
        try:
            from tools.vad_training.formant_connection_gene import FormantConnectionGene
            from tools.vad_training.formant_node_gene import FormantNodeGene

            tracker, numbers = itertools.count(1), itertools.count(40)
            return SimpleNamespace(
                input_keys=[-key for key in range(1, 17)],
                innovation_tracker=SimpleNamespace(
                    get_innovation_number=lambda *_: next(tracker)),
                numbers=numbers, node_gene_type=FormantNodeGene,
                connection_gene_type=FormantConnectionGene)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Genome(dice: random.Random, key: int, answers: bool = True) -> Any:
        """Return a random network that keeps to no rule yet, then put in order if asked."""
        try:
            from tools.vad_training.answer_genome import AnswerGenome

            plain = type("Plain", (AnswerGenome,), {
                "create_node": staticmethod(lambda _, node: SimpleNamespace(
                    key=node, bias=0.0, time_constant=1.0)),
                "create_connection": staticmethod(
                    lambda _, source, target, number: SimpleNamespace(
                        key=(source, target), weight=0.0, enabled=True, innovation=number))})
            genome: Any = plain(key)
            hidden = list(range(20, 20 + dice.randint(1, 7)))
            genome.nodes = {node: SimpleNamespace(
                key=node, bias=dice.gauss(0.0, 0.5), time_constant=dice.uniform(1.0, 6.0))
                for node in (*range(N.OUTPUT_COUNT), *hidden)}
            ends = {(source, target) for source in (*range(-16, 0), *hidden)
                    for target in (*hidden, N.OPEN) if dice.random() < 0.5}
            genome.connections = {pair: SimpleNamespace(
                key=pair, weight=dice.gauss(0.0, 1.0), enabled=dice.random() < 0.95, innovation=1)
                for pair in ends | {(hidden[0], N.OPEN), (-1, hidden[0])}}
            if answers:
                assert AnswerWiring.s_Order(genome, TestAnswerNeurons.c_Config())
            return genome
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Plain(genome: Any) -> Any:
        """Return a copy of a network that can be stored in a file."""
        try:
            made = SimpleNamespace(
                key=genome.key, nodes=genome.nodes, connections=genome.connections)
            if hasattr(genome, "answers"):
                made.answers = genome.answers
            return made
        except Exception:
            raise
        finally:
            pass

    def test_rules(self) -> None:
        """Only the three speak to the gate, each with its sign, and nothing of them costs."""
        try:
            for seed in range(40):
                genome = self.c_Genome(random.Random(seed), seed)
                into = {source: link.weight for (source, target), link in
                        genome.connections.items() if target == N.OPEN and link.enabled}
                assert tuple(into) and set(into) == set(self.KEYS)
                own, others, noise = self.KEYS
                assert into[own] > 0.0 > max(into[others], into[noise])
                assert all(target == N.OPEN for source, target in genome.connections
                           if source in self.KEYS)
                assert {target for _, target in genome.connections} >= set(self.KEYS)
                size, hidden = Population_Size(genome), len(genome.nodes) - N.OUTPUT_COUNT - 3
                assert size["neurons"] == hidden == len(size["wiring"]) // 4
                assert size["links"] == sum(
                    link.enabled and not set(ends) & set(self.KEYS)
                    for ends, link in genome.connections.items())
                assert size["wiring"][2::4] == [0] * hidden, "the way to them is free too"
            assert NeuronPrice().m_price(size["wiring"]) is not None
        except Exception:
            raise
        finally:
            pass

    def test_jobs(self) -> None:
        """Perfect is 1, guessing 0.5; what the other refusing neuron is for does not matter."""
        try:
            held = np.array([100.0, 50.0, 20.0, 10.0, 0.0])
            on = np.array([[0.0, 50.0, 0.0, 0.0, 0.0], [100.0, 0.0, 20.0, 10.0, 0.0],
                           [50.0, 25.0, 10.0, 5.0, 0.0]])
            assert Answers.s_Job(Answers.OWN, on, held).tolist() == [1.0, 0.0, 0.5]
            assert Answers.s_Job(Answers.OTHERS, on, held).tolist() == [0.0, 1.0, 0.5]
            assert Answers.s_Job(Answers.NOISE, on, held).tolist() == [0.0, 1.0, 0.5]
            own, others, noise = Answers.s_Shares(on, held)
            assert (own[0], others[1], noise[2]) == (1.0, 1.0, 0.5)
            with pytest.raises(ValueError):
                Answers.s_Job("dance", on, held)
        except Exception:
            raise
        finally:
            pass

    def test_chip_calculates_like_the_processor(self) -> None:
        """The same moments are on, in the output and in the three neurons."""
        try:
            cl = pytest.importorskip("pyopencl")
            try:
                ChipPopulation.s_Device(cl)
            except ValueError as exc:
                pytest.skip(str(exc))
            dice, noise = random.Random(5), np.random.default_rng(5)
            genomes = [self.c_Genome(dice, key, key % 2 == 0) for key in range(24)]
            sound = noise.normal(0.0, 1.0, (6, 120, 16)).astype(np.float32)
            labels = noise.choice([0, 1, -1, -2, -3, 9], (6, 120)).astype(np.int8)
            mean, std = np.full(16, 0.1), np.full(16, 1.2)
            chip = ChipPopulation(mean, std)
            assert chip.m_hear(sound, labels) and chip.m_compile(genomes) > 24 * N.OUTPUT_COUNT
            counts = chip.m_count()
            assert counts.shape == (24, 4, 5) and chip.m_held().sum() == (
                labels[:, K.BURN_IN_HOPS :] != 9).sum()
            judge = PopulationEvaluator(mean, std, "cpu")
            assert judge.m_compile(genomes)
            on = judge.m_outputs(sound)[:, :, K.BURN_IN_HOPS :, N.OPEN] > 0.0
            for place, label in enumerate(ChipPopulation.LABELS):
                asked = labels[:, K.BURN_IN_HOPS :] == label
                assert np.abs(counts[:, 0, place] - on[:, asked].sum(axis=1)).max() <= 1
            assert (counts[1::2, 1:] == 0).all() and counts[::2, 1:].any()
            assert (chip.m_count() == counts).all()
        except Exception:
            raise
        finally:
            pass
