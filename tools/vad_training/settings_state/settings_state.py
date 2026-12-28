"""Everything that the user can set in the specialists' window, as one state."""

import copy
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.general_page import GeneralPage
from tools.vad_training.gpu_priority import GpuPriority
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.round_clock import RoundClock
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.stage_pause import StagePause
from tools.vad_training.stages_page import StagesPage
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_settings import TrainingSettings


class SettingsState:
    """Reads the state from the files and the pages, and puts parts of an earlier one back.

    Networks and trainings are no part of it: starting, stopping and "Start over" stay as they
    are.
    """

    PROGRAM: str = "program"
    RUNNERS: str = "runners"
    LIBRARY: str = "library"
    DRAFT: str = "draft"
    SHARES: str = "shares"
    FAVOURITE: str = "favourite"
    PAUSE: str = "pause"  # the round's process ends it too
    FILES: dict[str, str] = {"methods": TrainingSettings.FILE, "clock": RoundClock.FILE}
    EVALUATION: tuple[str, ...] = (
        StudioSettings.SCHEMES, StudioSettings.SIZES, StudioSettings.PRICE, StudioSettings.TEACHER)
    STORED: tuple[str, ...] = (
        *EVALUATION, StudioSettings.MIXES, StudioSettings.KEEP, StudioSettings.RANDOM,
        StudioSettings.FIRST)
    TITLES: dict[str, str] = {
        PROGRAM: "the program", RUNNERS: "the number of runners", LIBRARY: "the saved programs",
        DRAFT: "the evaluation", SHARES: "the priorities", FAVOURITE: "the prioritized network",
        PAUSE: "the pause after this stage", "methods": "the numbers of the methods",
        "clock": "the card and the copies of GRUs", StudioSettings.MIXES: "the training data",
        StudioSettings.KEEP: "keeping every network",
        StudioSettings.RANDOM: "the random networks at the start",
        StudioSettings.FIRST: "the new networks",
        **dict.fromkeys(EVALUATION, "the evaluation"),
    }

    def __init__(self, special: SpecialistRound, stages: StagesPage, general: GeneralPage) -> None:
        """Bind the pages that show what is set."""
        try:
            self.__m_special: SpecialistRound = special
            self.__m_root: Path = special.m_root
            self.__m_stages: StagesPage = stages
            self.__m_general: GeneralPage = general
            self.__m_library: ProgramLibrary = ProgramLibrary(special.m_root)
        except Exception as exc:
            raise RuntimeError("Failed to initialize SettingsState") from exc
        finally:
            pass

    def __m_file(self, name: str) -> bytes | None:
        """Return what a file holds; None without one."""
        try:
            return EvolutionRunFolder.s_Read(self.__m_root / name)
        except FileNotFoundError as exc:
            return AppLog.s_Expected(exc, None)
        finally:
            pass

    def m_take(self) -> dict[str, Any]:
        """Return the state as it is now."""
        try:
            priority, settings = GpuPriority(self.__m_root), self.__m_general.m_settings
            program, runners = self.__m_stages.m_choice()
            return {
                self.PROGRAM: program, self.RUNNERS: runners,
                self.LIBRARY: self.__m_library.m_files(),
                self.DRAFT: copy.deepcopy(self.__m_general.m_rating.m_draft),
                self.SHARES: priority.m_shares(), self.FAVOURITE: priority.m_get(),
                self.PAUSE: bool(StagePause(self.__m_root).m_asked()),
                **{name: self.__m_file(file) for name, file in self.FILES.items()},
                **{name: copy.deepcopy(settings.m_get(name)) for name in self.STORED},
            }
        except Exception as exc:
            raise ValueError(f"the settings cannot be read: {exc}") from exc
        finally:
            pass

    def m_put(self, values: dict[str, Any]) -> str:
        """Put values in place and show them; returns why not, or an empty text.

        The program comes first: it is the only part that can be refused, and then nothing else
        is changed.
        """
        try:
            if self.PROGRAM in values:
                problem = self.__m_stages.m_put(values[self.PROGRAM])
                if problem:
                    return problem
            general, priority = self.__m_general, GpuPriority(self.__m_root)
            for name, value in values.items():
                if name == self.RUNNERS:
                    self.__m_stages.m_set_runners(value)
                elif name == self.LIBRARY:
                    self.__m_library.m_put(value)
                elif name == self.DRAFT:
                    general.m_rating.m_draft = copy.deepcopy(value)
                elif name == self.SHARES:
                    priority.m_set_shares(value)
                elif name == self.FAVOURITE and priority.m_get() != value:
                    priority.m_toggle(value or priority.m_get())
                elif name == self.PAUSE:
                    self.__m_put_pause(value)
                elif name in self.FILES:
                    path = self.__m_root / self.FILES[name]
                    if value is None:
                        EvolutionRunFolder.s_Delete(path)
                    else:
                        EvolutionRunFolder.s_Write(path, value)
                elif name in self.STORED:
                    general.m_settings.m_set(name, copy.deepcopy(value))
            self.__m_stages.m_refresh()
            general.m_restore()
            return ""
        except (OSError, ValueError) as exc:
            return AppLog.s_Handled(exc, f"This cannot be stored: {exc}")
        finally:
            pass

    def __m_put_pause(self, wanted: bool) -> bool:
        """Ask for a pause after the stage that trains now, or for none."""
        try:
            progress = self.__m_special.m_progress()
            if progress is None:
                return False
            return StagePause(self.__m_root).m_ask(progress.m_stage if wanted else 0)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Words(names: Iterable[str]) -> str:
        """Return in words which parts these are."""
        try:
            return ", ".join(dict.fromkeys(SettingsState.TITLES[name] for name in names))
        except KeyError as exc:
            raise ValueError(f"there is no part {exc}") from exc
        finally:
            pass
