"""What a real run writes is drawn as it is."""

import pickle
from pathlib import Path

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.network_canvas.utils import (
    Network_From_Genome,
    Network_From_Model,
    Network_Places,
    Network_Trim,
)

pytest.importorskip("neat")
pytest.importorskip("torch")


class TestRunDrawing:
    """One short real run is enough."""

    @staticmethod
    def c_Run(folder: Path) -> Path:
        """Train a few generations; returns the runs folder."""
        try:
            (folder / "features").mkdir()
            store = Problem.c_Cache(folder / "features")
            runs = folder / "runs"
            trainer = FormantNeatTrainer(store, runs / "neat_seed0", population=60, generations=4)
            assert trainer.m_evolve(0).m_is_ok()
            return runs
        except Exception:
            raise
        finally:
            pass

    def test_drawing_agrees_with_the_run(self, tmp_path: Path) -> None:
        """Model file and genome give the same picture."""
        try:
            folder = self.c_Run(tmp_path) / "neat_seed0"
            genome = EvolutionRunFolder(folder).m_read_genome()
            model = EvolutionRunStore(tmp_path).m_read_model(folder)
            assert model is not None
            views = [Network_Trim(v) for v in (Network_From_Model(model),
                                               Network_From_Genome(genome))]
            weights = [sorted(link["weight"] for link in view["links"]) for view in views]
            np.testing.assert_allclose(weights[0], weights[1])
            back = pickle.loads(pickle.dumps(genome))
            ends, gene = next(iter(back.connections.items()))
            back.connections[(-17, ends[1])] = gene
            view = Network_From_Genome(back, (200.0,))
            assert -17 in {node["id"] for node in view["nodes"]}, "hears earlier sound"
            named = Network_Places(view, 900.0, 600.0)
            plain = Network_Places(Network_From_Genome(genome), 900.0, 600.0)
            assert named[-17][0] > plain[-1][0], "a long name gets more room"
            places = Network_Places(views[1], 900.0, 600.0)
            assert set(places) == {node["id"] for node in views[1]["nodes"]}
            assert all(0 < x < 900 and 0 < y < 600 for x, y in places.values())
        except Exception:
            raise
        finally:
            pass
