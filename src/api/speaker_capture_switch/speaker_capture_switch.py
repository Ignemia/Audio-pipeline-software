"""Starts and stops the speaker capture with the need of the echo canceller."""

from src.audio import AudioEngineService, LoopbackTargetResolver
from src.dsp_graph import AudioPipelineService


class SpeakerCaptureSwitch:
    """Lets the engine capture the speakers while the echo canceller needs its reference."""

    def __init__(self, engine: AudioEngineService | None, pipeline: AudioPipelineService) -> None:
        """Without an engine there is nothing to switch."""
        try:
            self.__m_engine: AudioEngineService | None = engine
            self.__m_pipeline: AudioPipelineService = pipeline
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeakerCaptureSwitch") from exc
        finally:
            pass

    def m_sync(self) -> bool:
        """Run after every change of wires, solo or echo canceller values."""
        try:
            if self.__m_engine is None:
                return False
            target = LoopbackTargetResolver.s_ResolveForEcho(self.__m_pipeline)
            self.__m_engine.m_set_loopback_target(target.m_device, target.m_should_run)
            return True
        except Exception:
            return False
        finally:
            pass
