"""The timetable of a round."""

import json
import time
from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_schedule import RoundSchedule

SLOTS: dict[str, int] = {"neat": 6, "gru": 6, "hybrid": 3}


class TestRoundSchedule:
    """GRU, HYBRID 5, NEAT 5, the handover, HYBRID 3 and 4 with NEAT 1 to 4, and the end."""

    @staticmethod
    def c_Rows() -> dict[tuple[str, int], dict[str, Any]]:
        """Return five runs of each method, all waiting."""
        try:
            return {
                (kind, seed): {"spec": {"kind": kind, "seed": seed}, "state": "waiting",
                               "folder": f"no/{kind}{seed}", "rating": None}
                for kind in ("neat", "gru", "hybrid") for seed in range(5)
            }
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Turns(schedule: RoundSchedule, runs: dict[Any, dict[str, Any]]) -> set[Any]:
        """Return the places of the runs that may start."""
        try:
            rows = list(runs.values())
            ready = [row for row in rows if row["state"] == "waiting"]
            chosen = schedule.m_turns(rows, ready, SLOTS)
            return {RoundSchedule.s_Place(row) for row in chosen}
        except Exception:
            raise
        finally:
            pass

    def test_a_whole_round(self, tmp_path: Path) -> None:
        """Every part starts at its time, and the long runs end with the last ones."""
        try:
            schedule, runs = RoundSchedule(EvolutionRunStore(tmp_path)), self.c_Rows()
            gru = {("gru", seed) for seed in range(5)}
            assert self.c_Turns(schedule, runs) == gru
            for place in gru:
                runs[place]["state"] = "running"
            assert self.c_Turns(schedule, runs) == set()
            began = {"round": 1, "began": time.time() - 9.6 * 60.0}
            (tmp_path / RoundSchedule.FILE).write_text(json.dumps(began))
            assert self.c_Turns(schedule, runs) == {("hybrid", 4)}
            assert not schedule.m_is_handover(list(runs.values()), SLOTS)
            runs["hybrid", 4].update(state="running", rating=0.5)  # round 1: any network counts
            assert schedule.m_is_handover(list(runs.values()), SLOTS)
            assert self.c_Turns(schedule, runs) == {("hybrid", 0), ("hybrid", 1)}
            runs["hybrid", 4]["status"] = {"trained_seconds": 299.0}
            assert ("neat", 4) not in self.c_Turns(schedule, runs), "not 5 minutes yet"
            runs["hybrid", 4]["status"] = {"trained_seconds": 300.0}
            assert self.c_Turns(schedule, runs) == {("hybrid", 0), ("hybrid", 1), ("neat", 4)}
            ended = schedule.m_must_end(list(runs.values()), SLOTS)
            assert set(ended) == {runs[place]["folder"] for place in gru}
            for place in gru:
                runs[place]["state"] = "finished"
            for place in (("hybrid", 0), ("hybrid", 1), ("neat", 4)):
                runs[place]["state"] = "running"
            assert self.c_Turns(schedule, runs) == set()
            runs["hybrid", 0]["state"] = runs["hybrid", 1]["state"] = "finished"
            three = {"neat": 3, "gru": 6, "hybrid": 3}  # one place is HYBRID 5's and NEAT 5's
            rows = list(runs.values())
            ready = [row for row in rows if row["state"] == "waiting"]
            order = [RoundSchedule.s_Place(row) for row in schedule.m_turns(rows, ready, three)]
            assert order[0] == ("hybrid", 2) and order[2] == ("neat", 0), "in order of number"
            busy = [dict(row) for row in rows]
            for row in busy:
                if RoundSchedule.s_Place(row) in (("hybrid", 2), ("hybrid", 3), ("neat", 0),
                                                  ("neat", 1)):
                    row["state"] = "running"
            left = [row for row in busy if row["state"] == "waiting"]
            assert schedule.m_turns(busy, left, three) == [], "two places each are taken"
            gone = [row for row in busy if RoundSchedule.s_Place(row) != ("neat", 4)]
            assert schedule.m_turns(gone, left, three), "without a long run its place is free"
            second = {("hybrid", 2), ("hybrid", 3), *(("neat", seed) for seed in range(4))}
            assert self.c_Turns(schedule, runs) == second
            for place in second:
                runs[place]["state"] = "running"
            assert schedule.m_must_end(list(runs.values()), SLOTS) == []
            for place in second:
                runs[place]["state"] = "finished"
            last = schedule.m_must_end(list(runs.values()), SLOTS)
            assert set(last) == {runs["hybrid", 4]["folder"], runs["neat", 4]["folder"]}
        except Exception:
            raise
        finally:
            pass
