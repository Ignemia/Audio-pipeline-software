"""Starts and stops the speaker capture with the need of the echo canceller."""

from src.api.controller_constants import ControllerConstants
from src.audio import AudioEngineService, LoopbackTargetResolver
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult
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

    def m_sync(self) -> ServiceResult[bool]:
        """Run after every change of wires, solo or echo canceller values."""
        try:
            if self.__m_engine is None:
                return ServiceResult.s_Ok(False)
            target = LoopbackTargetResolver.s_ResolveForEcho(self.__m_pipeline)
            switched = self.__m_engine.m_set_loopback_target(target)
            if switched.m_is_ok():
                return switched
            return ServiceResult.s_Err(
                ControllerConstants.WARN_SPEAKER_CAPTURE.format(switched.m_get_message()),
                data=False,
            )
        except Exception as exc:
            return LoggedFailure.s_Answer(
                ControllerConstants.WARN_SPEAKER_CAPTURE.format(LoggedFailure.MSG_ADVICE),
                exc,
                RuntimeEventCategory.DEVICE,
                data=False,
            )
        finally:
            pass
