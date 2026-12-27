"""TrainingSettings, batches of candidates, and copies placed into each batch."""

import math
from pathlib import Path

import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_settings import TrainingSettings


class TestTrainingSettings:
    """What the settings panel writes is what the trainers do."""

    def test_values_limits_and_files(self, tmp_path: Path) -> None:
        """Methods share one file; impossible values name the setting and change nothing."""
        try:
            neat, gru = TrainingSettings("neat"), TrainingSettings("gru")
            assert neat.m_change({"population": "500", "keep": 8, "unknown": 1})
            gru.m_change({"units": 12})
            assert neat.m_save(tmp_path) and gru.m_save(tmp_path)
            assert TrainingSettings.s_Load(tmp_path, "neat").m_to_dict() == neat.m_to_dict()
            assert TrainingSettings.s_Load(tmp_path, "gru").m_get("units") == 12
            for wrong in ({"batches": 0}, {"batches": 1.5}, {"population": "many"}):
                with pytest.raises(ValueError):
                    neat.m_change({"keep": 99, **wrong})
            assert neat.m_get("keep") == 8
        except Exception:
            raise
        finally:
            pass

    def test_every_run_has_its_own_settings(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEAT 1 keeps its values to itself; number 5 always has the standard values."""
        try:
            (tmp_path / TrainingSettings.FILE).write_text('{"neat": {"population": 700}}')
            plan = TrainingSettings("neat")
            plan.m_change({"population": 500})
            assert plan.m_save(tmp_path, "NEAT 1") and not plan.m_save(tmp_path, "NEAT 5")
            sizes = {
                name: TrainingSettings.s_Load(tmp_path, "neat", name).m_get("population")
                for name in ("NEAT 1", "NEAT 2", "NEAT 5")
            }
            assert sizes == {"NEAT 1": 500, "NEAT 2": 700, "NEAT 5": 512}
            store = EvolutionRunStore(tmp_path)
            queue = TrainingRunQueue(store, tmp_path)
            started: list[list[str]] = []
            place = "tools.vad_training.training_run_queue.training_run_queue.Queue_Spawn"
            monkeypatch.setattr(place, lambda command, *_: started.append(command))
            rows = {row["name"]: row for _, group in store.m_read_phases() for row in group}
            for name, size in sizes.items():
                queue.m_start_run(rows[name])
                own = TrainingSettings.s_Load(Path(rows[name]["folder"]), "neat")
                assert own.m_get("population") == size
            assert len(started) == 3
            with pytest.raises(ValueError):
                TrainingSettings("hybrid").m_change({"layers_min": 5, "layers_max": 3})
            gru = TrainingSettings("gru")
            with pytest.raises(ValueError, match="No time limit"):
                TrainingSettings("neat").m_change({"minutes": 0})
            with pytest.raises(ValueError):
                gru.m_change({"steps": 0})
            times = {kind: TrainingSettings(kind).m_seconds() for kind in ("neat", "gru", "hybrid")}
            assert times == {"neat": 900.0, "gru": math.inf, "hybrid": 900.0}
            assert (gru.m_get("steps"), gru.m_get("generations")) == (1000, 5)
            assert gru.m_change({"minutes": 0, "steps": 40000}) and gru.m_seconds() == math.inf
            with pytest.raises(ValueError):
                TrainingSettings("hybrid").m_change({"minutes": 0, "generations": 5})
            assert TrainingSettings("hybrid").m_change({"layers_max": 20})
            gru.m_save(tmp_path, "GRU 1")
            row = {r["name"]: r for _, group in store.m_read_phases() for r in group}["GRU 1"]
            assert row["state"] == "waiting" and row["seconds_left"] == 3600.0
        except Exception:
            raise
        finally:
            pass

    def test_every_gru_starts_with_a_network_of_its_own_size(self, tmp_path: Path) -> None:
        """Runners have their own standards until something is stored for them."""
        try:
            widths = {
                number: TrainingSettings.s_Load(tmp_path, "gru", f"GRU {number}").m_widths()
                for number in range(1, 7)
            }
            assert widths == {
                1: (192,), 2: (192, 192), 3: (192, 192, 192), 4: (12, 8, 10), 5: (64, 64),
                6: (5, 3),
            }
            four = TrainingSettings("gru")
            four.m_change({"layers": 4, "units": 12, "units_2": 8, "units_3": 10})
            assert four.m_widths() == (12, 8, 10, 10)
            (tmp_path / TrainingSettings.FILE).write_text(
                '{"gru": {"units": 32, "steps": 0}, "GRU 1": {"steps": 0, "minutes": 10,'
                ' "layers": 2, "units": 64, "learning_rate": 0.01}}'
            )
            one = TrainingSettings.s_Load(tmp_path, "gru", "GRU 1")
            assert (one.m_widths(), one.m_get("steps"), one.m_get("minutes")) == ((192,), 1000, 0)
            assert one.m_get("learning_rate") == 0.01, "what still fits is kept"
            assert TrainingSettings.s_Load(tmp_path, "gru", "GRU 6").m_widths() == (5, 3)
            assert TrainingSettings.s_Load(tmp_path, "gru").m_get("units") == 32
            one.m_change({"layers": 2, "units": 64})
            assert one.m_save(tmp_path, "GRU 1")
            assert TrainingSettings.s_Load(tmp_path, "gru", "GRU 1").m_widths() == (64, 64)
        except Exception:
            raise
        finally:
            pass

    def test_standard_values_are_powers_of_two_or_three_times_one(self) -> None:
        """All but times; typed values stay free."""
        try:
            times = {"minutes", "train_seconds", "final_share", "excerpt"}
            times |= {"steps", "generations", "stall_after", "rise_add", "new_at_once"}
            times |= {spec[0] for spec in TrainingSettings.QAC}  # exponents that the user chose
            for kind, specs in TrainingSettings.SPECS.items():
                for name, _, low, high, standard, whole in specs:
                    assert low <= standard <= high, (kind, name)
                    assert not whole or standard == int(standard), (kind, name)
                    if name in times or not standard:
                        continue
                    mantissa = math.frexp(standard)[0]  # 0.5: 2^k, 0.75: 3 x 2^k
                    assert mantissa in (0.5, 0.75), (kind, name, standard)
            gru = TrainingSettings("gru")
            assert gru.m_change({"learning_rate": "0.0031", "check_every": 101, "minutes": 7.3})
            assert gru.m_get("learning_rate") == 0.0031 and gru.m_get("check_every") == 101
        except Exception:
            raise
        finally:
            pass

    def test_batches_generations_and_copies(self, tmp_path: Path) -> None:
        """Three batches change scenes every two generations; live changes and copies arrive."""
        try:
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            from tools.vad_training.formant_neat_trainer import FormantNeatTrainer

            store, run = Problem.c_Cache(tmp_path), tmp_path / "run"
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 5, "minutes": 0, "population": 90, "batches": 3,
                               "keep": 2, "scenes": 8})
            settings.m_save(run)
            trainer = FormantNeatTrainer(store, run)
            assert trainer.m_evolve(0).m_is_ok()
            history, link = trainer.m_get_history(), EvolutionRunFolder(run)
            assert [record["batch"] for record in history] == [1, 1, 2, 2, 3]
            assert all(len(record["batches"]) == 3 for record in history)
            assert link.m_read_status()["generation"] == 5
            design = link.m_read_genome()
            link.m_send_command(link.CHILD, ManualChildRequest(design, 1, copies=6))
            link.m_send_command(link.LIKE, LikedNetwork(design, "front runner"))
            link.m_send_command(
                link.SETTINGS, {"generations": 7, "population": 120, "batches": 2}
            )
            again = FormantNeatTrainer(store, run, checkpoint=link.m_find_checkpoint())
            assert again.m_evolve(0).m_is_ok()
            status = link.m_read_status()
            assert (status["generation"], status["population"], status["batches"]) == (7, 120, 2)
            assert len(again.m_get_history()[-1]["batches"]) == 2 and status["kind"] == "guided"
            assert status["liked"]["networks"] == 1 and status["liked"]["left"] == 46
            assert status["liked"]["family"] > 2 and "liked" in again.m_get_history()[-1]
        except Exception:
            raise
        finally:
            pass
