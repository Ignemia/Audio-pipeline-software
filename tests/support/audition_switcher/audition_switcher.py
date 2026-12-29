"""Changes what the monitor plays, the way the app does it."""

from src.dsp_core import ServiceResult
from src.dsp_graph import AudioPipelineService, AuditionSelection


class AuditionSwitcher:
    """For a test that has no DSP thread: the switch runs at once in the calling thread."""

    @staticmethod
    def s_Switch(
        pipeline: AudioPipelineService, selection: AuditionSelection
    ) -> ServiceResult[bool]:
        """Prepare the clones of the selection and switch; return the answer of the pipeline."""
        try:
            return pipeline.m_switch_audition(selection, lambda switch: switch())
        except Exception:
            raise
        finally:
            pass
