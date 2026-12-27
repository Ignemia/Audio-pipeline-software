"""EvolutionRunStore and TrainingRunQueue: what the window shows and what it starts."""

import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.evolution_run_store.utils import (
    Run_End_Reason,
    Run_Network_Size,
    Run_Seconds_Left,
    Run_Time_Left,
)
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Next_Round, Queue_Update_Tried


class TestEvolutionRunStore:
    """States, progress and commands follow the files the trainers write."""

    @staticmethod
    def c_History(folder: Path, records: list[dict[str, Any]], tail: str = "") -> Path:
        """Write a history file."""
        try:
            folder.mkdir(parents=True, exist_ok=True)
            text = "\n".join(json.dumps(record) for record in records) + "\n" + tail
            (folder / "history.jsonl").write_text(text, encoding="utf-8")
            return folder
        except Exception:
            raise
        finally:
            pass

    def test_states_and_progress(self, tmp_path: Path) -> None:
        """Running, silent, finished, old-style and waiting runs are told apart."""
        try:
            store = EvolutionRunStore(tmp_path)
            generations = [{"generation": n, "best_dev_loss": 1.0 - n / 100} for n in range(50)]
            live = self.c_History(tmp_path / "live", generations, "{half")
            spec = {"name": "live", "minutes": 60, "kind": "neat"}
            EvolutionRunFolder(live).m_write_status(state="running", trained_seconds=225)
            row = store.m_read_run(spec)
            assert (row["state"], row["progress"], row["at"]) == ("running", 0.25, "Generation 50")
            assert row["seconds_left"] == 675.0 and len(row["curve"]) == 50
            status = json.loads((live / "status.json").read_text())
            status["updated"] = time.time() - 1000
            (live / "status.json").write_text(json.dumps(status))
            assert store.m_read_run(spec)["state"] == "interrupted"
            EvolutionRunFolder(live).m_write_status(state="finished")
            assert store.m_read_run(spec)["progress"] == 1.0
            self.c_History(tmp_path / "old", [{"step": 300, "best_dev_loss": 0.5, "dev_auc": 0.9}])
            old = store.m_read_run({"name": "old", "steps": 300})
            assert (old["state"], old["auc"], old["at"]) == ("finished", 0.9, "Step 300 of 300")
            assert store.m_read_run({"name": "none"})["state"] == "waiting"
        except Exception:
            raise
        finally:
            pass

    def test_time_left(self) -> None:
        """Limit or none, paused, over the limit, stale or waiting status, and the words."""
        try:
            def Left(state: str, planned: float = 1800.0, age: float = 0.0, **told: Any) -> str:
                """The text for a run whose status was written age seconds ago."""
                status = {"budget_seconds": 1800.0, "trained_seconds": 1080.0,
                          "updated": 10_000.0 - age, **told}
                return Run_Time_Left({"state": state, "status": status}, planned, now=10_000.0)

            assert Left("running") == "12 min left"
            assert Left("running", age=90.0) == "10 min left"
            assert Left("running", age=3600.0) == "10 min left"  # stands still, never jumps back
            assert Left("running", age=90.0, waiting=True) == "12 min left"
            assert Left("paused", age=90.0) == "12 min left"
            assert Left("running", trained_seconds=1750.0) == "under a minute left"
            assert Left("running", trained_seconds=1900.0) == "under a minute left"
            long = {"budget_seconds": 7200.0, "trained_seconds": 3300.0}
            assert Left("running", **long) == "1 h 05 min left"
            assert Left("running", budget_seconds=0.0) == ""
            assert Left("running", budget_seconds=0.0, left_seconds=300.0) == "5 min left"
            assert Run_Time_Left({"state": "running", "status": {}}, 1800.0, now=10_000.0) == ""
            assert Left("waiting") == "at most 30 min"
            assert Left("waiting", planned=0.0) == ""
            for state in ("finished", "stopped", "failed", "interrupted", "again"):
                assert Left(state) == ""
        except Exception:
            raise
        finally:
            pass

    def test_time_left_inside_a_generation(self, tmp_path: Path) -> None:
        """A NEAT run tells its time once per generation, and ends after a complete one."""
        try:
            now = 1_000_000.0

            def Left(pace: float = 500.0, **status: Any) -> float | None:
                """Return the seconds left of a run with 30 minutes, 300 s of them used."""
                known = {"kind": "neat", "budget_seconds": 1800.0, "trained_seconds": 300.0,
                         "updated": now - 10.0, "counted_at": now - 200.0, **status}
                return Run_Seconds_Left({"state": "running", "status": known}, pace, now)

            assert Left() == 3 * 500.0 - 200.0, "1,500 s are three generations"
            assert Left(pace=400.0) == 4 * 400.0 - 200.0, "the fourth is completed too"
            assert Left(trained_seconds=1799.0) == 300.0, "the last one still goes on"
            assert Left(pace=0.0) == 1300.0, "the first one: nothing known"
            assert Left(pace=0.0, batches=12, batch_seconds=50.0) == 3 * 600.0 - 200.0
            assert Left(trained_seconds=1799.0, counted_at=now - 600.0) == 0.0, "slower than ever"
            assert Left(kind="hybrid", trained_seconds=1700.0) == 0.0, "it stops at its time"
            old = {"counted_at": None, "batches": 12, "batch_seconds": 40.0}
            assert Left(tested=5, **old) == 3 * 500.0 - 210.0, "from before it told the moment"
            assert Left(tested=11, **old) == 3 * 500.0 - 10.0, "maybe the last generation's"
            link = EvolutionRunFolder(tmp_path)
            link.m_write_status(trained_seconds=1.0)
            told = link.m_read_status()["counted_at"]
            link.m_write_status(tested=1)
            assert link.m_read_status()["counted_at"] == told <= link.m_read_status()["updated"]
        except Exception:
            raise
        finally:
            pass

    def test_rows_carry_the_time_left(self, tmp_path: Path) -> None:
        """A planned run shows the most it gets, a training one the rest, a GRU that of all GRUs."""
        try:
            store = EvolutionRunStore(tmp_path)
            spec = {"name": "run", "kind": "neat"}
            assert store.m_read_run(spec)["left"] == "at most 15 min"  # the set time
            EvolutionRunFolder(tmp_path / "run").m_write_status(
                state="paused", trained_seconds=600.0, budget_seconds=1800.0
            )
            assert store.m_read_run(spec)["left"] == "20 min left"
            gru = {"name": "gru", "kind": "gru"}
            assert store.m_read_run(gru)["left"] == ""
            EvolutionRunFolder(tmp_path / "gru").m_write_status(state="running", left_seconds=125.0)
            assert store.m_read_run(gru)["left"] == "2 min left"
        except Exception:
            raise
        finally:
            pass

    def test_sizes_and_reasons_for_an_early_end(self) -> None:
        """A run that missed its generations or steps says why; networks are counted."""
        try:
            def Reason(state: str, status: dict[str, Any], done: int, patience: int = 0) -> str:
                """The text for a run that wanted 300 generations or steps in 10 minutes."""
                row = {"state": state, "status": status, "done": done}
                return Run_End_Reason(row, 10.0, 300, patience)

            used: dict[str, Any] = {
                "kind": "neat", "trained_seconds": 619.3, "budget_seconds": 600.0,
            }
            text = "Time limit of 10 min reached before 300 generations"
            assert Reason("finished", used, 26) == text
            assert Reason("finished", used, 300) == "" and Reason("running", used, 26) == ""
            gru = {"kind": "gru", "trained_seconds": 60.0, "budget_seconds": 600.0}
            assert Reason("finished", gru, 90, 5) == "No improvement in 5 checks before 300 steps"
            late = {"stopped_by": "the finish time was reached"}
            assert Reason("stopped", late, 9) == "Stopped: the finish time was reached"
            assert "crashed" in Reason("interrupted", {}, 9)
            layers = [0, 0, *[1] * N.OUTPUT_COUNT]
            small: dict[str, Any] = {
                "inputs": 16, "outputs": N.OUTPUT_COUNT, "layers": layers, "links": [[0]] * 40,
            }
            assert Run_Network_Size(small) == {"neurons": 2, "links": 40}
            assert Run_Network_Size({**small, "units": [2, 64]}) == {
                "neurons": 128, "links": 15360 + 24576 + 896,
            }
            assert Run_Network_Size({**small, "units": [3, 10], "widths": [12, 8, 10]}) == {
                "neurons": 30, "links": 1008 + 480 + 540 + 140,
            }
            assert Run_Network_Size({}) is None
        except Exception:
            raise
        finally:
            pass

    def test_a_gru_says_its_generation_and_step(self, tmp_path: Path) -> None:
        """Steps count through all generations; waiting and runs from before are told apart."""
        try:
            store = EvolutionRunStore(tmp_path)
            spec = {"name": "GRU 1", "folder": "gru", "kind": "gru", "minutes": 60}
            folder = self.c_History(tmp_path / "gru", [
                {"step": 1640, "generation": 2, "best_dev_loss": 0.5, "origin": "GRU 2"},
            ])
            link = EvolutionRunFolder(folder)
            link.m_write_status(state="running", kind="gru", trained_seconds=164.0,
                                generation=2, generations=5, waiting=False)
            row = store.m_read_run(spec)
            assert row["at"] == "Generation 2 of 5, step 640 of 1,000"
            assert row["progress"] == pytest.approx(1640 / 5000)
            assert row["seconds_left"] == pytest.approx(336.0)
            link.m_write_status(state="running", waiting=True)
            assert store.m_read_run(spec)["at"] == "Generation 2 of 5, waiting for the others"
            (folder / "history.jsonl").unlink()
            assert store.m_read_run(spec)["at"] == "Generation 2 of 5, waiting for the others"
            old = self.c_History(tmp_path / "before", [{"step": 4000, "best_dev_loss": 0.5}])
            (old / "settings.json").write_text('{"gru": {"steps": 0, "minutes": 10}}')
            EvolutionRunFolder(old).m_write_status(
                state="finished", kind="gru", trained_seconds=600.0
            )
            row = store.m_read_run({**spec, "folder": "before"})
            assert row["at"] == "Step 4,000" and row["ended"] == "Time limit of 10 min reached"
        except Exception:
            raise
        finally:
            pass

    def test_standard_plan_without_a_phase_file(self, tmp_path: Path) -> None:
        """A new user gets the full plan; HYBRID runs name their NEAT source."""
        try:
            phases = EvolutionRunStore(tmp_path / "new").m_read_phases()
            assert [(name, len(rows)) for name, rows in phases] == [
                ("NEAT", 5), ("GRU", 5), ("HYBRID", 5),
            ]
            specs = [row["spec"] for row in phases[1][1]]
            assert specs[4]["folder"] == "gru_seed4"
            assert not any("device" in spec for spec in specs)
            assert phases[2][1][3]["spec"]["source"] == "neat_seed3"
        except Exception:
            raise
        finally:
            pass

    def test_queue_ends_when_only_excluded_methods_are_left(self, tmp_path: Path) -> None:
        """With no runner for any open method the queue stops instead of waiting forever."""
        try:
            queue = TrainingRunQueue(EvolutionRunStore(tmp_path), tmp_path / "data")
            assert queue.m_run({"neat": 0, "gru": 0, "hybrid": 0}) == 0
            assert not queue.m_is_active() and not list(tmp_path.glob("*_seed*"))
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("good_round", [3, 0])
    def test_rounds_follow_until_one_is_accepted(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, good_round: int
    ) -> None:
        """New rounds start by themselves; an accepted network or the finish time ends them."""
        try:
            store = EvolutionRunStore(tmp_path)
            queue = TrainingRunQueue(store, tmp_path / "data")
            monkeypatch.setattr(TrainingRunQueue, "CHECK_SECONDS", 0.001)
            started: list[tuple[int, str]] = []

            def Finish(row: dict[str, Any]) -> Any:
                """Pretend that the run has trained and finished at once."""
                number = store.m_get_round()
                started.append((number, row["name"]))
                good = number == good_round and row["name"] == "NEAT 2"
                folder = self.c_History(
                    Path(row["folder"]), [{"generation": 1, "best_dev_loss": 1.0}]
                )
                facts = {"opening_error": 0.01 if good else 0.4, "noise": 0.01, "whisper": 0.0,
                         "kinds": [0.9 if good else 0.6] * 3, "placement": [0.1] * 5,
                         "width": [0.1] * 5, "links": 60, "neurons": 10}
                EvolutionRunFolder(folder).m_write_status(
                    state="finished", kind="neat", trained_seconds=1.0, facts=facts
                )
                if number == 4 and not good_round:  # the finish time comes in round 4
                    (tmp_path / queue.UNTIL_FILE).write_text("1.0", encoding="utf-8")
                return SimpleNamespace(poll=lambda: 0)

            monkeypatch.setattr(queue, "m_start_run", Finish)
            assert queue.m_run({"neat": 2, "gru": 0, "hybrid": 0}) == 0
            last = good_round or 4
            assert store.m_get_round() == last
            assert {number for number, _ in started} == set(range(1, last + 1))
            whole = [name for number, name in started if number == 1]
            assert sorted(whole) == [f"NEAT {number}" for number in range(1, 6)], "a whole round"
            if good_round:
                assert len(started) == 5 * last, "the round with the accepted one as well"
        except Exception:
            raise
        finally:
            pass

    def test_rounds_end_when_nothing_finishes(self, tmp_path: Path) -> None:
        """Failing runs do not start round after round; a run started by hand is awaited."""
        try:
            store = EvolutionRunStore(tmp_path)
            rows = [row for _, group in store.m_read_phases() for row in group]
            for row in rows:
                row["state"] = "failed"
            slots = {"neat": 1, "gru": 1, "hybrid": 1}
            assert not Queue_Next_Round(store, rows, slots)
            rows[0]["state"] = "running"
            assert Queue_Next_Round(store, rows, slots) and store.m_get_round() == 1
        except Exception:
            raise
        finally:
            pass

    def test_rounds_are_filed_and_kept(self, tmp_path: Path) -> None:
        """A new round moves runs with results into history; nothing filed can be trained."""
        try:
            store = EvolutionRunStore(tmp_path)
            with pytest.raises(ValueError):
                store.m_new_round()
            self.c_History(tmp_path / "gru_seed1", [{"step": 5, "best_dev_loss": 0.5}])
            assert store.m_new_round() == 2
            self.c_History(tmp_path / "round2/neat_seed0", [{"generation": 1, "best_dev_loss": 1}])
            assert store.m_new_round() == 3
            rounds = store.m_read_rounds()
            assert [name for name, _ in rounds] == ["Round 3 (current)", "Round 2", "Round 1"]
            assert [row["name"] for row in rounds[2][1]] == ["GRU 2"]
            assert rounds[2][1][0]["best"] == 0.5 and "kind" not in rounds[2][1][0]["spec"]
            phases = store.m_read_phases()
            assert [name for name, _ in phases] == ["NEAT", "GRU", "HYBRID"]
            assert all(row["state"] == "waiting" for _, rows in phases for row in rows)
            assert phases[2][1][0]["spec"]["source"] == "round3/neat_seed0"
        except Exception:
            raise
        finally:
            pass

    def test_model_of_a_run_is_drawable(self, tmp_path: Path) -> None:
        """A model file gives layers, links and its speech ranking; no file gives None."""
        try:
            store = EvolutionRunStore(tmp_path)
            assert store.m_read_model(tmp_path) is None
            count = N.OUTPUT_COUNT
            network = {"mean": [0.0] * 16, "layers": [0] * count, "links": [[0, 3, 1.5]],
                       "leak": [1.0] * count, "outputs": count}
            document = {"metadata": {"kind": "neat", "dev_auc": "0.84"},
                        "networks": {"main": network}}
            (tmp_path / "best_model.json").write_text(json.dumps(document), encoding="utf-8")
            model = store.m_read_model(tmp_path)
            assert model is not None
            assert (model["inputs"], model["outputs"], model["dev_auc"]) == (16, count, 0.84)
        except Exception:
            raise
        finally:
            pass

    def test_unfinished_runs_follow_a_finished_one(self, tmp_path: Path) -> None:
        """A run stopped by hand rests until another run of its method finishes."""
        try:
            store = EvolutionRunStore(tmp_path)
            queue = TrainingRunQueue(store, tmp_path / "data")
            rows = [row for _, group in store.m_read_phases() for row in group]
            seen: dict[str, str] = {}
            tried = {rows[0]["folder"], rows[5]["folder"], rows[6]["folder"]}
            for row in (rows[0], rows[5], rows[6]):
                row["state"] = "running"
            Queue_Update_Tried(rows, seen, tried)
            rows[5]["state"] = rows[0]["state"] = "stopped"
            Queue_Update_Tried(rows, seen, tried)
            assert not queue.m_is_ready(rows[5], rows, tried), "not at once"
            rows[6]["state"] = "finished"
            Queue_Update_Tried(rows, seen, tried)
            assert queue.m_is_ready(rows[5], rows, tried)
            assert not queue.m_is_ready(rows[0], rows, tried), "other methods are not concerned"
            tried.add(rows[5]["folder"])
            Queue_Update_Tried(rows, seen, tried)
            assert not queue.m_is_ready(rows[5], rows, tried), "one finish counts once"
            assert queue.m_change_slots({"neat": 0, "gru": 0, "hybrid": 0})
            assert queue.m_run({"neat": 0, "gru": 0, "hybrid": 0}) == 0
            assert not (tmp_path / queue.SLOTS_FILE).is_file()
        except Exception:
            raise
        finally:
            pass

    def test_queue_starts_continues_and_waits(self, tmp_path: Path) -> None:
        """A stopped run continues from its checkpoint for its remaining time; HYBRID waits."""
        try:
            store = EvolutionRunStore(tmp_path)
            queue = TrainingRunQueue(store, tmp_path / "data")
            record = {"generation": 9, "best_dev_loss": 1.0}
            folder = self.c_History(tmp_path / "neat_seed0", [record])
            EvolutionRunFolder(folder).m_write_status(state="stopped", trained_seconds=450)
            for number in (9, 10):
                (folder / f"checkpoint-{number}").write_bytes(b"")
            rows = [row for _, group in store.m_read_phases() for row in group]
            command = queue.m_command(rows[0])
            assert command[command.index("--checkpoint") + 1].endswith("checkpoint-10")
            assert command[command.index("--minutes") + 1] == "7.50"
            assert "--checkpoint" not in queue.m_command(rows[1])
            assert "--genome" not in queue.m_command(rows[10])
            (folder / "front_runner.pkl").write_bytes(b"")
            hybrid = queue.m_command(rows[10])
            assert hybrid[hybrid.index("--genome") + 1].endswith("front_runner.pkl")
            ready = queue.m_is_ready
            assert ready(rows[0], rows, set()) and not ready(rows[10], rows, set())
            slots = queue.s_Slots("neat=2,gru=1,hybrid=3")
            going: set[str] = set()
            assert queue.m_choose(rows[1:5], rows, going, slots) is rows[1]
            going |= {rows[1]["folder"], rows[2]["folder"]}
            assert queue.m_choose(rows[3:5], rows, going, slots) is None, "two NEAT are two"
            assert queue.m_choose(rows[3:10], rows, going, slots) is rows[5], "GRU has its own"
            live = [*rows[:5], {**rows[5], "state": "running"}, *rows[6:]]
            assert queue.m_choose(live[6:10], live, set(), slots) is None, "started by hand counts"
            slots = queue.s_Slots("neat=2,gru=1,hybrid=0")
            assert queue.m_choose(rows[2:10], rows, {rows[1]["folder"]}, slots) is rows[2]
            busy = {rows[1]["folder"], rows[2]["folder"]}
            assert queue.m_choose(rows[3:10], rows, busy, slots) is rows[5]
            assert queue.m_choose(rows[10:], rows, set(), slots) is None
            rows[0]["state"] = "finished"
            (folder / "front_runner.pkl").write_bytes(b"")
            assert ready(rows[10], rows, set()) and not queue.m_is_active()
            assert queue.s_Deadline("") == 0.0
            assert 0 < queue.s_Deadline("10:45") - time.time() <= 86_400
            assert queue.s_Deadline("-1:30") == -5400.0 and queue.s_Deadline(" -0:05") == -300.0
            for wrong in ("25:00", "soon", "10.45", "-90", "-0:00", "-1:75", "-"):
                with pytest.raises(ValueError):
                    queue.s_Deadline(wrong)
        except Exception:
            raise
        finally:
            pass
