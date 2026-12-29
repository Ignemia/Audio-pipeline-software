"""Takes over a new device rate, also when the worker thread is too busy to stop for it."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_engine_switch import DenoiseEngineSwitch
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker


class DenoiseRateChange:
    """A refused rate is remembered: the model never goes on with the rate of the old device.

    Everything here runs on the control thread, except the switch-in after a refusal: that one
    waits for the worker on the loader's thread, and the microphone passes through until then.
    """

    def __init__(
        self,
        worker: DenoiseInferenceWorker,
        loader: DenoiseEngineLoader,
        take_rate: Callable[[int], ServiceResult[bool]],
        switch: DenoiseEngineSwitch,
    ) -> None:
        """take_rate sets the node to a rate and its engine aside; switch brings it back."""
        try:
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_loader: DenoiseEngineLoader = loader
            self.__m_take_rate: Callable[[int], ServiceResult[bool]] = take_rate
            self.__m_switch: DenoiseEngineSwitch = switch
            self.__m_wanted: int = 0  # a rate the worker has not taken yet; 0: none
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseRateChange") from exc
        finally:
            pass

    def m_change(self, sample_rate: int) -> ServiceResult[bool]:
        """Change the rate now; an error with nothing changed when the worker is too busy."""
        try:
            with self.__m_switch.m_get_lock():  # a load that ends now waits for the new rate
                is_ready = self.__m_switch.m_is_ready()
                if is_ready:
                    stopped = self.__m_worker.m_stop()
                    if stopped.m_is_err():
                        self.__m_wanted = sample_rate
                        return stopped
                result = self.__m_take_rate(sample_rate)
            if result.m_is_err():
                return result
            if not is_ready:
                self.__m_wanted = sample_rate if self.__m_wanted else 0
            elif not self.__m_finish():
                message = DenoiseConstants.MSG_SWITCH_IN_FAILED
                return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_prepare_start(self) -> ServiceResult[bool]:
        """Before audio starts: take a refused rate over, which sets the engine aside.

        A rate that is refused again stays wanted: the next start tries it once more.
        """
        try:
            with self.__m_switch.m_get_lock():
                if self.__m_wanted:
                    return self.__m_take_rate(self.__m_wanted)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_finish_start(self) -> bool:
        """The loader is armed: let it bring the engine back once the worker has stopped.

        Only after m_prepare_start took the rate over.
        """
        try:
            return not self.__m_wanted or self.__m_loader.m_request_switch_in(self.__m_finish)
        except Exception:
            return False
        finally:
            pass

    def m_forget(self) -> bool:
        """The engine is unloaded: the next one is loaded with the right rate anyway."""
        try:
            self.__m_wanted = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_finish(self) -> bool:
        """The worker stands still: size it for the new rate and switch the engine in."""
        try:
            self.__m_wanted = 0
            return self.__m_switch.m_switch_in()
        except Exception:
            return False
        finally:
            pass
