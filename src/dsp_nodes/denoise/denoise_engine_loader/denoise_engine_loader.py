"""Loads the one engine of the session, once, away from the audio thread."""

import threading
from collections.abc import Callable
from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import GpuSchedulingPriority
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseHealth


class DenoiseEngineLoader:
    """Remembers what was asked for and what runs, so a later change can ask for a restart."""

    def __init__(
        self, factory: Any, worker: DenoiseInferenceWorker, priority: GpuSchedulingPriority
    ) -> None:
        """Nothing is loaded yet."""
        try:
            self.__m_factory: Any = factory
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_priority: GpuSchedulingPriority = priority
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_engine_id: DenoiseEngineId | None = None
            self.__m_adapter_index: int = 0
            self.__m_preview_model: str = ""
            self.__m_request: tuple[str, str] = ("", "")
            self.__m_attempted: bool = False
            self.__m_loading: bool = False
            self.__m_no_model: bool = False
            self.__m_message: str = C.MSG_WAITING
            self.__m_priority_on: bool = False
            self.__m_priority_message: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineLoader") from exc
        finally:
            pass

    def m_use_processor(self, original: DenoiseEngineId | None) -> bool:
        """Preview copies: a DPDFNet model on the processor, whatever the live voice uses."""
        try:
            keep = original == DenoiseEngineId.DPDFNET_2
            model = DenoiseEngineId.DPDFNET_2 if keep else DenoiseEngineId.DPDFNET_8
            self.__m_preview_model = model.value
            return True
        except Exception:
            return False
        finally:
            pass

    def m_load(self, model: str, adapter: str, host_rate: int) -> ServiceResult[bool]:
        """Choose and start the engine; blocks until it is warm."""
        try:
            with self.__m_lock:
                self.__m_attempted = True
                self.__m_loading = True
                self.__m_message = C.MSG_LOADING
                result = self.__m_load_locked(model, adapter, host_rate)
                if result.m_is_err():
                    self.__m_message = result.m_get_message()
                self.__m_loading = False
                return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_load_locked(self, model: str, adapter: str, host_rate: int) -> ServiceResult[bool]:
        """Body of m_load."""
        try:
            on_processor = bool(self.__m_preview_model)
            model = self.__m_preview_model or model
            chosen = self.__m_factory.m_select(model, adapter)
            engine_id = chosen.m_get_data()
            self.__m_no_model = chosen.m_is_err() or engine_id is None
            if self.__m_no_model:
                return ServiceResult.s_Err(chosen.m_get_message(), StatusCode.ERROR, False)
            if on_processor and engine_id == DenoiseEngineId.INWORLD:
                return ServiceResult.s_Err(C.MSG_PREVIEW_NO_MODEL, StatusCode.ERROR, False)
            index = (
                C.PROCESSOR_INDEX
                if on_processor
                else self.__m_factory.m_get_adapter_index(adapter)
            )
            started = self.__m_worker.m_configure(host_rate, engine_id, index)
            if started.m_is_err():
                return started
            self.__m_engine_id = engine_id
            self.__m_adapter_index = index
            self.__m_request = (model, adapter)
            self.__m_message = chosen.m_get_message()
            return ServiceResult.s_Ok(True, self.__m_message)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_request(
        self, model: str, adapter: str, host_rate: int, on_loaded: Callable[[], bool]
    ) -> bool:
        """Audio thread: start loading in the background, once."""
        try:
            if self.__m_attempted:
                return False
            self.__m_attempted = True
            self.__m_loading = True
            threading.Thread(
                target=self.__m_load_in_background,
                args=(model, adapter, host_rate, on_loaded),
                name=C.LOADER_THREAD_NAME,
                daemon=True,
            ).start()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_load_in_background(
        self, model: str, adapter: str, host_rate: int, on_loaded: Callable[[], bool]
    ) -> bool:
        """Thread body of m_request."""
        try:
            return self.m_load(model, adapter, host_rate).m_is_ok() and on_loaded()
        except Exception:
            return False
        finally:
            pass

    def m_forget_failure(self) -> bool:
        """Allow another attempt; ignored once an engine runs."""
        try:
            if self.__m_engine_id is None and not self.__m_loading:
                self.__m_attempted = False
                self.__m_no_model = False
                self.__m_message = C.MSG_WAITING
            return not self.__m_attempted
        except Exception:
            return False
        finally:
            pass

    def m_retry_when_installed(self, model: str, adapter: str) -> bool:
        """Status thread: a download has finished, so the next audio block may load it."""
        try:
            if not self.__m_no_model or self.__m_loading:
                return False
            return self.__m_factory.m_select(model, adapter).m_is_ok() and self.m_forget_failure()
        except Exception:
            return False
        finally:
            pass

    def m_unload(self) -> bool:
        """Close the engine (preview copies only)."""
        try:
            self.__m_engine_id = None
            self.__m_attempted = False
            return self.__m_worker.m_close_engine()
        except Exception:
            return False
        finally:
            pass

    def m_is_loading(self) -> bool:
        """Return True while an engine starts."""
        try:
            return self.__m_loading
        except Exception:
            return False
        finally:
            pass

    def m_get_engine_id(self) -> DenoiseEngineId | None:
        """Return the engine of this session, or None."""
        try:
            return self.__m_engine_id
        except Exception:
            return None
        finally:
            pass

    def m_get_message(self) -> str:
        """Return why nothing runs, or why another engine than asked for runs."""
        try:
            return self.__m_message
        except Exception:
            return ""
        finally:
            pass

    def m_get_idle_health(self) -> DenoiseHealth:
        """Return the state while no engine runs."""
        try:
            if self.__m_loading:
                return DenoiseHealth.WARMING_UP
            if self.__m_no_model:
                return DenoiseHealth.MISSING_MODEL
            return DenoiseHealth.FAULT if self.__m_attempted else DenoiseHealth.OFF
        except Exception:
            return DenoiseHealth.FAULT
        finally:
            pass

    def m_is_restart_required(self, model: str, adapter: str) -> bool:
        """Return True when these settings would run something else than what runs now."""
        try:
            if self.__m_engine_id is None or (model, adapter) == self.__m_request:
                return False
            chosen = self.__m_factory.m_select(model, adapter)
            if chosen.m_is_err():
                return False
            if chosen.m_get_data() != self.__m_engine_id:
                return True
            return self.__m_factory.m_get_adapter_index(adapter) != self.__m_adapter_index
        except Exception:
            return False
        finally:
            pass

    def m_apply_priority(self, setting: str) -> bool:
        """Put denoise before or behind other programs on the graphics card; True when before."""
        try:
            engine = self.__m_worker.m_get_engine()
            if engine is None or self.__m_engine_id is None or not engine.m_uses_gpu():
                return False
            wanted = DenoiseParameterConfig.s_IsPriorityOn(setting, self.__m_engine_id.value)
            applied = self.__m_priority.m_apply(wanted, engine.m_get_process_handle())
            self.__m_priority_on = wanted and applied.m_is_ok()
            self.__m_priority_message = applied.m_get_message() if wanted else ""
            return self.__m_priority_on
        except Exception:
            return False
        finally:
            pass

    def m_is_priority_on(self) -> bool:
        """Return True when Windows accepted the higher priority."""
        try:
            return self.__m_priority_on
        except Exception:
            return False
        finally:
            pass

    def m_get_priority_message(self) -> str:
        """Return why the priority was refused, or an empty string."""
        try:
            return self.__m_priority_message
        except Exception:
            return ""
        finally:
            pass
