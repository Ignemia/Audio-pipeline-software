"""Likes: kept per runner, sent to live ones, handed over at every start."""

import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.liked_network import LikedNetwork
from tools.vad_training.liked_network_store import LikedNetworkStore


class TestLikedNetworkStore:
    """A network is anything with neurons and links."""

    @staticmethod
    def c_Network(weight: float) -> Any:
        """A tiny network with one link."""
        try:
            return SimpleNamespace(
                nodes={0: SimpleNamespace(bias=0.5, time_constant=1.0)},
                connections={(-1, 0): SimpleNamespace(weight=weight, enabled=True)},
            )
        except Exception:
            raise
        finally:
            pass

    def test_like_deliver_and_take_back(self, tmp_path: Path) -> None:
        """Files stay until the like is taken back; only a live runner is told at once."""
        try:
            store, folder = LikedNetworkStore(tmp_path), tmp_path / "round2/neat_seed1"
            row = {"name": "NEAT 2", "state": "waiting", "folder": str(folder)}
            first, second = (LikedNetwork(self.c_Network(w), "generation 7") for w in (1.0, 2.0))
            assert first.m_mark != second.m_mark
            assert first.m_mark == LikedNetwork(self.c_Network(1.0), "elsewhere").m_mark
            assert not store.m_like(row, first) and not folder.exists()
            row["state"] = "running"
            assert store.m_like(row, second) and store.m_like(row, second)
            assert store.m_marks("NEAT 2") == sorted((first.m_mark, second.m_mark))
            assert store.m_marks("NEAT 1") == []
            link = EvolutionRunFolder(folder)
            assert [command for command, _ in link.m_take_commands()] == [link.LIKE] * 2
            for _ in range(2):  # every start in this round
                assert store.m_deliver("NEAT 2", folder) == 2 == len(link.m_take_commands())
            assert (tmp_path / "liked/round1/NEAT 2").is_dir() and not store.m_previous()
            assert store.m_forget(row, first.m_mark) == 1
            assert link.m_take_commands() == [(link.FORGET, first.m_mark)]
            assert store.m_forget(row) == 1 and store.m_marks("NEAT 2") == []
        except Exception:
            raise
        finally:
            pass

    def test_commands_of_one_clock_tick_are_all_kept(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Every sender numbers its own files, though the clock of Windows stands still."""
        try:
            monkeypatch.setattr(time, "time_ns", lambda: 5)
            for word in ("first", "second"):
                EvolutionRunFolder(tmp_path).m_send_command(EvolutionRunFolder.LIKE, word)
            taken = EvolutionRunFolder(tmp_path).m_take_commands()
            assert [payload for _, payload in taken] == ["first", "second"]
        except Exception:
            raise
        finally:
            pass
