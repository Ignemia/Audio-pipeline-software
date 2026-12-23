"""Training time: preparing networks does not count, and runs may finish."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.network_pruner import NetworkPruner
from tools.vad_training.training_clock import TrainingClock
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Is_Training

CLOCK: str = "tools.vad_training.training_clock.training_clock.time.time"


class TestTrainingClock:
    """The clock alone, what counts as training, and a whole queue with it."""

    def test_eight_hours_of_training(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Waiting is left out; the end lies between 7:50 and 8:30."""
        try:
            now = [1000.0]
            monkeypatch.setattr(CLOCK, lambda: now[0])
            clock, hour = TrainingClock(-8 * 3600.0), 3600.0

            def Train(seconds: float) -> float:
                """Let time pass in minutes, as the queue sees it."""
                for _ in range(round(seconds / 60.0)):
                    now[0] += 60.0
                    clock.m_tick(True)
                return clock.m_get_trained()

            now[0] += 500.0
            assert clock.m_tick(False) == 0.0, "a translation does not count"
            assert Train(7.8 * hour) == pytest.approx(7.8 * hour) and clock.m_may_start()
            assert clock.m_get_end() == pytest.approx(now[0] + 0.2 * hour)
            Train(0.05 * hour)
            assert not clock.m_may_start() and not clock.m_is_over(0.0)
            assert not clock.m_is_too_long(5 * hour), "nothing is cut before the time is up"
            Train(0.15 * hour)
            assert not clock.m_is_too_long(1700.0) and clock.m_is_too_long(1900.0)
            assert not clock.m_is_over(500.0)
            Train(0.5 * hour)
            assert clock.m_is_over(0.0)
            slept = TrainingClock(-hour)
            now[0] += 9 * hour
            assert slept.m_tick(True) <= 600.0, "a night asleep is not training"
            stuck = TrainingClock(-hour)
            for _ in range(30):
                now[0] += 60.0
                stuck.m_tick(False)
            assert stuck.m_get_trained() == pytest.approx(600.0), "it cannot wait for ever"
        except Exception:
            raise
        finally:
            pass

    def test_a_time_of_day_and_no_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """10:45 stays a due time; without a limit nothing ends."""
        try:
            monkeypatch.setattr(CLOCK, lambda: 1000.0)
            due, free = TrainingClock(1100.0), TrainingClock(0.0)
            assert not due.m_is_over(10.0) and due.m_is_over(50.0)
            assert TrainingClock(1200.0).m_may_start() and not due.m_may_start()
            assert due.m_get_end() == 1100.0 and due.m_get_wanted() == 0.0
            assert not free.m_is_over(1e9) and free.m_get_end() == 0.0
            assert not due.m_is_too_long(1e9)
        except Exception:
            raise
        finally:
            pass

    def test_only_full_runners_count(self) -> None:
        """A free runner that has something to do stops the clock; one without work does not."""
        try:
            def Row(name: str, state: str) -> dict[str, Any]:
                """One run of the plan."""
                return {"folder": name, "state": state, "spec": {"kind": name.split()[0]}}

            neat, more = Row("neat 1", "running"), Row("neat 2", "waiting")
            hybrid = Row("hybrid 1", "waiting")
            slots = {"neat": 1, "gru": 2, "hybrid": 1}
            rows = [neat, more, hybrid]
            assert not Queue_Is_Training(rows, [more, hybrid], set(), slots), "HYBRID waits"
            assert not Queue_Is_Training(rows, [more], {"hybrid 1"}, slots), "it is starting"
            hybrid["state"] = "running"
            assert Queue_Is_Training(rows, [more], {"hybrid 1"}, slots), "GRU has nothing left"
            neat["state"] = hybrid["state"] = "finished"
            assert not Queue_Is_Training(rows, [more], set(), slots)
        except Exception:
            raise
        finally:
            pass

    def test_a_queue_lets_runs_finish(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """At the end nothing new starts, a run nearly done goes on, a long one is stopped."""
        try:
            store = EvolutionRunStore(tmp_path)
            queue = TrainingRunQueue(store, tmp_path / "data")
            monkeypatch.setattr(TrainingRunQueue, "CHECK_SECONDS", 0.001)
            now, started, stopped = [1e6], [], []

            def Minute() -> float:
                """Every look at the clock is half a minute later."""
                now[0] += 30.0
                return now[0]

            monkeypatch.setattr(CLOCK, Minute)
            left = {"NEAT 1": 4500.0, "NEAT 2": 9000.0}
            states: dict[str, str] = {}

            def Phases() -> list[tuple[str, list[dict[str, Any]]]]:
                """Two runs train as long as they need; three more would like to."""
                rows = []
                for number in range(1, 6):
                    name = f"NEAT {number}"
                    rows.append({
                        "name": name, "folder": str(tmp_path / name), "facts": {},
                        "status": {"updated": now[0]}, "at": "",
                        "state": states.get(name, "waiting"), "spec": {"kind": "neat"},
                        "seconds_left": left.get(name, 3600.0) - (now[0] - 1e6),
                    })
                    if rows[-1]["state"] == "running":
                        sent = EvolutionRunFolder(tmp_path / name).m_take_commands()
                        if sent:
                            stopped.append((name, sent[0][1]))
                            states[name] = "stopped"
                        elif rows[-1]["seconds_left"] <= 0.0:
                            states[name] = "finished"
                return [("NEAT", rows)]

            def Start(row: dict[str, Any]) -> Any:
                """Pretend to start a process."""
                started.append(row["name"])
                states[row["name"]] = "running"
                Path(row["folder"]).mkdir()
                return SimpleNamespace(
                    poll=lambda: None if states[row["name"]] == "running" else 0
                )

            monkeypatch.setattr(store, "m_read_phases", Phases)
            monkeypatch.setattr(queue, "m_start_run", Start)
            assert queue.m_run({"neat": 2}, "-1:10") == 0
            assert started == ["NEAT 1", "NEAT 2"] and states["NEAT 1"] == "finished"
            assert stopped == [("NEAT 2", "the training time was used up")]
        except Exception:
            raise
        finally:
            pass

    def test_a_far_too_large_network_keeps_its_quality(self) -> None:
        """The final cutting of HYBRID ignores the cut for size, which would excuse any loss."""
        try:
            rule = TrainingRating()
            facts: dict[str, Any] = {"opening_error": 0.1, "whisper": 0.0, "kinds": [0.9] * 3,
                                     "placement": [0.9] * 5, "width": [0.9] * 5,
                                     "neurons": 60, "links": 2600}
            worse = {**facts, "opening_error": 0.4, "links": 2000}
            assert abs(rule.m_rate(facts) - rule.m_rate(worse)) < 0.02, "both at the bottom"
            pruner = NetworkPruner({"links": 1}, 2.0)
            pruner.m_start_from(rule.m_quality(facts))
            assert pruner.m_offer("first", rule.m_quality(facts))
            assert not pruner.m_offer("bad", rule.m_quality(worse))
            assert json.dumps(facts) and rule.m_quality({}) == 0.0
        except Exception:
            raise
        finally:
            pass
