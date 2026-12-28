"""Starts one network of the program over, from nothing, while the others go on."""

import subprocess
import time
from pathlib import Path

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.process_end import ProcessEnd
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram


class NetworkRestart:
    """The window asks for it in a file. The round's process ends that training and puts its
    networks away; without such a process the window does it.

    Nothing is deleted: all goes to the legacy models. The joined network of this program and its
    smaller copy have the old network inside, so they go along.
    """

    FILE: str = "restart.json"
    REASON: str = "it starts over"

    def __init__(self, root: Path) -> None:
        """Bind the specialists' folder."""
        try:
            self.__m_root: Path = Path(root)
            self.__m_path: Path = self.__m_root / self.FILE
            self.__m_trouble: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize NetworkRestart") from exc
        finally:
            pass

    def m_asked(self) -> dict[str, float]:
        """Return the networks that still wait for it, and since when."""
        try:
            raw = StepFolder.s_Json(self.__m_path) or {}
            return {column: float(since) for column, since in raw.items()
                    if column in TrainingProgram.COLUMNS}
        except (TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, {})
        finally:
            pass

    def m_ask(self, column: str) -> bool:
        """Window: ask for a network to start over."""
        try:
            if column not in TrainingProgram.COLUMNS:
                raise ValueError(f"there is no network '{column}'")
            asked = {**self.m_asked(), column: time.time()}
            return StepFolder.s_Store(self.__m_path, asked).is_file()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Made(folder: Path | None, column: str) -> list[str]:
        """Return which networks of the program have this one inside, as far as they exist."""
        try:
            sounds = len(TrainingProgram.SOUNDS)
            after = max(sounds, TrainingProgram.COLUMNS.index(column) + 1)
            return [name for name in TrainingProgram.COLUMNS[after:]
                    if folder is not None and (folder / name).is_dir()]
        except Exception:
            raise
        finally:
            pass

    def m_is_possible(self, column: str) -> bool:
        """Return whether there is something of a network to put away."""
        try:
            return bool(LegacyModels(self.__m_root).m_of(column))
        except Exception as exc:
            return AppLog.s_Handled(exc, False)
        finally:
            pass

    def m_make_way(
        self, folder: Path | None, active: dict[str, subprocess.Popen[bytes]],
        tries: dict[str, int],
    ) -> bool:
        """The round's process: end the trainings that it concerns, then finish.

        active and tries are by the path of a step. Returns True while something is left to do.
        """
        try:
            asked = self.m_asked()
            if not asked:
                return False
            columns = {name for column in asked for name in (column, *self.s_Made(folder, column))}
            old = [name for name in active if StepFolder(Path(name)).m_column in columns]
            for name in old:
                ProcessEnd.s_End(Path(name), self.REASON)
                active[name].kill()  # also one that has not written anything yet
            if old:
                return True
            for name in [name for name in tries if StepFolder(Path(name)).m_column in columns]:
                del tries[name]
            return not self.m_finish(folder)
        except Exception:
            raise
        finally:
            pass

    def m_finish(self, folder: Path | None) -> bool:
        """Put the networks away that were asked for; False when a file is still in use."""
        try:
            asked, legacy = self.m_asked(), LegacyModels(self.__m_root)
            if not asked:
                return True
            made = {name for column in asked for name in self.s_Made(folder, column)}
            paths = {path for column in asked for path in legacy.m_of(column)}
            paths |= {folder / name for name in made if folder is not None}
            legacy.m_move(sorted(paths))
            if folder is not None:
                counts = StepFolder.s_Anew(folder)
                counts.update({name: counts.get(name, 0) + 1 for name in made | set(asked)})
                StepFolder.s_Store(folder / StepFolder.ANEW, dict(counts))
            EvolutionRunFolder.s_Delete(self.__m_path)
            print(f"started over: {', '.join(sorted(made | set(asked)))}", flush=True)
            self.__m_trouble = ""
            return True
        except ValueError as exc:  # it is tried again, so it is told only once
            AppLog.s_Expected(exc, None)
            if str(exc) != self.__m_trouble:
                self.__m_trouble = str(exc)
                print(f"not started over yet: {exc}", flush=True)
            return False
        finally:
            pass
