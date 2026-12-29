"""Puts denoise before or behind games on the graphics card they share."""

from collections.abc import Callable

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_inference import GpuSchedulingPriority
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.enums import DenoiseGpuPriority


class DenoisePriorityController:
    """Remembers the setting, so that a restarted engine gets its priority back."""

    def __init__(
        self,
        worker: DenoiseInferenceWorker,
        priority: GpuSchedulingPriority,
        choice_source: Callable[[], DenoiseEngineChoice | None],
    ) -> None:
        """choice_source says which model runs on which device."""
        try:
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_priority: GpuSchedulingPriority = priority
            self.__m_choice_source: Callable[[], DenoiseEngineChoice | None] = choice_source
            self.__m_setting: str = ""
            self.__m_on: bool = False
            self.__m_is_app_first: bool = False  # the level of the app itself, not of a child
            self.__m_message: str = ""
            worker.m_set_on_restart(self.__m_renew)
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoisePriorityController") from exc
        finally:
            pass

    @staticmethod
    def s_IsPriorityOn(setting: str, engine_id: str) -> bool:
        """Resolve "auto": demanding models go first on the graphics card, small ones do not."""
        try:
            if setting == DenoiseGpuPriority.AUTO.value:
                return engine_id in DenoiseConstants.DEMANDING_ENGINES
            return setting == DenoiseGpuPriority.ON.value
        except Exception:
            return False
        finally:
            pass

    def m_apply_parameters(self, parameters: dict[str, object], is_preview: bool) -> bool:
        """Apply the setting among the node's parameters; previews leave the priority alone."""
        try:
            return not is_preview and self.m_apply(
                DenoiseParameterConfig.s_Text(parameters, DenoiseParamKeys.GPU_PRIORITY)
            )
        except Exception:
            return False
        finally:
            pass

    def m_apply(self, setting: str) -> bool:
        """Apply "auto", "on" or "off"; True when denoise now goes before games.

        On any device but the card of the game nobody competes, so an earlier priority goes back.
        """
        try:
            self.__m_setting = setting
            engine = self.__m_worker.m_get_engine()
            choice = self.__m_choice_source()
            if engine is None or choice is None or not choice.m_device.m_is_game_card:
                self.__m_give_back()
                self.__m_on = self.__m_is_app_first
                self.__m_message = ""
                return False
            wanted = self.s_IsPriorityOn(setting, choice.m_engine_id.value)
            applied = self.__m_set_level(wanted, engine)
            self.__m_on = wanted and applied.m_is_ok()
            self.__m_message = applied.m_get_message() if wanted else ""
            if wanted and applied.m_is_err():
                DspLog.s_Warning(self.__m_message, DenoiseConstants.LOG_COMPONENT)
            return self.__m_on
        except Exception:
            return False
        finally:
            pass

    def __m_give_back(self) -> bool:
        """Set the app itself back to Normal; an engine's own process took its level with it."""
        try:
            if self.__m_is_app_first:
                normal = self.__m_priority.m_apply(False)
                if normal.m_is_err():
                    DspLog.s_Warning(normal.m_get_message(), DenoiseConstants.LOG_COMPONENT)
                self.__m_is_app_first = normal.m_is_err()  # the next change tries again
            return True
        except Exception as exc:
            raise RuntimeError(f"Graphics priority not given back: {exc}") from exc
        finally:
            pass

    def __m_set_level(self, wanted: bool, engine: DenoiseEngine) -> ServiceResult[bool]:
        """Change the process that does the work, never the app in place of a missing one.

        An engine with its own process also ends the priority that the app had for the one before.
        """
        try:
            handle = engine.m_get_process_handle()
            process = handle.m_get_data()
            is_app = process == GpuSchedulingPriority.THIS_PROCESS
            if not is_app:
                self.__m_give_back()
            if handle.m_is_err() or process is None:
                return handle.m_as_error(False)
            applied = self.__m_priority.m_apply(wanted, process)
            if is_app and applied.m_is_ok():
                self.__m_is_app_first = wanted
            return applied
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_renew(self) -> bool:
        """Worker thread: a restarted engine is a new process with the normal priority."""
        try:
            return self.m_apply(self.__m_setting)
        except Exception:
            return False
        finally:
            pass

    def m_is_on(self) -> bool:
        """Return True when Windows accepted the higher priority."""
        try:
            return self.__m_on
        except Exception:
            return False
        finally:
            pass

    def m_get_message(self) -> str:
        """Return why the priority was refused, or an empty string."""
        try:
            return self.__m_message
        except Exception:
            return ""
        finally:
            pass
