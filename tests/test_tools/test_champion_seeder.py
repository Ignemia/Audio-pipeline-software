"""The best network so far is passed on: to every method, between rounds and between phases."""

import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork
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
        """GRU grows and starts better; its translation leads to NEAT and HYBRID."""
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
            translator = ChampionTranslator(data)
            blank = translator.m_blank(tmp_path)
            size = translator.NEURONS
            assert len(blank.nodes) == size + 11
            assert len(blank.connections) == size * (16 + size) + 11 * size
            assert translator.m_translate(leader["file"], place, minutes=0.2).m_is_ok()
            assert seeder.m_needs_translation() is None, "once per network"
            evolved = seeder.m_find("evolved")
            assert evolved is not None

            changes: dict[str, dict[str, float]] = {
                "gru": {"units": 12, "layers": 1, "steps": 1, "dropout": 0},
                "hybrid": {"generations": 1, "population": 8, "minutes": 0.1, "final_share": 0,
                           "train_seconds": 0.5, "scenes": 8, "layers_max": 3},
                "neat": {"generations": 2, "population": 200},
            }
            for kind, change in changes.items():
                folder = root / f"round2/{kind}_seed0"
                plan = TrainingSettings(kind)
                plan.m_change({**change, "seeds": 20, "seed_step": 5})  # HYBRID has no "seeds"
                plan.m_save(folder)
                assert seeder.m_give(folder, kind)
            grown = FormantGradientTrainer(data, root / "round2/gru_seed0")
            assert grown.m_train(FormantModelKind.GRU, 1).m_is_ok()
            old = json.loads((root / "gru_seed0/history.jsonl").read_text().splitlines()[0])
            assert grown.m_get_history()[0]["dev_loss"] < old["dev_loss"], "a head start"
            tuned = HybridTrainer(data, root / "round2/hybrid_seed0")
            assert tuned.m_evolve(1).m_is_ok(), "needs no NEAT run"
            trainer = FormantNeatTrainer(data, root / "round2/neat_seed0")
            assert trainer.m_evolve(1).m_is_ok()
            first, second = trainer.m_get_history()
            assert second["best_dev_loss"] < first["best_dev_loss"]
            assert second["best_dev_loss"] <= Evolved_Loss(place) + 1e-4
            link = EvolutionRunFolder(root / "round2/neat_seed0")
            assert link.m_read_status()["kind"] == "neat", "passed-on networks are not edits"
        except Exception:
            raise
        finally:
            pass

    def test_family_and_limits(self, tmp_path: Path) -> None:
        """One original, close variants with the same links; growing keeps the GRU's answers."""
        try:
            from tools.vad_training.champion_seeder.utils import (
                Champion_Grow_Gru,
                Champion_Variants,
            )
            from tools.vad_training.champion_translator import ChampionTranslator

            genome = ChampionTranslator(Problem.c_Cache(tmp_path)).m_blank(tmp_path)
            family = Champion_Variants(genome, 100, 0.1, 3)
            values = [np.array([c.weight for c in g.connections.values()]) for g in family]
            assert len(family) == 100 and np.array_equal(
                values[0], [c.weight for c in genome.connections.values()]
            )
            assert all(set(g.connections) == set(genome.connections) for g in family)
            changed = np.mean([np.mean(v != values[0]) for v in values[1:]])
            assert 0.2 < changed < 0.4 and np.abs(values[1] - values[0]).max() < 0.5

            small, head = torch.nn.GRU(16, 8, 2, batch_first=True), torch.nn.Linear(8, 11)
            stored = {"gru": small.state_dict(), "head": head.state_dict()}
            grown = Champion_Grow_Gru(torch, stored, 12, 2)
            assert grown is not None and Champion_Grow_Gru(torch, stored, 4, 2) is None
            assert Champion_Grow_Gru(torch, stored, 12, 1) is None
            grown["head"]["weight"][:, 8:] = 0.0
            large, wide = torch.nn.GRU(16, 12, 2, batch_first=True), torch.nn.Linear(12, 11)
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

    def test_runner_inherits_its_own_networks(self, tmp_path: Path) -> None:
        """Best of the run and last winner go to the runner of the same name in the next round."""
        try:
            from tools.vad_training.champion_seeder.utils import Champion_Variants
            from tools.vad_training.champion_translator import ChampionTranslator

            blank = ChampionTranslator(Problem.c_Cache(tmp_path)).m_blank(tmp_path)
            best, last = Champion_Variants(blank, 2, 0.5, 1)
            root = tmp_path / "runs"
            store = EvolutionRunStore(root)
            link = EvolutionRunFolder(root / "neat_seed1")
            for generation, genome in ((0, best), (1, last)):
                link.m_save_winner(generation, genome)
            (link.m_path / link.FRONT_RUNNER).write_bytes(pickle.dumps((0.5, best)))
            text = "".join(
                json.dumps({"generation": n, "best_dev_loss": 0.5}) + "\n" for n in (0, 1)
            )
            (link.m_path / "history.jsonl").write_text(text, encoding="utf-8")
            assert store.m_new_round() == 2
            seeder, fresh = ChampionSeeder(store), root / "round2/neat_seed1"
            fresh.mkdir(parents=True)
            assert seeder.m_inherit(fresh, "NEAT 1") == 0 and seeder.s_Own(fresh) == []
            assert seeder.m_inherit(fresh, "NEAT 2") == 2
            marks = [LikedNetwork.s_Mark(genome) for genome in seeder.s_Own(fresh)]
            assert marks == [LikedNetwork.s_Mark(best), LikedNetwork.s_Mark(last)]
            plan = TrainingSettings("neat")
            requests = seeder.s_Requests(fresh, plan)
            assert [request.m_copies for request in requests] == [15, 15]
            assert not any(request.m_hand_made for request in requests)
            plan.m_change({"own_seeds": 0})
            assert seeder.s_Requests(fresh, plan) == []
            link.m_save_winner(1, best)
            assert seeder.m_inherit(fresh, "NEAT 2") == 1, "the same network counts once"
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

    def test_better_network_joins_a_running_run(self, tmp_path: Path) -> None:
        """Between phases a NEAT run under way gets the new champion, once."""
        try:
            _, store, seeder = self.c_World(tmp_path)
            folder = tmp_path / "runs/round2/neat_seed0"
            link = EvolutionRunFolder(folder)
            TrainingSettings("neat").m_save(folder)
            facts = {"speech": 0.5, "noise": 1.0, "placement": [0.3] * 5, "width": [0.3] * 5}
            link.m_write_status(state="running", facts=facts)
            (folder / "history.jsonl").write_text(
                json.dumps({"generation": 1, "best_dev_loss": 9.0}), encoding="utf-8"
            )
            sent: set = set()
            rows = [row for _, group in store.m_read_phases() for row in group]
            assert seeder.m_share(rows, sent) == 1 and seeder.m_share(rows, sent) == 0
            [(command, request)] = link.m_take_commands()
            assert command == link.CHILD and request.m_copies == 100
            assert not request.m_hand_made and request.m_variant_step == pytest.approx(0.1)
        except Exception:
            raise
        finally:
            pass


def Evolved_Loss(folder: Path) -> float:
    """Return the dev loss stored with a translation."""
    try:
        note = json.loads((folder / "best_model.json").read_text())["metadata"]
        return float(note["dev_loss"])
    except Exception:
        raise
    finally:
        pass
