"""Starts and stops everything of one denoise node that runs beside the audio thread."""

from collections.abc import Callable

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_engine_switch import DenoiseEngineSwitch
from src.dsp_nodes.denoise.denoise_preview_copies import DenoisePreviewCopies
from src.dsp_nodes.denoise.denoise_rate_change import DenoiseRateChange


class DenoiseWorkerLifecycle:
    """Keeps the order of worker, loader, refused rate and previews; runs on the control thread."""

    def __init__(
        self,
        switch: DenoiseEngineSwitch,
        loader: DenoiseEngineLoader,
        rate_change: DenoiseRateChange,
        previews: DenoisePreviewCopies,
    ) -> None:
        """All four belong to the node; nothing starts yet."""
        try:
            self.__m_switch: DenoiseEngineSwitch = switch
            self.__m_loader: DenoiseEngineLoader = loader
            self.__m_rate_change: DenoiseRateChange = rate_change
            self.__m_previews: DenoisePreviewCopies = previews
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseWorkerLifecycle") from exc
        finally:
            pass

    def m_start(self, get_sample_rate: Callable[[], int]) -> ServiceResult[bool]:
        """Audio starts: run on the worker thread from now on, and so do the previews.

        get_sample_rate is asked late: a rate that was refused before is taken over here first.
        """
        try:
            prepared = self.__m_rate_change.m_prepare_start()
            if prepared.m_is_err():
                DspLog.s_Warning(
                    DenoiseConstants.MSG_RATE_REFUSED,
                    DenoiseConstants.LOG_COMPONENT,
                    reason=prepared.m_get_message(),
                )
            started = self.__m_switch.m_start()
            armed = self.__m_loader.m_arm()
            if armed and prepared.m_is_ok():
                armed = self.__m_rate_change.m_finish_start()
            is_original = not self.__m_switch.m_is_preview()  # previews have none of their own
            if is_original and not self.__m_previews.m_start(get_sample_rate()):
                DspLog.s_Warning(
                    DenoiseConstants.MSG_PREVIEWS_NOT_STARTED, DenoiseConstants.LOG_COMPONENT
                )
            if not armed:
                message = DenoiseConstants.MSG_LOADER_NOT_STARTED
                DspLog.s_Warning(message, DenoiseConstants.LOG_COMPONENT)
                if not self.__m_switch.m_is_ready():  # without it nothing is loaded
                    return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return started
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Audio stops: join the threads. The model stays loaded, except in a preview copy."""
        try:
            stopped = self.__m_switch.m_stop()
            self.__m_loader.m_disarm()
            if not self.__m_previews.m_stop():
                DspLog.s_Warning(
                    DenoiseConstants.MSG_PREVIEWS_NOT_STOPPED, DenoiseConstants.LOG_COMPONENT
                )
            if self.__m_switch.m_is_preview() and stopped.m_is_ok():
                self.__m_switch.m_set_aside()
                self.__m_rate_change.m_forget()
                self.__m_loader.m_unload()
            return stopped
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
