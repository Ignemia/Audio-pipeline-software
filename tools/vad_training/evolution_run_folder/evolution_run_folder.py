"""One run's folder: what trainer and window tell each other through files."""

import itertools
import json
import os
import pickle
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from tools.app_log import AppLog


class EvolutionRunFolder:
    """The trainer writes status and winners, the window writes commands; each reads the other's.

    Files are replaced whole, so a reader never sees half of one. Pickles are our own files.
    """

    STATUS: str = "status.json"
    COUNTED: frozenset[str] = frozenset({"trained_seconds", "left_seconds"})
    FRONT_RUNNER: str = "front_runner.pkl"
    WINNERS: str = "winners"
    SENT: Iterator[int] = itertools.count()  # commands that this program has sent
    COMMANDS: str = "commands"
    PAUSE: str = "pause"
    RESUME: str = "resume"
    STOP: str = "stop"
    CHILD: str = "child"
    SETTINGS: str = "settings"
    RATING: str = "rating"
    AGAIN: str = "again"
    LIKE: str = "like"
    FORGET: str = "forget"
    FINISH: str = "finish"  # the schedule: end now, as a finished run

    def __init__(self, folder: Path) -> None:
        """Bind the folder; it may not exist yet."""
        try:
            self.m_path: Path = Path(folder)
            self.__m_own: dict[str, Any] = {}
            self.__m_asked: float = 0.0
            self.__m_later: list[tuple[str, Any]] = []
        except Exception as exc:
            raise RuntimeError("Failed to initialize EvolutionRunFolder") from exc
        finally:
            pass

    def m_write_status(self, **changes: Any) -> bool:
        """Merge changes into the status and mark it as fresh."""
        try:
            self.m_path.mkdir(parents=True, exist_ok=True)
            self.__m_own = self.__m_own or self.m_read_status()
            now = time.time()
            if self.COUNTED & changes.keys():
                self.__m_own["counted_at"] = now  # since then its time went on
            self.__m_own.update(changes, updated=now, pid=os.getpid())
            return self.__m_replace(self.STATUS, json.dumps(self.__m_own).encode("utf-8"))
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_read_status(self) -> dict[str, Any]:
        """Return the last status, or an empty dict."""
        try:
            return dict(json.loads(self.s_Read(self.m_path / self.STATUS)))
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_send_command(self, command: str, payload: Any = None) -> bool:
        """Window: ask the trainer for something; it answers between two generations."""
        try:
            (self.m_path / self.COMMANDS).mkdir(parents=True, exist_ok=True)
            AppLog.s_Debug("command to a training", command=command, training=str(self.m_path))
            sent = next(EvolutionRunFolder.SENT)  # two commands may share one clock tick
            name = f"{self.COMMANDS}/{time.time_ns():020d}-{sent:06d}-{os.getpid()}.cmd"
            return self.__m_replace(name, pickle.dumps((command, payload)))
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_take_commands(self) -> list[tuple[str, Any]]:
        """Trainer: return waiting commands in order and remove them."""
        try:
            taken = []
            for path in sorted((self.m_path / self.COMMANDS).glob("*.cmd")):
                try:
                    command = pickle.loads(self.s_Read(path))
                except Exception as exc:
                    AppLog.s_Failed(exc)
                    command = ("unreadable", path.name)
                if self.s_Delete(path):  # else it is taken next time, never twice
                    taken.append(command)
            return taken
        except OSError as exc:
            return AppLog.s_Expected(exc, [])
        finally:
            pass

    def m_obey(self) -> float:
        """Trainer: carry out pause, stop and finish; returns the seconds paused, -1 to end.

        Other commands wait for m_take_later.
        """
        try:
            paused, since = False, time.time()
            if since - self.__m_asked < 0.5:
                return 0.0
            self.__m_asked = since
            while True:
                for command, payload in self.m_take_commands():
                    if command in (self.STOP, self.AGAIN, self.FINISH):
                        state = {self.STOP: "stopped", self.AGAIN: "again"}.get(command, "finished")
                        self.m_write_status(state=state, stopped_by=payload or "")
                        return -1.0
                    if command in (self.PAUSE, self.RESUME):
                        paused = command == self.PAUSE
                    else:
                        self.__m_later.append((command, payload))
                if not paused:
                    waited = time.time() - since
                    if waited > 0.5:
                        self.m_write_status(state="running")
                    return waited
                self.m_write_status(state="paused")
                time.sleep(0.5)
        except Exception:
            raise
        finally:
            pass

    def m_take_later(self) -> list[tuple[str, Any]]:
        """Trainer: return the commands that came in while it obeyed, and forget them."""
        try:
            taken, self.__m_later = self.__m_later, []
            return taken
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_save_winner(self, generation: int, genome: Any) -> bool:
        """Trainer: keep the winner of a generation for the window."""
        try:
            (self.m_path / self.WINNERS).mkdir(parents=True, exist_ok=True)
            return self.__m_replace(f"{self.WINNERS}/{generation:06d}.pkl", pickle.dumps(genome))
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_read_genome(self, generation: int = -1) -> Any:
        """Return the winner of a generation, or the front runner for -1; None when missing."""
        try:
            if generation >= 0:
                name = f"{self.WINNERS}/{generation:06d}.pkl"
                return pickle.loads(self.s_Read(self.m_path / name))
            return self.m_read_file(self.FRONT_RUNNER)
        except (OSError, pickle.UnpicklingError, EOFError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_read_file(self, name: str) -> Any:
        """Return the network in one of the run's own files; None when missing."""
        try:
            stored = pickle.loads(self.s_Read(self.m_path / name))
            return stored[1] if isinstance(stored, tuple) else stored
        except (OSError, pickle.UnpicklingError, EOFError) as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_find_checkpoint(self) -> str:
        """Return the newest checkpoint file, or an empty string."""
        try:
            files = list(self.m_path.glob("checkpoint-*"))
            newest = max(files, key=lambda path: int(path.name.split("-")[1]), default=None)
            return str(newest) if newest is not None else ""
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, "")
        finally:
            pass

    @staticmethod
    def s_Read(path: Path) -> bytes:
        """Read a file; waits a moment while the other side is replacing it."""
        try:
            for _ in range(50):
                try:
                    return path.read_bytes()
                except PermissionError:
                    time.sleep(0.01)
            return path.read_bytes()
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def s_Delete(path: Path) -> bool:
        """Delete a file; waits a moment while it is in use."""
        try:
            for _ in range(50):
                try:
                    path.unlink(missing_ok=True)
                    return True
                except PermissionError:
                    time.sleep(0.01)
            return False
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    @staticmethod
    def s_Swap(partial: Path, path: Path) -> Path:
        """Put a finished file in its final place; waits while the other side is reading there.

        Windows refuses to replace a file that is open, even for a moment.
        """
        try:
            for _ in range(250):
                try:
                    return partial.replace(path)
                except PermissionError:
                    time.sleep(0.02)
            return partial.replace(path)
        except OSError:
            raise
        finally:
            pass

    @staticmethod
    def s_Write(path: Path, content: bytes) -> Path:
        """Write a file next to its final place, then swap it in."""
        try:
            partial = path.with_suffix(".tmp")
            partial.write_bytes(content)
            return EvolutionRunFolder.s_Swap(partial, path)
        except OSError:
            raise
        finally:
            pass

    def __m_replace(self, name: str, content: bytes) -> bool:
        """Write one of the run's files; False when that is not possible."""
        try:
            self.s_Write(self.m_path / name, content)
            return True
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass
