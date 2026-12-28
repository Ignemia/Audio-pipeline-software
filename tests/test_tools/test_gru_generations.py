"""GRUs of different shapes train together and are recombined after every generation."""

import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tests.test_tools.test_gru_converter import TestGruConverter as Networks
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.generation_leader import GenerationLeader
from tools.vad_training.gru_child import GruChild
from tools.vad_training.gru_generation_trainer import GruGenerationTrainer
from tools.vad_training.gru_recombiner import GruRecombiner
from tools.vad_training.gru_stack import GruStack
from tools.vad_training.gru_tailor import GruTailor
from tools.vad_training.network_canvas.utils import Network_From_Model
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Family, Queue_Has_Room
from tools.vad_training.training_settings import TrainingSettings

neat = pytest.importorskip("neat")
torch = pytest.importorskip("torch")


class TestGruGenerations:
    """Small networks and few steps on the processor."""

    @staticmethod
    def c_Say(values: dict[str, Any], sound: Any) -> Any:
        """Return the answers before tanh, where joined networks add up."""
        try:
            with torch.no_grad():
                return torch.atanh(GruStack.s_Open(torch, values, "cpu").m_forward(sound))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Runs(folder: Path, shapes: list[dict[str, float]]) -> list[Path]:
        """Plan runs with these settings, two generations of 30 steps each."""
        try:
            runs = []
            for number, shape in enumerate(shapes):
                plan = TrainingSettings("gru")
                plan.m_change({"generations": 2, "steps": 30, "check_every": 10, "seeds": 0,
                               "learning_rate": 0.02, "dropout": 0, **shape})
                runs.append(folder / f"gru_seed{number}")
                plan.m_save(runs[-1])
            return runs
        except Exception:
            raise
        finally:
            pass

    def test_layers_of_any_width(self) -> None:
        """Same values, same answers as the GRU of PyTorch; other widths work too."""
        try:
            stored, sound = Networks.c_Gru(9), torch.randn(3, 40, 16)
            gru = torch.nn.GRU(16, 9, 2, batch_first=True)
            head = torch.nn.Linear(9, N.OUTPUT_COUNT)
            gru.load_state_dict(stored["gru"])
            head.load_state_dict(stored["head"])
            with torch.no_grad():
                wanted = torch.tanh(head(gru(sound)[0]))
                assert torch.allclose(
                    GruStack.s_Open(torch, stored, "cpu").m_forward(sound), wanted, atol=1e-6
                )
            funnel = GruStack(torch, (12, 8, 10))
            assert GruStack.s_Widths(funnel.m_values()) == (12, 8, 10)
            assert funnel.m_forward(sound).shape == (3, 40, N.OUTPUT_COUNT)
        except Exception:
            raise
        finally:
            pass

    def test_deeper_smaller_and_joined(self) -> None:
        """New layers change next to nothing, idle units go first, joined networks take turns."""
        try:
            torch.manual_seed(0)
            sound, one = torch.randn(4, 60, 16) * 0.7, Networks.c_Gru(8, 1)
            said = self.c_Say(one, sound)
            deep = GruTailor.s_Deepen(torch, one, 3)
            assert GruStack.s_Widths(deep) == (16, 8, 8)
            assert float((self.c_Say(deep, sound) - said).abs().mean()) < 0.06 * float(said.std())
            idle = {part: {name: value.clone() for name, value in one[part].items()}
                    for part in ("gru", "head")}
            idle["head"]["weight"][:, [2, 5]] = 0.0
            for name in ("weight_hh_l1", "weight_hh_l0", "weight_ih_l1"):
                idle["gru"][name][:, [2, 5]] = 0.0
            cut = GruTailor.s_Cut(torch, idle, 6, sound)
            assert GruStack.s_Widths(cut) == (6, 6)
            assert torch.allclose(self.c_Say(cut, sound), self.c_Say(idle, sound), atol=1e-4)
            small = GruStack(torch, (5,)).m_values()
            both = GruTailor.s_Join(torch, [one, small], (0.75, 0.25), 32, sound)
            assert GruStack.s_Widths(both) == (24, 13), "the shallow one works in the last layer"
            wanted = 0.75 * said + 0.25 * self.c_Say(small, sound)
            assert float((self.c_Say(both, sound) - wanted).abs().mean()) < 0.05
            assert max(GruStack.s_Widths(GruTailor.s_Join(
                torch, [one, Networks.c_Gru(9, 2)], (0.5, 0.5), 10, sound
            ))) <= 10
        except Exception:
            raise
        finally:
            pass

    def test_next_generation(self) -> None:
        """The best stays as it is, the others are different combinations of the best ones."""
        try:
            goal = Networks.c_Gru(6, 5)["head"]["bias"]

            def Error(values: dict[str, Any]) -> float:
                """Judge by the distance of a few values."""
                return float((values["head"]["bias"] - goal).abs().sum())

            judge: Any = SimpleNamespace(m_error=Error)
            maker = GruRecombiner(torch, judge, torch.randn(2, 20, 16))
            pool = []
            for number in range(4):
                values = Networks.c_Gru(6, number)
                pool.append(GruChild(values, Error(values), f"GRU {number + 1}"))
            best = min(pool, key=lambda child: child.m_error)
            found = maker.m_breed(pool, 5)
            assert len(found) == 5 and found == sorted(found, key=lambda child: child.m_error)
            same = [child for child in found if child.m_way == GruRecombiner.KEPT]
            assert len(same) == 1 and same[0].m_values is best.m_values
            assert found[0].m_error <= best.m_error
            crosses = [child for child in found if child is not same[0]]
            assert all(len(set(child.m_parents)) == 2 for child in crosses), "two different GRUs"
            assert len({child.m_parents for child in crosses}) == 4, "no pair twice"
            names = {name for child in crosses for name in child.m_parents}
            assert names == {f"GRU {number + 1}" for number in range(4)}, "every GRU is a parent"
            assert maker.m_final(pool).m_error <= found[0].m_error
            alone = maker.m_breed(pool[:1], 1, joins=False)
            assert GruStack.s_Widths(alone[0].m_values) == (6, 6)
        except Exception:
            raise
        finally:
            pass

    def test_family_trains_together(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """All wait for each other, two at a time train, and every run ends with its best."""
        try:
            store = Problem.c_Cache(tmp_path)
            runs = self.c_Runs(tmp_path, [
                {"layers": 1, "units": 6}, {"layers": 3, "units": 6, "units_2": 4, "units_3": 5},
                {"layers": 2, "units": 5},
            ])
            order, real = [], FormantGradientTrainer.m_step

            def Step(line: FormantGradientTrainer) -> float:
                """Note who trains."""
                order.append(line.m_name)
                return real(line)

            monkeypatch.setattr(FormantGradientTrainer, "m_step", Step)
            monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
            result = GruGenerationTrainer(store, runs, 2).m_train()
            assert result.m_is_ok(), result.m_get_message()
            assert len(order) == 3 * 60 and sorted(set(order[:90])) == ["GRU 1", "GRU 2", "GRU 3"]
            first = order.index("GRU 3")
            assert 30 in (order[:first].count("GRU 1"), order[:first].count("GRU 2")), "a runner"
            assert {order[:90].count(name) for name in set(order)} == {30}, "they wait"
            output, errors = capsys.readouterr().out, []
            assert output.count("generation 2, GRU") == 3
            for run in runs:
                history = [json.loads(line) for line in
                           (run / "history.jsonl").read_text(encoding="utf-8").splitlines()]
                assert [line["step"] for line in history if line["generation"] == 2][0] == 30
                assert any(line.get("origin") for line in history if line["generation"] == 2)
                status = EvolutionRunFolder(run).m_read_status()
                assert status["state"] == "finished" and status["step"] == 60
                assert status["generation"] == 2 and not status["waiting"]
                assert (run / "best_model.pt").is_file()
                assert (run / "best_model_view.json").is_file()
                errors.append(history[-1]["best_dev_loss"])
            winner = Path(str(result.m_get_data())).parent
            assert min(errors) == errors[runs.index(winner)]
        except Exception:
            raise
        finally:
            pass

    def test_another_seed_starts_otherwise(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Runs with the same names begin elsewhere with another seed, alike with the same one."""
        try:
            store, seeds = Problem.c_Cache(tmp_path), []
            runs = self.c_Runs(tmp_path, [{"layers": 1, "units": 5}])

            def Open(*given: Any) -> None:
                """Note the seed, and train nothing."""
                seeds.append(given[-1])
                raise ValueError("enough")

            monkeypatch.setattr(FormantGradientTrainer, "m_open", Open)
            for seed in (0, 7, 7):
                assert GruGenerationTrainer(store, runs, 1, "cpu", seed=seed).m_train().m_is_err()
            assert seeds == [seeds[0], seeds[0] + 7, seeds[0] + 7]
        except Exception:
            raise
        finally:
            pass

    def test_on_the_processor(self, tmp_path: Path) -> None:
        """One run stops, the other goes on, keeps its size and leaves a copy for HYBRID."""
        try:
            store = Problem.c_Cache(tmp_path)
            runs = self.c_Runs(tmp_path, 2 * [{"layers": 2.0, "units": 5, "units_2": 3}])
            link = EvolutionRunFolder(runs[0])
            link.m_send_command(link.STOP, "a test")
            result = GruGenerationTrainer(store, runs, 6, "cpu").m_train()
            assert result.m_is_ok(), result.m_get_message()
            assert link.m_read_status()["state"] == "stopped"
            assert EvolutionRunFolder(runs[1]).m_read_status()["state"] == "finished"
            view = json.loads((runs[1] / "best_model_view.json").read_text(encoding="utf-8"))
            assert view["widths"] == [5, 3], "nothing is joined to it"
            leader = GenerationLeader.s_Read(EvolutionRunFolder(runs[1]))
            assert leader is not None and Network_From_Model(leader["network"])["nodes"]
            copy = ChampionSeeder.s_Genome(runs[1] / ChampionSeeder.COPY)
            assert copy is not None and sorted(copy.layer_plan.values()) == 5 * [0] + 3 * [1]
        except Exception:
            raise
        finally:
            pass

    def test_time_for_all_is_shared_by_the_generations(self, tmp_path: Path) -> None:
        """Each generation ends when its part is used up, and the last one with the whole."""
        try:
            store = Problem.c_Cache(tmp_path)
            runs = self.c_Runs(tmp_path, 2 * [{"layers": 1.0, "units": 5}])
            for run in runs:
                plan = TrainingSettings.s_Load(run, "gru")
                plan.m_change({"steps": 1_000_000, "generations": 3})
                plan.m_save(run)
            begun = time.time()
            result = GruGenerationTrainer(store, runs, 6, "cpu", minutes=0.15).m_train()
            assert result.m_is_ok(), result.m_get_message()
            assert 8.0 < time.time() - begun < 40.0
            for run in runs:
                status = EvolutionRunFolder(run).m_read_status()
                assert status["state"] == "finished" and status["generation"] == 3
                assert 0 < status["step"] < 3_000_000 and status["left_seconds"] <= 3.1
        except Exception:
            raise
        finally:
            pass

    def test_queue_starts_them_together(self, tmp_path: Path) -> None:
        """One process for the card's GRUs, and only with room left."""
        try:
            store = EvolutionRunStore(tmp_path)
            rows = [row for _, group in store.m_read_phases() for row in group
                    if row["spec"]["kind"] == "gru"]
            assert len(rows) == 5
            whole = Queue_Family(rows[0], rows, {"gru": 5})
            assert [row["name"] for row in whole["family"]] == [f"GRU {n}" for n in range(2, 6)]
            queue = TrainingRunQueue(store, tmp_path)
            command = queue.m_command(whole)
            assert command[command.index("--runners") + 1] == "5"
            assert command[command.index("--family") + 1 :] == [
                str(Path(row["folder"])) for row in rows[1:5]
            ]
            kept: list[float] = []
            full: Any = SimpleNamespace(
                m_has_room=lambda needed: needed <= 0.0, m_promise=kept.append
            )
            assert Queue_Has_Room(full, rows[0], {}), "the only run may always start"
            assert not Queue_Has_Room(full, rows[0], {"another": 1})
            needed = RoundClock.STANDARD[RoundClock.NEEDS_GRU]
            assert kept == [needed, 0.0], "only for a run that starts"
            assert command[command.index("--minutes") + 1] == "15.00", "for all of them"
        except Exception:
            raise
        finally:
            pass
