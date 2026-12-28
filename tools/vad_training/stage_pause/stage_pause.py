"""Lets a training program stop by itself at the end of the stage that trains."""

import json
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class StagePause:
    """The window asks for the pause in a file; the round's process reads it.

    The file holds the stage after which nothing new begins, and later that this has happened.
    Going on, or a new program, takes the pause away.
    """

    FILE: str = "pause.json"
    STAGE: str = "stage"
    DONE: str = "done"

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder."""
        try:
            self.__m_path: Path = Path(root) / self.FILE
        except Exception as exc:
            raise RuntimeError("Failed to initialize StagePause") from exc
        finally:
            pass

    def __m_read(self) -> tuple[int, bool]:
        """Return the stage, 0 for none, and whether the program has paused after it."""
        try:
            page = json.loads(EvolutionRunFolder.s_Read(self.__m_path))
            return int(page[self.STAGE]), bool(page[self.DONE])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            return AppLog.s_Expected(exc, (0, False))
        finally:
            pass

    def __m_write(self, stage: int, done: bool) -> bool:
        """Store both."""
        try:
            content = json.dumps({self.STAGE: stage, self.DONE: done}).encode("utf-8")
            self.__m_path.parent.mkdir(parents=True, exist_ok=True)
            return EvolutionRunFolder.s_Write(self.__m_path, content).is_file()
        except OSError as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_asked(self) -> int:
        """Return after which stage the program will pause, 0 for none."""
        try:
            stage, done = self.__m_read()
            return 0 if done else stage
        except Exception:
            raise
        finally:
            pass

    def m_paused(self) -> int:
        """Return after which stage the program has paused, 0 when it has not."""
        try:
            stage, done = self.__m_read()
            return stage if done else 0
        except Exception:
            raise
        finally:
            pass

    def m_ask(self, stage: int) -> bool:
        """Pause after this stage; 0 takes it back."""
        try:
            return self.__m_write(stage, False)
        except Exception:
            raise
        finally:
            pass

    def m_is_reached(self, stage: int) -> bool:
        """Return whether the pause was asked for after an earlier stage than the present one."""
        try:
            return 0 < self.m_asked() < stage
        except Exception:
            raise
        finally:
            pass

    def m_finish(self) -> bool:
        """Remember that the program has paused."""
        try:
            return self.__m_write(self.m_asked(), True)
        except Exception:
            raise
        finally:
            pass

    def m_go_on(self, anew: bool) -> bool:
        """Forget a pause that is over; for a program from its beginning one that was asked for."""
        try:
            return self.m_ask(0) if anew or self.m_paused() else False
        except Exception:
            raise
        finally:
            pass
