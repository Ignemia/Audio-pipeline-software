"""How often a child loses a connection or a neuron is set for NEAT and for HYBRID."""

import copy
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_guided_reproduction import TestGuidedReproduction as Breeding
from tests.test_tools.test_leader_breeding import TestLeaderBreeding as Leading
from tools.vad_training.formant_neat_trainer.utils import Formant_Apply_Settings
from tools.vad_training.hybrid_breeder import HybridBreeder
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.training_settings import TrainingSettings

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestLosingParts:
    """Children are only bred, nothing trains."""

    TIMES: int = 60

    def test_neat(self, tmp_path: Path) -> None:
        """The usual chances are those from before; others reach neat's own settings."""
        try:
            config, plan = Breeding.c_Population(tmp_path).config, TrainingSettings("neat")
            genes = config.genome_config
            usual = genes.conn_delete_prob, genes.node_delete_prob
            assert Formant_Apply_Settings(config, plan)
            assert (genes.conn_delete_prob, genes.node_delete_prob) == usual == (0.04, 0.02)
            plan.m_change({"remove_link": 30, "remove_neuron": 12.5})
            assert Formant_Apply_Settings(config, plan)
            assert (genes.conn_delete_prob, genes.node_delete_prob) == (0.3, 0.125)
        except Exception:
            raise
        finally:
            pass

    def test_hybrid(self, tmp_path: Path) -> None:
        """Every child may lose some, also one that otherwise only changes its values."""
        try:
            def Sizes(**chances: float) -> set[tuple[int, int]]:
                """Return neurons and connections of many children of one network."""
                plan = TrainingSettings("hybrid")
                plan.m_change({"simpler": 0, "larger": 0, "gate_links": 0, "stall_after": 0,
                               **chances})
                breeder = HybridBreeder(plan, 3)
                parent: Any = copy.deepcopy(network)
                breeder.m_adopt([parent])
                made = [breeder.m_mutated(parent) for _ in range(self.TIMES)]
                return {(len(one.nodes), len(one.connections)) for one in made}

            network = LayerDepthBuilder(4, 1, iter(range(5000, 6000)).__next__).m_build(
                Leading.c_Leader(tmp_path / "one"), 3)
            whole = (len(network.nodes), len(network.connections))
            assert Sizes() == {whole}, "off by default"
            links = Sizes(lose_link=100)
            assert whole not in links and max(count for _, count in links) < whole[1]
            assert min(count for _, count in links) > 0.8 * whole[1], "a few, not many"
            neurons = Sizes(lose_neuron=100)
            assert max(count for count, _ in neurons) < whole[0]
            assert whole in Sizes(lose_neuron=20) != {whole}, "a chance"
        except Exception:
            raise
        finally:
            pass
