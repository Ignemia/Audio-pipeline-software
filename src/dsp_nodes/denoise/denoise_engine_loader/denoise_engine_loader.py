"""Loads the one engine of the session, once, away from the audio thread."""

import math
import threading
from collections.abc import Callable

from src.common import WorkerThread
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    GpuSchedulingPriority,
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceInfo,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_output_check import DenoiseOutputCheck
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseHealth
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory


class DenoiseEngineLoader:
    """Remembers what was asked for and what runs, so a later change can ask for a restart."""

    def __init__(
        self,
        factory: IDenoiseEngineFactory,
        worker: DenoiseInferenceWorker,
        priority: GpuSchedulingPriority,
    ) -> None:
        """Nothing is loaded yet."""
        try:
            self.__m_factory: IDenoiseEngineFactory = factory
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_priority: GpuSchedulingPriority = priority
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_choice: DenoiseEngineChoice | None = None
            self.__m_preview_model: str = ""
            self.__m_request: tuple[str, str] = ("", "")
            self.__m_attempted: bool = False
            self.__m_loading: bool = False
            self.__m_no_model: bool = False
            self.__m_message: str = C.MSG_WAITING
            self.__m_priority_setting: str = ""
            self.__m_priority_on: bool = False
            self.__m_priority_message: str = ""
            self.__m_wake: threading.Event = threading.Event()
            self.__m_job: tuple[str, str, int, Callable[[], bool]] | None = None
            self.__m_thread: WorkerThread = WorkerThread(C.LOADER_THREAD_NAME, self.__m_serve)
            worker.m_set_on_restart(self.__m_renew_priority)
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

    def m_load(
        self,
        model: str,
        device: str,
        host_rate: int,
        on_loaded: Callable[[], bool] | None = None,
    ) -> ServiceResult[bool]:
        """Choose, start and time the engine; takes seconds, a first NPU start up to a minute.

        It counts as loading until on_loaded is through, so no false fault shows in between.
        """
        try:
            with self.__m_lock:
                self.__m_attempted = True
                self.__m_loading = True
                self.__m_message = C.MSG_LOADING
                result = self.__m_load_locked(model, device, host_rate)
                if result.m_is_err():
                    self.__m_message = result.m_get_message()
            if result.m_is_ok() and on_loaded is not None:
                on_loaded()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            self.__m_loading = False

    def __m_load_locked(self, model: str, device: str, host_rate: int) -> ServiceResult[bool]:
        """Body of m_load: take the first choice that starts and is fast enough."""
        try:
            is_preview = bool(self.__m_preview_model)
            if is_preview:
                model, device = self.__m_preview_model, InferenceConstants.KEY_PROCESSOR
            planned = self.__m_factory.m_plan(model, device)
            choices = planned.m_get_data() or ()
            self.__m_no_model = planned.m_is_err() or not choices
            if self.__m_no_model:
                return ServiceResult.s_Err(planned.m_get_message(), StatusCode.ERROR, False)
            if self.__m_worker.m_is_running():
                return ServiceResult.s_Err(C.MSG_STILL_RUNNING, StatusCode.ERROR, False)
            problems: list[str] = []
            for choice in choices:
                started = self.__m_start(choice, is_preview)
                engine = started.m_get_data()
                if started.m_is_err() or engine is None:
                    reason = started.m_get_message()
                    problems.append(
                        C.MSG_NOT_USABLE.format(choice=choice.m_describe(), reason=reason)
                    )
                    continue
                taken = self.__m_worker.m_configure(host_rate, engine)
                if taken.m_is_err():
                    engine.m_close()
                    return taken
                self.__m_choice = choice
                self.__m_request = (model, device)
                self.__m_message = planned.m_get_message()
                if problems:
                    used = C.MSG_USED.format(choice=choice.m_describe())
                    self.__m_message = f"{problems[0]}. {used}"
                return ServiceResult.s_Ok(True, self.__m_message)
            message = f"{C.MSG_STAYS_OFF}. {problems[-1]}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_start(
        self, choice: DenoiseEngineChoice, is_preview: bool
    ) -> ServiceResult[DenoiseEngine]:
        """Start one choice, time it, and compare its sound on kinds of chips that are new."""
        engine: DenoiseEngine | None = None
        try:
            created = self.__m_factory.m_create(choice)
            engine = created.m_get_data()
            if created.m_is_err() or engine is None:
                return ServiceResult.s_Err(created.m_get_message(), StatusCode.ERROR)
            started = engine.m_start()
            problem = started.m_get_message() if started.m_is_err() else ""
            if not problem and not is_preview:
                problem = self.__m_check_speed(engine)
            if not problem and choice.m_device.m_kind == InferenceDevice.NPU:
                problem = self.__m_check_output(engine, choice)
            if problem:
                engine.m_close()
                return ServiceResult.s_Err(problem, StatusCode.ERROR)
            engine.m_reset()
            return ServiceResult.s_Ok(engine, "")
        except Exception as exc:
            if engine is not None:
                engine.m_close()
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def __m_check_speed(self, engine: DenoiseEngine) -> str:
        """Return why the engine is too slow for this computer, or an empty string."""
        try:
            check = self.__m_factory.m_create_speed_check()
            p95_ms = check.m_measure(engine)
            if check.s_IsFastEnough(p95_ms):
                return ""
            if not math.isfinite(p95_ms):
                return C.MSG_UNSTABLE
            return C.MSG_TOO_SLOW.format(ms=p95_ms, limit=C.SPEED_LIMIT_P95_MS)
        except Exception as exc:
            return str(exc)
        finally:
            pass

    def __m_check_output(self, engine: DenoiseEngine, choice: DenoiseEngineChoice) -> str:
        """Return why the engine cannot be trusted, or an empty string."""
        reference: DenoiseEngine | None = None
        try:
            processor = InferenceDeviceInfo.s_Processor(C.NAME_THE_PROCESSOR)
            created = self.__m_factory.m_create(DenoiseEngineChoice(choice.m_engine_id, processor))
            reference = created.m_get_data()
            if created.m_is_err() or reference is None:
                return created.m_get_message()
            started = reference.m_start()
            if started.m_is_err():
                return started.m_get_message()
            compared = DenoiseOutputCheck().m_matches(engine, reference)
            return compared.m_get_message() if compared.m_is_err() else ""
        except Exception as exc:
            return str(exc)
        finally:
            if reference is not None:
                reference.m_close()

    def m_arm(self) -> bool:
        """Before audio runs: start the thread that waits for m_request."""
        try:
            return self.__m_thread.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_disarm(self) -> bool:
        """Audio stopped: end the waiting thread; a load that is under way still finishes."""
        try:
            return self.__m_thread.m_stop(C.LOADER_STOP_WAIT_S).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_request(
        self, model: str, device: str, host_rate: int, on_loaded: Callable[[], bool]
    ) -> bool:
        """Audio thread: hand the load to the armed thread, once. Starts no thread."""
        try:
            if self.__m_attempted or not self.__m_thread.m_is_running():
                return False
            self.__m_attempted = True
            self.__m_loading = True
            self.__m_job = (model, device, host_rate, on_loaded)
            self.__m_wake.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_serve(self) -> bool:
        """Thread body: load whatever was requested, also a request made just before a stop."""
        try:
            while self.__m_thread.m_should_run():
                if self.__m_wake.wait(C.LOADER_IDLE_S):
                    self.__m_load_requested()
            return self.__m_load_requested()
        except Exception:
            return False
        finally:
            pass

    def __m_load_requested(self) -> bool:
        """Loader thread: run the waiting request, if there is one."""
        try:
            self.__m_wake.clear()
            job, self.__m_job = self.__m_job, None
            return job is not None and self.m_load(*job).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_forget_failure(self) -> bool:
        """Allow another attempt; ignored once an engine runs."""
        try:
            if self.__m_choice is None and not self.__m_loading:
                self.__m_attempted = False
                self.__m_no_model = False
                self.__m_message = C.MSG_WAITING
            return not self.__m_attempted
        except Exception:
            return False
        finally:
            pass

    def m_retry_when_installed(self, model: str, device: str) -> bool:
        """Status thread: a download has finished, so the next audio block may load it."""
        try:
            if not self.__m_no_model or self.__m_loading:
                return False
            return self.__m_factory.m_plan(model, device).m_is_ok() and self.m_forget_failure()
        except Exception:
            return False
        finally:
            pass

    def m_unload(self) -> bool:
        """Close the engine (preview copies only)."""
        try:
            self.__m_choice = None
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
            return self.__m_choice.m_engine_id if self.__m_choice is not None else None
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

    def m_is_restart_required(self, model: str, device: str) -> bool:
        """Return True when these settings would start with something else than what runs now."""
        try:
            if self.__m_choice is None or (model, device) == self.__m_request:
                return False
            choices = self.__m_factory.m_plan(model, device).m_get_data() or ()
            return bool(choices) and not choices[0].m_is_same(self.__m_choice)
        except Exception:
            return False
        finally:
            pass

    def m_get_choice(self) -> DenoiseEngineChoice | None:
        """Return the model and device of this session, or None."""
        try:
            return self.__m_choice
        except Exception:
            return None
        finally:
            pass

    def m_is_on_game_card(self) -> bool:
        """Return True while the model shares the graphics card with games."""
        try:
            return self.__m_choice is not None and self.__m_choice.m_device.m_is_game_card
        except Exception:
            return False
        finally:
            pass

    def m_apply_priority(self, setting: str) -> bool:
        """Put denoise before or behind games on their graphics card; True when before.

        On any other device nobody competes with a game, so nothing is changed.
        """
        try:
            self.__m_priority_setting = setting
            engine = self.__m_worker.m_get_engine()
            choice = self.__m_choice
            if engine is None or choice is None or not self.m_is_on_game_card():
                return False
            wanted = DenoiseParameterConfig.s_IsPriorityOn(setting, choice.m_engine_id.value)
            applied = self.__m_priority.m_apply(wanted, engine.m_get_process_handle())
            self.__m_priority_on = wanted and applied.m_is_ok()
            self.__m_priority_message = applied.m_get_message() if wanted else ""
            return self.__m_priority_on
        except Exception:
            return False
        finally:
            pass

    def __m_renew_priority(self) -> bool:
        """Worker thread: a restarted engine is a new process with the normal priority."""
        try:
            return self.m_apply_priority(self.__m_priority_setting)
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
