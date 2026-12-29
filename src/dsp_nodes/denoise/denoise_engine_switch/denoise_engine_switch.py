"""Loads the engine that the settings ask for and switches it in and out with the audio."""

import threading
from collections.abc import Callable

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig


class DenoiseEngineSwitch:
    """Owns "the engine is in" and "audio runs"; the worker thread runs while both are true."""

    def __init__(
        self,
        worker: DenoiseInferenceWorker,
        loader: DenoiseEngineLoader,
        parameters: dict[str, object],
        prepare: Callable[[], bool],
    ) -> None:
        """parameters is the node's own settings. prepare sizes the node for a loaded engine;
        False keeps the engine switched off.
        """
        try:
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_loader: DenoiseEngineLoader = loader
            self.__m_parameters: dict[str, object] = parameters
            self.__m_prepare: Callable[[], bool] = prepare
            self.__m_config: DenoiseParameterConfig = DenoiseParameterConfig()
            self.__m_preview_model: str = ""  # set: the node is a preview copy
            self.__m_ready: bool = False
            self.__m_async: bool = False
            # guards ready against audio starting and against a rate change
            self.__m_lock: threading.Lock = threading.Lock()
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineSwitch") from exc
        finally:
            pass

    def m_set_preview_model(self, model: str) -> bool:
        """The node is a preview copy: it asks for this model, on the processor."""
        try:
            self.__m_preview_model = model
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_preview(self) -> bool:
        """Return True in a preview copy."""
        try:
            return bool(self.__m_preview_model)
        except Exception:
            return False
        finally:
            pass

    def m_get_asked(self) -> tuple[str, str]:
        """Return the model and device that are asked for now."""
        try:
            return self.__m_config.m_get_asked(self.__m_parameters, self.__m_preview_model)
        except Exception:
            return "", ""
        finally:
            pass

    def m_load(self, host_rate: int) -> ServiceResult[bool]:
        """Choose, load and switch in the engine now; blocks until it is warm."""
        try:
            if self.__m_ready:
                return ServiceResult.s_Ok(True, "")
            return self.__m_loader.m_load(*self.m_get_asked(), host_rate, self.m_switch_in)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_request(self, host_rate: int, sample_count: int) -> bool:
        """Audio thread: while audio runs, ask the loader to load in the background."""
        try:
            return self.__m_async and self.__m_loader.m_request(
                *self.m_get_asked(),
                host_rate,
                self.m_switch_in,
                sample_count,
                DenoiseParameterConfig.s_StabilityMs(self.__m_parameters),
            )
        except Exception:
            return False
        finally:
            pass

    def m_retry_after_download(self) -> bool:
        """After a finished download, let the next audio block load the model."""
        try:
            return self.__m_loader.m_retry_when_installed(*self.m_get_asked())
        except Exception:
            return False
        finally:
            pass

    def m_is_restart_required(self, model: str, device: str) -> bool:
        """Return True when this choice ("": the one asked for now) is not what runs."""
        try:
            asked_model, asked_device = self.m_get_asked()
            return self.__m_loader.m_is_restart_required(
                model or asked_model, device or asked_device
            )
        except Exception:
            return False
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True while the engine is switched in."""
        try:
            return self.__m_ready
        except Exception:
            return False
        finally:
            pass

    def m_is_async(self) -> bool:
        """Return True between the start and the stop of audio."""
        try:
            return self.__m_async
        except Exception:
            return False
        finally:
            pass

    def m_get_lock(self) -> threading.Lock:
        """While it is held no engine is switched in. Never taken on the audio thread."""
        try:
            return self.__m_lock
        except Exception as exc:
            raise RuntimeError("The switch lock is unavailable") from exc
        finally:
            pass

    def m_switch_in(self) -> bool:
        """An engine is loaded: size the node, start the worker when audio runs, switch it in.

        All of it under the lock, so a rate change comes before or after, never in between.
        """
        try:
            with self.__m_lock:
                if not self.__m_prepare():
                    return False
                if self.__m_async:
                    started = self.__m_worker.m_start()
                    if started.m_is_err():
                        DspLog.s_Warning(started.m_get_message(), DenoiseConstants.LOG_COMPONENT)
                        return False
                self.__m_ready = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_aside(self) -> bool:
        """The microphone passes through until the engine is switched in again."""
        try:
            self.__m_ready = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Audio starts: a switched-in engine gets its worker now."""
        try:
            with self.__m_lock:
                self.__m_async = True
                return self.__m_worker.m_start() if self.__m_ready else ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop(self) -> ServiceResult[bool]:
        """Audio stops: join the worker; the engine stays switched in."""
        try:
            with self.__m_lock:
                self.__m_async = False
                return self.__m_worker.m_stop()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
