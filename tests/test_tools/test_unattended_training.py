"""Nobody is at the computer: crashes, hangs, files in use and double clicks are survived."""

import json
import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.design_store import DesignStore
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.formant_neat_trainer.utils import Formant_Restore
from tools.vad_training.manual_child_request import ManualChildRequest
from tools.vad_training.training_clock import TrainingClock
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import (
    Queue_Beat,
    Queue_Claim,
    Queue_Second_Chance,
    Queue_Silent,
)

SLOTS: dict[str, int] = {"neat": 2, "gru": 0, "hybrid": 0}
FACTS: dict[str, Any] = {
    "opening_error": 0.4, "kinds": [0.6] * 3, "noise": 0.5, "whisper": 0.0,
    "open_noise": 0.5, "placement": [0.5] * 5, "width": [0.5] * 5,
    "links": 60, "neurons": 10,
}


class TestUnattendedTraining:
    """The queue is real, only its training processes are pretended."""

    @staticmethod
    def c_Queue(folder: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Any, EvolutionRunStore]:
        """Return a fast queue on an empty runs folder."""
        try:
            monkeypatch.setattr(TrainingRunQueue, "CHECK_SECONDS", 0.001)
            store = EvolutionRunStore(folder)
            return TrainingRunQueue(store, folder / "data"), store
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Finish(row: dict[str, Any], state: str = "finished") -> Any:
        """Pretend that a run has trained; "running" is one that crashed without a word."""
        try:
            folder = Path(row["folder"])
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "history.jsonl").write_text('{"generation": 1, "best_dev_loss": 1.0}\n')
            EvolutionRunFolder(folder).m_write_status(state=state, facts=FACTS, trained_seconds=1.0)
            return SimpleNamespace(poll=lambda: 0 if state == "finished" else 1, kill=bool)
        except Exception:
            raise
        finally:
            pass

    def test_rounds_go_on_after_crashes_and_errors(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A crashed run is repeated once, a failed start too, and a read error costs nothing."""
        try:
            queue, store = self.c_Queue(tmp_path, monkeypatch)
            started: list[tuple[int, str]] = []
            read, looks = store.m_read_phases, [0]

            def Phases() -> Any:
                """Every tenth look at the plan fails."""
                looks[0] += 1
                if looks[0] % 10 == 9:
                    raise PermissionError("the file is in use")
                return read() if looks[0] % 10 != 5 else []

            def Start(row: dict[str, Any]) -> Any:
                """NEAT 1 crashes always, NEAT 2 at first, NEAT 3 cannot be started at first."""
                number, name = store.m_get_round(), row["name"]
                started.append((number, name))
                times = started.count((number, name))
                if name == "NEAT 3" and times == 1:
                    raise RuntimeError("no memory")
                if number == 4:
                    (tmp_path / queue.STOP_FILE).write_text("stop", encoding="utf-8")
                bad = name == "NEAT 1" or (name == "NEAT 2" and times == 1)
                return self.c_Finish(row, "running" if bad else "finished")

            monkeypatch.setattr(store, "m_read_phases", Phases)
            monkeypatch.setattr(queue, "m_start_run", Start)
            monkeypatch.setattr(TrainingRunQueue, "TROUBLES", 1000)
            assert queue.m_run(SLOTS) == 0 and store.m_get_round() == 4
            for number in (1, 2, 3):
                names = sorted(name for place, name in started if place == number)
                assert names == [f"NEAT {n}" for n in (1, 1, 2, 2, 3, 3, 4, 5)]
            assert not (tmp_path / queue.STATE_FILE).exists()
        except Exception:
            raise
        finally:
            pass

    def test_a_starting_run_is_not_started_again(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """NEAT 2 finishes while NEAT 3 loads its data: that one looks like a waiting run."""
        try:
            queue, _ = self.c_Queue(tmp_path, monkeypatch)
            started: list[str] = []
            looks: dict[str, int] = {}

            def Start(row: dict[str, Any]) -> Any:
                """A run is silent for a while, longer for every second one, then it is done."""
                name = row["name"]
                started.append(name)
                if len(started) > 5:
                    (tmp_path / queue.STOP_FILE).write_text("stop", encoding="utf-8")

                def Poll() -> int | None:
                    """Each look brings the end nearer."""
                    looks[name] = looks.get(name, 0) + 1
                    if looks[name] < (4 if int(name[-1]) % 2 else 9):
                        return None
                    if looks[name] in (4, 9):
                        self.c_Finish(row)
                    return 0

                return SimpleNamespace(poll=Poll, kill=bool)

            monkeypatch.setattr(queue, "m_start_run", Start)
            assert queue.m_run(SLOTS) == 0
            assert sorted(started[:5]) == [f"NEAT {number}" for number in range(1, 6)]
        except Exception:
            raise
        finally:
            pass

    def test_lasting_trouble_ends_the_queue(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An error that never goes away does not keep the computer busy for ever."""
        try:
            queue, store = self.c_Queue(tmp_path, monkeypatch)
            monkeypatch.setattr(store, "m_read_phases", list)
            assert queue.m_run(SLOTS) == 1 and not queue.m_is_active()
        except Exception:
            raise
        finally:
            pass

    def test_only_one_queue_works(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """A second click starts nothing, or twice as many runners would train."""
        try:
            queue, _ = self.c_Queue(tmp_path, monkeypatch)
            spawned: list[Any] = []
            place = "tools.vad_training.training_run_queue.training_run_queue.Queue_Spawn"
            monkeypatch.setattr(place, lambda *order: spawned.append(order))
            assert queue.m_start_queue(SLOTS) and queue.m_is_active()
            assert not queue.m_start_queue(SLOTS) and len(spawned) == 1
            state = tmp_path / queue.STATE_FILE
            assert Queue_Claim(state, 60.0), "the click itself is no other queue"
            assert not Queue_Claim(state, 60.0) and queue.m_run(SLOTS) == 1
            assert state.is_file(), "the working queue keeps its file"
            document = {**json.loads(state.read_text()), "updated": time.time() - 100.0}
            state.write_text(json.dumps(document))
            assert Queue_Claim(state, 60.0), "a dead queue blocks nothing"
        except Exception:
            raise
        finally:
            pass

    def test_a_run_that_is_starting_is_stopped_too(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It has no status yet, but the queue has started it."""
        try:
            queue, store = self.c_Queue(tmp_path, monkeypatch)
            row = store.m_read_phases()[0][1][0]
            Queue_Beat(tmp_path / queue.STATE_FILE, [row["folder"]], TrainingClock(0.0))
            assert row["state"] == "waiting" and queue.m_stop_all("time")
            link = EvolutionRunFolder(Path(row["folder"]))
            assert link.m_take_commands() == [(link.STOP, "time")]
            other = store.m_read_phases()[0][1][1]
            assert not EvolutionRunFolder(Path(other["folder"])).m_take_commands()
        except Exception:
            raise
        finally:
            pass

    def test_hanging_runs_are_found(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Silence counts only while the computer is awake; a sign of life starts it again."""
        try:
            now, signs = [1000.0], {}
            monkeypatch.setattr(
                "tools.vad_training.training_run_queue.utils.time.time", lambda: now[0]
            )

            def Wait(minutes: int, sign: float) -> list[str]:
                """Look once a minute."""
                found: list[str] = []
                for _ in range(minutes):
                    now[0] += 60.0
                    found = Queue_Silent([("run", sign, 900.0)], signs)
                return found

            assert Wait(15, 1.0) == []
            assert Wait(10, 2.0) == [] and signs["run"][1] == 540.0
            now[0] += 8 * 3600.0
            assert Wait(1, 2.0) == [], "it slept"
            assert Wait(10, 2.0) == ["run"]
            assert Queue_Silent([], signs) == [] and not signs
        except Exception:
            raise
        finally:
            pass

    def test_who_gets_a_second_chance(self) -> None:
        """Crashed runs do, once; stopped, unreadable and working ones do not."""
        try:
            def Row(name: str, state: str, at: str = "") -> dict[str, Any]:
                """Return what the store says about a run."""
                return {"folder": name, "state": state, "at": at, "spec": {"kind": "neat"}}

            rows = [Row("a", "failed"), Row("b", "interrupted"), Row("c", "stopped"),
                    Row("d", "failed", "unreadable"), Row("e", "failed"), Row("f", "interrupted")]
            tried = {"a", "b", "c", "d", "e", "f"}
            assert Queue_Second_Chance(rows, {"f"}, tried, {"e"}) == 2
            assert tried == {"c", "d", "e", "f"} and rows[0]["state"] == "interrupted"
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_translation_is_repeated_once(self, tmp_path: Path) -> None:
        """A broken one must not cost HYBRID its base, nor keep it waiting for ever."""
        try:
            store = EvolutionRunStore(tmp_path)
            row = store.m_read_phases()[1][1][0]
            self.c_Finish(row)
            (Path(row["folder"]) / "best_model.pt").write_bytes(b"gru")
            seeder = ChampionSeeder(store)
            leader = seeder.m_needs_translation()
            assert leader is not None
            link = EvolutionRunFolder(seeder.m_translation(leader))
            link.m_write_status(state="running", attempts=1)
            assert seeder.m_needs_translation() is None, "it is at work"
            link.m_write_status(state="failed")
            assert seeder.m_needs_translation() is not None
            link.m_write_status(state="failed", attempts=2)
            assert seeder.m_needs_translation() is None
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.skipif(os.name != "nt", reason="only Windows refuses to replace an open file")
    def test_a_file_that_is_being_read_can_be_replaced(self, tmp_path: Path) -> None:
        """The window reads a network at the moment in which the trainer saves a better one."""
        try:
            path = tmp_path / "best_model.json"
            path.write_text("old")
            handle = open(path, encoding="utf-8")  # noqa: SIM115
            threading.Timer(0.3, handle.close).start()
            EvolutionRunFolder.s_Write(path, b"new")
            assert path.read_text() == "new"
        except Exception:
            raise
        finally:
            pass

    def test_a_damaged_checkpoint_is_left_out(self, tmp_path: Path) -> None:
        """The one before it is used."""
        try:
            for number in (9, 19, 29, 39):
                (tmp_path / f"checkpoint-{number}").write_text(str(number))

            def Restore(path: str) -> int:
                """The computer was switched off while 29 was written."""
                number = int(Path(path).read_text())
                if number == 29:
                    raise EOFError("half a file")
                return number

            assert Formant_Restore(Restore, tmp_path / "checkpoint-29") == 19
        except Exception:
            raise
        finally:
            pass

    def test_a_run_without_checkpoint_starts_afresh(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """It broke off early: its network is set aside, or it could never start again."""
        try:
            queue, store = self.c_Queue(tmp_path, monkeypatch)
            row = store.m_read_phases()[0][1][0]
            self.c_Finish(row, "interrupted")
            folder = Path(row["folder"])
            (folder / "best_model.json").write_text("{}")
            place = "tools.vad_training.training_run_queue.training_run_queue.Queue_Spawn"
            monkeypatch.setattr(place, lambda command, *_: command)
            command = queue.m_start_run(store.m_read_run(row["spec"]))
            assert "--checkpoint" not in command and not (folder / "best_model.json").exists()
            assert (folder / "best_model.old").is_file() and (folder / "history.old").is_file()
        except Exception:
            raise
        finally:
            pass

    def test_designs_survive_an_early_crash(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A run that broke off before its first save gets the inserted networks again."""
        try:
            queue, store = self.c_Queue(tmp_path, monkeypatch)
            place = "tools.vad_training.training_run_queue.training_run_queue.Queue_Spawn"
            monkeypatch.setattr(place, lambda command, *_: command)
            row = store.m_read_phases()[0][1][0]
            designs = DesignStore(tmp_path)
            assert not designs.m_send(row, ManualChildRequest("network", 1))
            link = EvolutionRunFolder(Path(row["folder"]))

            def Count() -> int:
                """Start the run and count the networks it finds."""
                queue.m_start_run(store.m_read_run(row["spec"]))
                return [name for name, _ in link.m_take_commands()].count(link.CHILD)

            assert Count() == 1 and not designs.m_count_waiting()
            self.c_Finish(row, "failed")
            assert Count() == 1, "nothing was saved, so they are needed again"
            self.c_Finish(row, "stopped")
            (link.m_path / "checkpoint-9").write_text("saved")
            assert Count() == 0, "they live on in the saved population"
        except Exception:
            raise
        finally:
            pass

    def test_a_new_round_never_reuses_an_old_number(self, tmp_path: Path) -> None:
        """An unreadable plan must not look like round 1."""
        try:
            store = EvolutionRunStore(tmp_path)
            (tmp_path / store.PHASES_FILE).write_text('{"round": 7, "pha', encoding="utf-8")
            with pytest.raises(ValueError):
                store.m_new_round()
            assert not (tmp_path / "round2").exists()
        except Exception:
            raise
        finally:
            pass
