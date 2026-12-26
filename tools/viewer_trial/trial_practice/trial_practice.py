"""The settings that the trial may change: a copy, never the real ones."""

import shutil
from pathlib import Path

from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.studio_settings import StudioSettings


class TrialPractice:
    """The copy lies beside the runs folder and is made anew whenever the trial opens."""

    FOLDER: str = "dpg_trial"

    @staticmethod
    def s_Begin(runs: Path) -> StudioSettings:
        """Copy the settings of the specialists into a folder of its own and return the copy."""
        try:
            runs = Path(runs).resolve()
            folder = runs.parent / TrialPractice.FOLDER
            folder.mkdir(parents=True, exist_ok=True)
            real, copy = runs / SpecialistRound.FOLDER / StudioSettings.FILE, (
                folder / StudioSettings.FILE)
            if real.is_file():
                shutil.copyfile(real, copy)
            else:
                copy.unlink(missing_ok=True)
            return StudioSettings(folder)
        except OSError as exc:
            raise RuntimeError(f"the practice copy cannot be made: {exc}") from exc
        finally:
            pass
