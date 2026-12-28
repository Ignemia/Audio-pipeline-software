"""Every GRU of a training, to pick one."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.pick_list import PickList


class GruList:
    """The networks that a GRU training kept; on_pick gets title, facts and the network."""

    COLUMNS: tuple[tuple[str, int], ...] = (
        ("Every GRU of this training", 200), ("Error", 70), ("Came from", 160),
    )
    LINES: int = 7
    DRAWING: str = "Only its drawing was kept, so its points cannot be measured."

    def __init__(self, parent: Any, on_pick: Callable[[str, str, dict[str, Any]], Any]) -> None:
        """Build the list; the owner places m_frame."""
        try:
            self.__m_on_pick: Callable[[str, str, dict[str, Any]], Any] = on_pick
            self.__m_known: list[dict[str, Any]] = []
            self.__m_list: PickList = PickList(parent, self.COLUMNS, self.m_pick)
            self.m_table: Any = self.__m_list.m_table
            self.m_table.configure(height=self.LINES)
            self.m_frame: Any = self.__m_list.m_frame
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize GruList: {exc}") from exc
        finally:
            pass

    def m_show(self, folder: Path, anew: bool) -> bool:
        """List the networks of a training; they are read again when there are more."""
        try:
            count = len(list((folder / CandidateLog.FOLDER).glob("*.json")))
            if anew or count != len(self.__m_known):
                self.__m_known = CandidateLog(folder).m_read()
            best = min((one["error"] for one in self.__m_known), default=0.0)
            return self.__m_list.m_show([
                (str(place), (f"Generation {one['generation']}, network {one['place']}",
                              f"{one['error']:.3f}", str(one["origin"])),
                 "good" if one["error"] == best else "")
                for place, one in enumerate(self.__m_known)
            ])
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_pick(self, key: str) -> bool:
        """Draw one of them."""
        try:
            one = self.__m_known[int(key)]
            told = "" if one[CandidateLog.HOME] else f"\n\n{self.DRAWING}"
            return bool(self.__m_on_pick(
                f"GRU of generation {one['generation']}, network {one['place']}",
                f"Error {one['error']:.3f}\nCame from {one['origin']}{told}", one))
        except (IndexError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
