"""Going back after setbacks, cutting networks, and how far the winner may shrink."""

import copy
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.network_pruner import NetworkPruner
from tools.vad_training.network_simplifier import NetworkSimplifier
from tools.vad_training.regression_watch import RegressionWatch


class TestSimplifying:
    """Rules that need no training."""

    @staticmethod
    def c_Network(hidden: int = 6) -> Any:
        """Every band to every hidden neuron, every hidden neuron to every output."""
        try:
            keys = range(N.OUTPUT_COUNT, N.OUTPUT_COUNT + hidden)
            ends = [(band, key) for band in range(-16, 0) for key in keys]
            ends += [(key, out) for key in keys for out in range(N.OUTPUT_COUNT)]
            return SimpleNamespace(
                nodes={key: SimpleNamespace(key=key) for key in range(N.OUTPUT_COUNT + hidden)},
                connections={
                    pair: SimpleNamespace(weight=0.01 * (place + 1), enabled=True)
                    for place, pair in enumerate(ends)
                },
                layer_plan={key: place % 3 for place, key in enumerate(keys)}, fitness=1.0,
            )
        except Exception:
            raise
        finally:
            pass

    def test_cut_takes_the_weakest(self) -> None:
        """The share is exact, outputs keep a link, unheard neurons go, layers close up."""
        try:
            network = self.c_Network()
            whole = dict(network.connections)
            count = len(whole)
            assert NetworkSimplifier.s_Cut(network, 0.3) == round(0.3 * count)
            gone = [whole[ends].weight for ends in set(whole) - set(network.connections)]
            assert max(gone) < min(link.weight for link in network.connections.values())
            assert len(network.nodes) == N.OUTPUT_COUNT + 6
            for _ in range(12):
                NetworkSimplifier.s_Cut(network, 0.5)
                assert {ends[1] for ends in network.connections} >= set(range(N.OUTPUT_COUNT))
                assert set(network.layer_plan) == {k for k in network.nodes if k >= N.OUTPUT_COUNT}
                places = set(network.layer_plan.values())
                assert places == set(range(len(places)))
            single = self.c_Network(1)
            assert not NetworkSimplifier.s_Drop(single, {N.OUTPUT_COUNT})
            assert len(single.connections) == 16 + N.OUTPUT_COUNT, "nothing changed"
            network = self.c_Network()
            for ends in [ends for ends in network.connections if ends[0] == N.OUTPUT_COUNT]:
                del network.connections[ends]
            assert NetworkSimplifier.s_DropUnheard(network) == 1
        except Exception:
            raise
        finally:
            pass

    def test_pruner_counts_from_the_best(self) -> None:
        """Small losses do not add up; refusals make the cuts smaller, then only training."""
        try:
            first = self.c_Network()
            count = len(first.connections)
            pruner = NetworkPruner(first, 2.0)
            pruner.m_start_from(0.60)
            assert len(pruner.m_next().connections) == count, "it trains before the first cut"
            assert not pruner.m_offer(copy.deepcopy(first), 0.59), "training must not harm"
            smaller = pruner.m_next()
            assert len(smaller.connections) == count - round(0.2 * count)
            assert pruner.m_offer(smaller, 0.585)
            assert not pruner.m_offer(pruner.m_next(), 0.575), "2.5 points below the best"
            kept = len(smaller.connections)
            assert len(pruner.m_next().connections) == kept - round(0.1 * kept)
            for _ in range(4):
                pruner.m_offer(pruner.m_next(), 0.1)
            last = pruner.m_next()
            assert len(last.connections) == kept, "no more cuts"
            assert not pruner.m_offer(last, 0.58) and pruner.m_offer(last, 0.59)
            never = NetworkPruner(first, 0.0)
            for _ in range(3):
                assert len(never.m_next().connections) == count
                never.m_offer(never.m_next(), 0.5)
        except Exception:
            raise
        finally:
            pass

    def test_watch_allows_setbacks(self) -> None:
        """One good check ends the watch; six bad ones in a row lead back to a good version."""
        try:
            watch = RegressionWatch(0.25, 5, 1)
            for error in (1.2, 1.0, *[2.0] * 5, 1.2, *[1.26] * 5):
                if watch.m_is_new(error):
                    watch.m_keep(error, f"first {error}")
                assert not watch.m_see(error)
            assert watch.m_see(float("nan")), "a broken network counts as bad"
            version, strength = watch.m_back()
            assert version == "first 1.0" and 0.05 <= strength <= 0.5
            assert watch.m_is_new(3.0), "every stretch leaves its own best version"
            seen = set()
            for number in range(60):
                error = 1.0 + 0.01 * (number % 7)
                watch.m_keep(error, error)
                seen.add(watch.m_back()[0])
            assert len(seen) > 2 and watch.m_get_count() == 61
            assert len(getattr(watch, "_RegressionWatch__m_versions")) == 5  # noqa: B009
            with pytest.raises(ValueError):
                RegressionWatch(0.25, 5, 1).m_back()
        except Exception:
            raise
        finally:
            pass

    def test_smaller_wins_when_nearly_equal(self) -> None:
        """Within 2 % the number of links decides, else the error."""
        try:
            from tools.vad_training.hybrid_breeder.utils import Hybrid_Choose, Hybrid_Ranked

            family = [self.c_Network(size) for size in (6, 3, 1)]
            for genome, fitness in zip(family, (-1.0, -1.015, -1.1), strict=True):
                genome.fitness = fitness
            assert Hybrid_Ranked(family) == [family[1], family[0], family[2]]
            assert Hybrid_Choose([1.0, 1.015, 1.1], family) == 1
            assert Hybrid_Choose([1.0, 1.03, 1.1], family) == 0
        except Exception:
            raise
        finally:
            pass
