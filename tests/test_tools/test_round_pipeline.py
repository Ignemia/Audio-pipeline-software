"""The order of a round: GRU first, then HYBRID, and NEAT once HYBRID has its first winner."""

import json
import pickle
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.test_tools.test_unattended_training import FACTS
from tools.vad_training.champion_seeder import ChampionSeeder
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.round_pipeline import RoundPipeline
from tools.vad_training.training_run_queue import TrainingRunQueue


class TestRoundPipeline:
    """The queue is real, only its processes are pretended: each look is a step of training."""

    LOOKS: dict[str, int] = {"gru": 4, "hybrid": 40, "neat": 40}

    @staticmethod
    def c_Row(kind: str, state: str = "waiting", progress: float = 0.0) -> dict[str, Any]:
        """Return one run as the window sees it."""
        try:
            return {"spec": {"kind": kind}, "state": state, "folder": f"no/{kind}-{state}",
                    "progress": progress, "facts": {}, "status": {}, "rating": None}
        except Exception:
            raise
        finally:
            pass

    def test_order_of_a_round(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """No HYBRID before the last GRU and its copy, no NEAT before a tenth of HYBRID."""
        try:
            monkeypatch.setattr(TrainingRunQueue, "CHECK_SECONDS", 0.001)
            store = EvolutionRunStore(tmp_path)
            queue, events = TrainingRunQueue(store, tmp_path / "data"), []
            alive: dict[str, set[str]] = {"gru": set(), "hybrid": set(), "neat": set()}

            def Start(row: dict[str, Any]) -> Any:
                """Runs that train a little further each time the queue looks at them.

                The GRUs that train together come as one row with its family and end as one.
                """
                members, kind = [row, *row.get("family", ())], row["spec"]["kind"]
                folders, looks = [Path(member["folder"]) for member in members], [0]
                ahead = max((float(json.loads(path.read_text())["trained_seconds"])
                             for path in tmp_path.glob("hybrid_seed*/status.json")), default=0.0)
                for member, folder in zip(members, folders, strict=True):
                    folder.mkdir(parents=True, exist_ok=True)
                    events.append((kind, {key: len(names) for key, names in alive.items()}, ahead))
                    alive[kind].add(member["name"])
                    (folder / "history.jsonl").write_text('{"generation": 1, "best_dev_loss": 1}\n')
                    if kind == "gru":
                        (folder / "best_model.pt").write_bytes(b"gru")
                assert kind == "gru" or len(alive[kind]) <= 2, "the runners are a hard maximum"

                def Poll() -> int | None:
                    """Train on; the winner appears at the first look."""
                    looks[0] += 1
                    whole = self.LOOKS[kind]
                    over = looks[0] >= whole
                    for member, folder in zip(members, folders, strict=True):
                        link = EvolutionRunFolder(folder)
                        (folder / link.FRONT_RUNNER).write_bytes(pickle.dumps((1.0, None)))
                        link.m_write_status(
                            state="finished" if over else "running", facts=FACTS,
                            trained_seconds=900.0 * looks[0] / whole,
                        )
                        if over:
                            alive[kind].discard(member["name"])
                    return 0 if over else None

                return SimpleNamespace(poll=Poll, kill=bool)

            def Spawn(command: list[str], *_: Any) -> Any:
                """Copy the best GRU at once."""
                assert "translate" in command
                events.append(("copy", {key: len(names) for key, names in alive.items()}, 0.0))
                place = EvolutionRunFolder(Path(command[command.index("--run") + 1]))
                place.m_write_status(state="finished", copied=0.01)
                return SimpleNamespace(poll=lambda: 0, kill=bool)

            def Next(*_: Any) -> bool:
                """One round is enough."""
                return False

            place = "tools.vad_training.training_run_queue.training_run_queue"
            monkeypatch.setattr(f"{place}.Queue_Spawn", Spawn)
            monkeypatch.setattr(f"{place.rpartition('.')[0]}.utils.Queue_Spawn", Spawn)
            monkeypatch.setattr(f"{place}.Queue_Next_Round", Next)
            monkeypatch.setattr(f"{place}.Queue_Has_Room", lambda *_: True)
            monkeypatch.setattr(queue, "m_start_run", Start)
            assert queue.m_run({"neat": 2, "gru": 2, "hybrid": 2}) == 0
            kinds = [event[0] for event in events]
            assert sorted(kinds) == sorted(
                ["copy"] + 6 * ["gru"] + 5 * ["hybrid", "neat"]
            )
            assert kinds[:7] == 6 * ["gru"] + ["copy"] and kinds[7] == "hybrid"
            for kind, others, ahead in events:
                if kind in ("copy", "hybrid", "neat"):
                    assert others["gru"] == 0, "GRU is over"
                if kind == "neat":
                    assert ahead >= 90.0, "HYBRID was a tenth of its 15 minutes ahead"
            assert kinds.index("neat") < 12, "NEAT does not wait for the end of HYBRID"
        except Exception:
            raise
        finally:
            pass

    def test_nobody_waits_for_a_method_that_rests(self, tmp_path: Path) -> None:
        """Without GRU or HYBRID runs the next method starts at once."""
        try:
            order, row = RoundPipeline(EvolutionRunStore(tmp_path)), self.c_Row

            def Kinds(rows: list[dict[str, Any]], ready: list[int], copying: bool = False) -> set:
                """Return the methods that may start."""
                chosen = order.m_turns(rows, [rows[place] for place in ready], set(), copying)
                return {found["spec"]["kind"] for found in chosen}

            rows = [row("neat"), row("gru"), row("hybrid")]
            assert Kinds(rows, [0, 1, 2]) == {"gru"}
            assert Kinds(rows, [0, 2]) == {"hybrid"}, "GRU has no runners"
            assert Kinds(rows, [0, 2], True) == set(), "both wait for the copy"
            assert Kinds(rows, [0]) == {"neat"}, "HYBRID has none either"
            assert Kinds([row("neat"), row("gru", "running"), row("hybrid")], [0, 2]) == set()
            ended = [row("neat"), row("gru", "stopped"), row("hybrid", "stopped")]
            assert Kinds(ended, [0]) == {"neat"}, "stopped by hand"
            both = [row("neat"), row("hybrid", "interrupted"), row("hybrid"),
                    {**row("hybrid", "running", 0.5), "facts": FACTS, "folder": str(tmp_path)}]
            (tmp_path / EvolutionRunFolder.FRONT_RUNNER).touch()  # one HYBRID run is ahead
            first = order.m_turns(both, both[:3], set())
            assert first == [both[2], both[1], both[0]], "NEAT never takes HYBRID's memory"
        except Exception:
            raise
        finally:
            pass

    def test_head_start(self, tmp_path: Path) -> None:
        """A tenth of the time and a winner; six minutes count for a run without a limit."""
        try:
            order, row = RoundPipeline(EvolutionRunStore(tmp_path)), self.c_Row("hybrid", "running")
            row.update(folder=str(tmp_path), progress=0.2, facts=FACTS)
            assert not order.m_is_ahead(row), "no winner yet"
            (tmp_path / EvolutionRunFolder.FRONT_RUNNER).write_bytes(b"x")
            assert order.m_is_ahead(row)
            row["progress"] = 0.09
            assert not order.m_is_ahead(row)
            row["status"] = {"trained_seconds": 400.0}
            assert order.m_is_ahead(row)
            assert not order.m_is_ahead({**row, "spec": {"kind": "neat"}})
            assert ChampionSeeder.s_IsCopied({"state": "finished", "copied": 0.0})
            assert not ChampionSeeder.s_IsCopied({"state": "finished"})
        except Exception:
            raise
        finally:
            pass
