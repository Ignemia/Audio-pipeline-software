"""The window "Voice specialists", drawn by the graphics card."""

import importlib
from pathlib import Path

from tools.app_log import AppLog
from tools.page_ui.page_modules import PageModules
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class VoiceSpecialists:
    """Shows the pages of tools/vad_training as they are; only what draws them is another."""

    FOLDER: str = "specialists"
    PART: str = "window"  # of the log
    PAGES: str = "tools.vad_training.specialist_studio"

    @staticmethod
    def s_Run(runs: str = K.DEFAULT_RUN_DIR, data: str = K.DATA_DIR) -> int:
        """Show the window until it is closed; returns the exit code.

        Opening it starts no training: that needs a click on its button.
        """
        try:
            AppLog.s_Begin(Path(runs) / VoiceSpecialists.FOLDER, VoiceSpecialists.PART)
            PageModules.s_Install()  # before the pages are imported
            return int(importlib.import_module(VoiceSpecialists.PAGES).SpecialistStudio().m_run(
                runs, data))
        except Exception as exc:
            AppLog.s_Error("the window ended", exc)
            raise
        finally:
            AppLog.s_End()
