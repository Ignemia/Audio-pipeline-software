"""The set number of runners holds during a round, and memory never blocks smaller runs."""

from pathlib import Path
from typing import Any

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.runner_places import RunnerPlaces


class TestRunnerPlaces:
    """Runs started last give way and may go on later."""

    @staticmethod
    def c_Rows(folders: list[Path], state: str) -> list[dict[str, Any]]:
        """Return HYBRID rows in this state."""
        try:
            return [{"folder": str(f), "name": f.name, "state": state,
                     "spec": {"kind": "hybrid"}} for f in folders]
        except Exception:
            raise
        finally:
            pass

    def test_fewer_runners_stop_the_newest(self, tmp_path: Path) -> None:
        """Once each; a stopped one is free to start again."""
        try:
            folders = [tmp_path / f"hybrid_seed{number}" for number in (4, 0, 2)]
            for folder in folders:
                folder.mkdir()
            active = [str(folder) for folder in folders]
            rows = self.c_Rows(folders, "running")
            places, tried = RunnerPlaces(), set(active)
            assert places.m_keep(rows, active, {"hybrid": 3}, tried) == []
            assert places.m_keep(rows, active, {"hybrid": 1}, tried) == active[1:]
            assert places.m_keep(rows, active, {"hybrid": 1}, tried) == [], "told once"
            assert EvolutionRunFolder(folders[2]).m_obey() < 0.0
            assert EvolutionRunFolder(folders[2]).m_read_status()["state"] == "stopped"
            rows[1]["state"] = rows[2]["state"] = "stopped"
            assert places.m_keep(rows, active[:1], {"hybrid": 1}, tried) == []
            assert tried == {active[0]}, "the stopped ones wait for a free place"
        except Exception:
            raise
        finally:
            pass

    def test_waiting_for_memory_is_said_once(self) -> None:
        """One line per run."""
        try:
            places, row = RunnerPlaces(), {"folder": "a", "name": "HYBRID 4"}
            assert places.m_say_full(row) and not places.m_say_full(row)
        except Exception:
            raise
        finally:
            pass

    def test_a_run_that_goes_on_is_not_over(self) -> None:
        """Also while it still reads stopped."""
        try:
            rows = [{"folder": "a", "state": "stopped"}, {"folder": "b", "state": "stopped"}]
            marked = RunnerPlaces.s_MarkActive(rows, {"a": None})
            assert [row["state"] for row in marked] == ["running", "stopped"]
        except Exception:
            raise
        finally:
            pass
