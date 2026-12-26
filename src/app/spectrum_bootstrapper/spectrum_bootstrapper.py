"""Composition helper wiring the live spectrum from the audio tap to its stream."""

from src.api import SpectrumStreamService
from src.dsp_graph import AudioPipelineService
from src.visualizer import SpectrumAnalyzerService, SpectrumTap


class SpectrumBootstrapper:
    """Builds the tap, the analyzer and the stream service of the live spectrum."""

    @staticmethod
    def s_Build(pipeline: AudioPipelineService) -> SpectrumStreamService:
        """Listen to the pipeline and return the stream; nothing is analysed without a viewer."""
        try:
            tap = SpectrumTap()
            if not pipeline.m_add_tap_sink(tap):
                raise RuntimeError("Spectrum tap was not accepted by the pipeline")
            analyzer = SpectrumAnalyzerService(tap, lambda: pipeline.m_sample_rate)
            return SpectrumStreamService(analyzer)
        except Exception as exc:
            raise RuntimeError(f"Spectrum wiring failed: {exc}") from exc
        finally:
            pass
