"""Remembers which speaker the user wants captured and runs its capture beside the engine."""

from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.loopback_target import LoopbackTarget
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class LoopbackTargetController:
    """Holds the wanted speaker; it is captured only while the engine runs.

    The engine calls m_set_target, m_start_wanted and m_stop under its lifecycle lock.
    """

    def __init__(self, loopback: LoopbackReferenceService) -> None:
        """Bind the capture and take over the speaker it was made with."""
        try:
            self.__m_loopback: LoopbackReferenceService = loopback
            self.__m_target: LoopbackTarget = LoopbackTarget(
                loopback.m_get_active_endpoint_id(), loopback.m_is_enabled()
            )
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackTargetController: {exc}") from exc
        finally:
            pass

    def m_is_wanted(self) -> bool:
        """Return True when speaker capture is wanted, running or not."""
        try:
            return self.__m_target.m_should_run
        except Exception:
            return False
        finally:
            pass

    def m_set_target(self, target: LoopbackTarget, is_engine_running: bool) -> ServiceResult[bool]:
        """Remember the speaker and capture it now when the engine runs.

        The wish stays also when the speaker cannot be opened: it is retried.
        """
        try:
            self.__m_target = target
            if is_engine_running and target.m_should_run:
                return self.__m_loopback.m_start_capture(target.m_device)
            self.__m_loopback.m_stop()
            if target.m_should_run:
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_ARMED)
            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_OFF)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc,
                RuntimeEventCategory.ENGINE,
                AudioEngineConstants.MSG_LOOPBACK_TARGET_FAILED,
                data=False,
            )
        finally:
            pass

    def m_start_wanted(self) -> bool:
        """Capture the wanted speaker, as the engine starts; False when none is captured."""
        try:
            if not self.__m_target.m_should_run:
                return False
            return self.__m_loopback.m_start_capture(self.__m_target.m_device).m_is_ok()
        except Exception:
            raise
        finally:
            pass

    def m_stop(self) -> bool:
        """End the capture, as the engine stops; the wish stays."""
        try:
            return self.__m_loopback.m_stop()
        except Exception:
            raise
        finally:
            pass
