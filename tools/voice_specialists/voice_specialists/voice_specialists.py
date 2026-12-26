"""The window "Voice specialists", drawn by the graphics card."""

import importlib

from tools.page_ui.page_modules import PageModules
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class VoiceSpecialists:
    """Shows the pages of tools/vad_training as they are; only what draws them is another."""

    PAGES: str = "tools.vad_training.specialist_studio"

    @staticmethod
    def s_Run(runs: str = K.DEFAULT_RUN_DIR, data: str = K.DATA_DIR) -> int:
        """Show the window until it is closed; returns the exit code.

        Opening it starts no training: that needs a click on its button.
        """
        try:
            PageModules.s_Install()  # before the pages are imported
            return int(importlib.import_module(VoiceSpecialists.PAGES).SpecialistStudio().m_run(
                runs, data))
        except Exception:
            raise
        finally:
            pass
