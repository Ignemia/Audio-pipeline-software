"""Likes: kept per runner, sent to live ones, handed over at every start, shown by the button."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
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

    def test_button_likes_and_takes_back(self, tmp_path: Path) -> None:
        """One click likes the drawn network, the next one takes it back."""
        try:
            ui = pytest.importorskip("customtkinter")
            from tools.vad_training.liked_bar import LikedBar

            window = None
            for _ in range(4):  # opening many windows in one process can fail once
                try:
                    window = ui.CTk()
                    break
                except Exception:
                    continue
            assert window is not None, "no window could be opened"
            window.withdraw()
            store, said = EvolutionRunStore(tmp_path), []
            row = dict(store.m_read_phases())["NEAT"][1]
            likes = LikedNetworkStore(tmp_path)
            bar = LikedBar(window, store, lambda: None, said.append)
            assert bar.m_show(row) and not bar.m_press(), "no network yet"
            link = EvolutionRunFolder(Path(row["folder"]))
            for number in (3, 4):
                link.m_save_winner(number, self.c_Network(float(number)))
                old = {**row, "folder": row["folder"], "state": "finished"}
                assert bar.m_show(old, number) and bar.m_press()
            assert len(likes.m_marks("NEAT 2")) == 2 and "next round" in said[-1]
            assert bar.m_show(old, 4, named=True)
            assert bar.m_press() and len(likes.m_marks("NEAT 2")) == 1
            assert "Taken back" in said[-1]
            assert bar.m_forget_all() and not likes.m_marks("NEAT 2")
            window.destroy()
        except Exception:
            raise
        finally:
            pass
