"""Children of two networks of different size are half way between them."""

import itertools
import pickle
import random
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tools.vad_training.hybrid_breeder.utils import Hybrid_Random_Network
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.middle_size_breeder import MiddleSizeBreeder
from tools.vad_training.neuron_mutation import NeuronMutation

SMALL, LARGE, MIDDLE = 14, 28, 21


class TestMiddleSizeBreeder:
    """The user's example: 14 and 28 neurons give 21, wired like the better parent."""

    @staticmethod
    def c_Pair(folder: Path) -> tuple[Any, Any]:
        """Return a network with 14 neurons and a relative with 14 more, both trained."""
        try:
            dice, numbers = random.Random(5), itertools.count(100)
            pattern = next(iter(Breeding.c_Population(folder).population.values()))
            small = Hybrid_Random_Network(pattern, lambda: next(numbers), dice)
            small = LayerDepthBuilder(2, 0, lambda: next(numbers)).m_build(small, 2)
            growth = NeuronMutation(dice, lambda: next(numbers))
            while MiddleSizeBreeder.s_Size(small)[0] < SMALL:
                growth.m_add(small, 1, 0.5)
            assert MiddleSizeBreeder.s_Size(small)[0] == SMALL
            large = pickle.loads(pickle.dumps(small))
            while MiddleSizeBreeder.s_Size(large)[0] < LARGE:
                growth.m_add(large, 1, 0.5, 1.0)
            for link in large.connections.values():
                link.weight = dice.uniform(1.0, 2.0)
            return small, large
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("small_is_better", [True, False])
    def test_half_way(self, tmp_path: Path, small_is_better: bool) -> None:
        """Neurons and links are half way, and the better parent stays the frame."""
        try:
            small, large = self.c_Pair(tmp_path)
            small.fitness, large.fitness = (2.0, 1.0) if small_is_better else (1.0, 2.0)
            before = pickle.dumps((small, large))
            wanted = sum(MiddleSizeBreeder.s_Size(net)[1] for net in (small, large)) / 2
            for seed in range(20):
                child = MiddleSizeBreeder(random.Random(seed)).m_cross(small, large)
                neurons, links = MiddleSizeBreeder.s_Size(child)
                assert neurons == MIDDLE and abs(links - wanted) <= 1
                hidden = {key for key in child.nodes if key >= N.OUTPUT_COUNT}
                assert set(small.nodes) <= set(child.nodes) <= set(large.nodes)
                assert set(child.layer_plan) == hidden
                assert LayerDepthBuilder.s_Depth(child) == LayerDepthBuilder.s_Depth(small)
                assert LayerDepthBuilder.s_Driven(child) == LayerDepthBuilder.s_Driven(small)
                for ends, link in child.connections.items():
                    assert link.key == ends and ends[1] in child.nodes
                    assert ends[0] < 0 or ends[0] in child.nodes
                if small_is_better:
                    kept = len(set(small.connections) & set(child.connections))
                    assert kept >= 0.95 * len(small.connections)
                else:
                    fresh = set(child.connections) - set(large.connections)
                    assert len(fresh) < 0.05 * links, "nearly all come from the frame"
            assert pickle.dumps((small, large)) == before, "the parents stay as they are"
        except Exception:
            raise
        finally:
            pass

    def test_new_neurons_are_wired_like_the_better_parent(self, tmp_path: Path) -> None:
        """A brought neuron hears and feeds what a neuron of the frame hears and feeds."""
        try:
            small, large = self.c_Pair(tmp_path)
            pairs = MiddleSizeBreeder(random.Random(3))
            child = pickle.loads(pickle.dumps(small))
            grown = len(small.connections)
            for key in list(large.connections):  # no spare links to fill up with
                if not set(key) & (set(large.nodes) - set(small.nodes)):
                    continue
                large.connections[key].enabled = key[1] == N.OPEN
            assert pairs.m_fit(child, large, (MIDDLE, grown))

            def Shape(net: Any, own: int) -> set[tuple[int, int]]:
                """Return a neuron's wiring with its own number left out."""
                try:
                    return {(-99 if a == own else a, -99 if b == own else b)
                            for a, b in net.connections if own in (a, b)}
                except Exception:
                    raise
                finally:
                    pass

            frame = [Shape(small, key) for key in small.layer_plan]
            for key in set(child.nodes) - set(small.nodes):
                assert any(Shape(child, key) <= shape for shape in frame)
        except Exception:
            raise
        finally:
            pass

    def test_neat_children(self, tmp_path: Path) -> None:
        """neat's own crossover ends half way too, with innovation numbers of the run."""
        try:
            population = Breeding.c_Population(tmp_path)
            population.run(Breeding.c_Score, 1)
            settings = population.config.genome_config
            first = next(iter(population.population.values()))
            second = pickle.loads(pickle.dumps(first))
            settings.new_neurons = 1
            for _ in range(10):
                second.mutate_add_node(settings)
            first.fitness, second.fitness = 2.0, 1.0
            goal = [(a + b) / 2 for a, b in zip(
                MiddleSizeBreeder.s_Size(first), MiddleSizeBreeder.s_Size(second), strict=True
            )]
            for _ in range(20):
                child = type(first)(1)
                child.configure_crossover(second, first, settings)
                sizes = MiddleSizeBreeder.s_Size(child)
                assert all(abs(a - b) <= 1 for a, b in zip(sizes, goal, strict=True))
                numbers = [link.innovation for link in child.connections.values()]
                assert len(set(numbers)) == len(numbers)
                child.mutate(settings)
        except Exception:
            raise
        finally:
            pass
