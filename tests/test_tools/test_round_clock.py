"""A round lasts the set minutes: runs that take turns share them (30-minute rounds)."""

import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_settings import TrainingSettings

ALL: list[str] = ["gru"] * 6 + ["hybrid"] * 5 + ["neat"] * 6


class TestRoundClock:
    """The time of one run is the time of a part of the round divided by its turns."""

    def test_turns(self, tmp_path: Path) -> None:
        """Runners and the card's memory decide how many turns there are."""
        try:
            clock = RoundClock(EvolutionRunStore(tmp_path))
            slots = {"neat": 6, "gru": 6, "hybrid": 5}
            assert clock.m_minutes("hybrid", ALL, slots) == pytest.approx(15.0)
            assert clock.m_minutes("neat", ALL, slots) == pytest.approx(13.5), "it begins later"
            assert clock.m_minutes("hybrid", ALL, {**slots, "hybrid": 2}) == pytest.approx(5.0)
            assert clock.m_minutes("neat", ALL, {**slots, "neat": 3}) == pytest.approx(6.75)
            alone = clock.m_minutes("neat", ["neat"] * 6, slots)
            assert alone == pytest.approx(15.0), "without HYBRID it begins at once"
            room = 2 * clock.NEEDED["hybrid"] + 3 * clock.NEEDED["neat"]
            few = {**slots, "hybrid": 2}
            assert clock.m_minutes("neat", ALL, few, room) == pytest.approx((15.0 - 0.5) / 2)
            assert clock.m_minutes("neat", ALL, few, 0.0) >= clock.LOWEST, "one always trains"
        except Exception:
            raise
        finally:
            pass

    def test_typed_minutes(self, tmp_path: Path) -> None:
        """They are stored for all windows; impossible ones change nothing."""
        try:
            store = EvolutionRunStore(tmp_path)
            clock = RoundClock(store)
            assert clock.m_get() == {"gru": 15.0, "others": 15.0}
            assert clock.m_set({"gru": "10"}) == {"gru": 10.0, "others": 15.0}
            for wrong in ({"gru": 0}, {"others": "soon"}, {"others": 1e9}, {"others": math.nan}):
                with pytest.raises(ValueError):
                    clock.m_set(wrong)
            assert RoundClock(store).m_get() == {"gru": 10.0, "others": 15.0}
            (tmp_path / RoundClock.FILE).write_text("{broken")
            assert clock.m_get() == RoundClock.STANDARD
        except Exception:
            raise
        finally:
            pass

    def test_a_run_never_gets_more_than_its_own_limit(self, tmp_path: Path) -> None:
        """A shorter limit of the runner stays; memory of runs under way belongs to the round."""
        try:
            store = EvolutionRunStore(tmp_path)
            slots, plan = {"neat": 6, "gru": 6, "hybrid": 5}, TrainingSettings("hybrid")
            RoundClock(store).m_limit(plan, slots, set())
            assert plan.m_get("minutes") == 15.0
            plan.m_change({"minutes": 4})
            RoundClock(store).m_limit(plan, slots, set())
            assert plan.m_get("minutes") == 4.0
            rows = [row for _, group in store.m_read_phases() for row in group]
            running = {row["folder"] for row in rows if row["spec"]["kind"] == "hybrid"}
            limits = []
            for active in (set(), running):
                full: Any = SimpleNamespace(m_room=lambda: 0.0)
                plan.m_change({"minutes": 60})
                limits.append(RoundClock(store, full).m_limit(plan, slots, active))
            assert limits == [pytest.approx(3.0), pytest.approx(15.0)]
        except Exception:
            raise
        finally:
            pass

    def test_only_a_round_shares_its_time(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The queue gives a new run its share; a run started by hand keeps its own limit."""
        try:
            place = "tools.vad_training.training_run_queue.training_run_queue.Queue_Spawn"
            monkeypatch.setattr(place, lambda *_: None)
            store = EvolutionRunStore(tmp_path)
            RoundClock(store).m_set({"others": 5})
            (tmp_path / TrainingSettings.FILE).write_text(json.dumps({"neat": {"minutes": 40}}))
            queue = TrainingRunQueue(store, tmp_path / "data")
            rows = [row for _, group in store.m_read_phases() for row in group
                    if row["spec"]["kind"] == "neat"]
            queue.m_start_run(rows[0])
            monkeypatch.setattr(
                queue, "_TrainingRunQueue__m_slots", {"neat": 1, "gru": 0, "hybrid": 0}
            )
            queue.m_start_run(rows[1])
            minutes = [
                TrainingSettings.s_Load(Path(row["folder"]), "neat").m_get("minutes")
                for row in rows[:2]
            ]
            assert minutes[0] == 40.0 and minutes[1] == RoundClock.LOWEST
        except Exception:
            raise
        finally:
            pass
