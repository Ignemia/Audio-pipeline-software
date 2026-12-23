"""GRU, HYBRID and NEAT pass their networks on, each to the next method."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_parents import RoundParents
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestChampionSeeder:
    """One small world: a round with a NEAT and a GRU run, then the next round."""

    @staticmethod
    def c_World(folder: Path) -> tuple[Any, Any, ChampionSeeder]:
        """Train a poor NEAT and a good GRU network and file the round away."""
        try:
            from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer

            data, store = Problem.c_Cache(folder), EvolutionRunStore(folder / "runs")
            root = folder / "runs"
            assert FormantNeatTrainer(data, root / "neat_seed0", 60, 2).m_evolve(0).m_is_ok()
            plan = TrainingSettings("gru")
            plan.m_change({"steps": 150, "check_every": 25, "learning_rate": 0.02, "units": 8,
                           "layers": 1})
            plan.m_save(root / "gru_seed0")
            trainer = FormantGradientTrainer(data, root / "gru_seed0")
            assert trainer.m_train(FormantModelKind.GRU, 0).m_is_ok()
            assert store.m_new_round() == 2
            return data, store, ChampionSeeder(store)
        except Exception:
            raise
        finally:
            pass

    def test_champion_reaches_every_method(self, tmp_path: Path) -> None:
        """GRU grows and starts better; its translation is the base of HYBRID, not of NEAT."""
        try:
            from tools.vad_training.champion_translator import ChampionTranslator
            from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
            from tools.vad_training.hybrid_trainer import HybridTrainer

            data, store, seeder = self.c_World(tmp_path)
            root, leader = tmp_path / "runs", seeder.m_needs_translation()
            assert leader is not None and leader["name"] == "GRU 1"
            place = seeder.m_translation(leader)
            TrainingRating().m_save(place)
            done = ChampionTranslator(data).m_translate(leader["file"], place, minutes=0.1)
            assert done.m_is_ok(), done.m_get_message()
            assert seeder.m_needs_translation() is None, "once per network"
            assert EvolutionRunFolder(place).m_read_status()[seeder.COPIED] <= 0.1
            evolved = seeder.m_find("evolved")
            assert evolved is not None
            link = EvolutionRunFolder(place)
            link.m_write_status(state="stopped")
            assert seeder.m_needs_translation() is not None, "a stopped attempt is repeated"
            status = {**link.m_read_status(), "state": "finished"}
            taught = {key: value for key, value in status.items() if key != seeder.COPIED}
            (place / link.STATUS).write_text(json.dumps(taught), encoding="utf-8")
            assert seeder.m_needs_translation() is not None, "one that was taught is replaced"
            (place / link.STATUS).write_text(json.dumps(status), encoding="utf-8")

            changes: dict[str, dict[str, float]] = {
                "gru": {"units": 12, "layers": 1, "steps": 1, "dropout": 0},
                "hybrid": {"generations": 1, "population": 8, "minutes": 0.1, "final_share": 0,
                           "train_seconds": 0.5, "scenes": 8, "layers_max": 3},
                "neat": {"generations": 2, "population": 200},
            }
            for kind, change in changes.items():
                folder = root / f"round2/{kind}_seed0"
                plan = TrainingSettings(kind)
                plan.m_change({**change, "seeds": 20, "seed_step": 5})  # only GRU has "seeds"
                plan.m_save(folder)
                assert seeder.m_give(folder, kind)
            hybrid = RoundParents.s_Load(root / "round2/hybrid_seed0")
            assert hybrid.m_base is hybrid.m_best is hybrid.m_guest is not None
            assert (root / "round2/hybrid_seed0" / seeder.GRU).is_file(), "and it is the teacher"
            assert RoundParents.s_Load(root / "round2/neat_seed0").m_base is None
            grown = FormantGradientTrainer(data, root / "round2/gru_seed0")
            assert grown.m_train(FormantModelKind.GRU, 1).m_is_ok()
            old = json.loads((root / "gru_seed0/history.jsonl").read_text().splitlines()[0])
            assert grown.m_get_history()[0]["dev_loss"] < old["dev_loss"], "a head start"
            tuned = HybridTrainer(data, root / "round2/hybrid_seed0")
            assert tuned.m_evolve(1).m_is_ok(), "needs no NEAT run"
            trainer = FormantNeatTrainer(data, root / "round2/neat_seed0")
            assert trainer.m_evolve(1).m_is_ok()
            before = EvolutionRunFolder(root / "neat_seed0").m_read_status()["facts"]
            link = EvolutionRunFolder(root / "round2/neat_seed0")
            rule = TrainingRating()
            assert rule.m_rate(link.m_read_status()["facts"]) >= rule.m_rate(before) - 1e-6
            assert link.m_read_status()["kind"] == "neat", "passed-on networks are not edits"
        except Exception:
            raise
        finally:
            pass

    def test_family_and_limits(self) -> None:
        """One original, close variants with the same links; growing keeps the GRU's answers."""
        try:
            from tests.test_tools.test_simplifying import TestSimplifying
            from tools.vad_training.champion_seeder.utils import (
                Champion_Grow_Gru,
                Champion_Variants,
            )

            genome = TestSimplifying.c_Network(32)
            for node in genome.nodes.values():
                node.bias, node.time_constant = 0.0, 1.0
            for link in genome.connections.values():
                link.weight *= 0.1  # far from the limit
            family = Champion_Variants(genome, 100, 0.1, 3)
            values = [np.array([c.weight for c in g.connections.values()]) for g in family]
            assert len(family) == 100 and np.array_equal(
                values[0], [c.weight for c in genome.connections.values()]
            )
            assert all(set(g.connections) == set(genome.connections) for g in family)
            changed = np.mean([np.mean(v != values[0]) for v in values[1:]])
            assert 0.2 < changed < 0.4 and np.abs(values[1] - values[0]).max() < 0.5

            small = torch.nn.GRU(16, 8, 2, batch_first=True)
            head = torch.nn.Linear(8, N.OUTPUT_COUNT)
            stored = {"gru": small.state_dict(), "head": head.state_dict()}
            grown = Champion_Grow_Gru(torch, stored, 12, 2)
            assert grown is not None and Champion_Grow_Gru(torch, stored, 4, 2) is None
            assert Champion_Grow_Gru(torch, stored, 12, 1) is None
            grown["head"]["weight"][:, 8:] = 0.0
            large = torch.nn.GRU(16, 12, 2, batch_first=True)
            wide = torch.nn.Linear(12, N.OUTPUT_COUNT)
            large.load_state_dict(grown["gru"])
            wide.load_state_dict(grown["head"])
            sound = torch.randn(2, 40, 16)
            with torch.no_grad():
                same = torch.allclose(head(small(sound)[0]), wide(large(sound)[0]), atol=1e-5)
            assert same
        except Exception:
            raise
        finally:
            pass

    def test_translation_under_way_is_reported(self, tmp_path: Path) -> None:
        """The window can say how long NEAT and HYBRID still wait."""
        try:
            seeder = ChampionSeeder(EvolutionRunStore(tmp_path))
            assert seeder.m_translating() == 0.0
            folder = tmp_path / ChampionSeeder.FOLDER / "one"
            folder.mkdir(parents=True)
            link = EvolutionRunFolder(folder)
            link.m_write_status(state="running", budget_seconds=480.0, trained_seconds=60.0)
            assert seeder.m_translating() == 420.0
            link.m_write_status(state="finished")
            assert seeder.m_translating() == 0.0
        except Exception:
            raise
        finally:
            pass
