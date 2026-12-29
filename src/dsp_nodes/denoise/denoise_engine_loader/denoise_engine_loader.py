"""Loads the one engine of the session, once, away from the audio thread."""

import threading
from collections.abc import Callable

from src.common import WorkerThread
from src.dsp_core import DspLog, ModelSpeedResult, ServiceResult, StatusCode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_choice import DenoiseEngineChoice
from src.dsp_nodes.denoise.denoise_engine_qualifier import DenoiseEngineQualifier
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_speed_budget import DenoiseSpeedBudget
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseHealth, DenoiseLoadState
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory
from src.dsp_nodes.denoise.i_denoise_engine_planner import IDenoiseEnginePlanner


class DenoiseEngineLoader:
    """Remembers what was asked for and what runs, so a later change can ask for a restart."""

    def __init__(
        self,
        factory: IDenoiseEngineFactory,
        planner: IDenoiseEnginePlanner,
        worker: DenoiseInferenceWorker,
        speed_check: DenoiseSpeedCheck | None = None,
    ) -> None:
        """Nothing is loaded yet. speed_check replaces the paced startup timer in tests."""
        try:
            self.__m_planner: IDenoiseEnginePlanner = planner
            self.__m_worker: DenoiseInferenceWorker = worker
            self.__m_qualifier: DenoiseEngineQualifier = DenoiseEngineQualifier(
                factory, speed_check
            )
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_choice: DenoiseEngineChoice | None = None
            self.__m_refused: list[DenoiseEngineChoice] = []  # did not start or was too slow
            self.__m_speed_results: tuple[ModelSpeedResult, ...] = ()
            self.__m_is_timed: bool = True
            self.__m_request: tuple[str, str] = ("", "")
            self.__m_state: DenoiseLoadState = DenoiseLoadState.WAITING
            self.__m_message: str = DenoiseConstants.MSG_WAITING
            self.__m_wake: threading.Event = threading.Event()
            self.__m_job: tuple[str, str, int, Callable[[], bool], int, float] | None = None
            self.__m_switch_in: Callable[[], bool] | None = None
            self.__m_thread: WorkerThread = WorkerThread(
                DenoiseConstants.LOADER_THREAD_NAME, self.__m_serve
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseEngineLoader") from exc
        finally:
            pass

    def m_skip_timing(self) -> bool:
        """Preview copies: they never carry the live voice, so no speed check holds them up."""
        try:
            self.__m_is_timed = False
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
        block: int = 0,
        stability_ms: float = 0.0,
    ) -> ServiceResult[bool]:
        """Choose, start and time the engine; takes seconds, a first NPU start up to a minute.

        block and stability_ms say how fast it must be; block 0: not known yet. It counts as
        loading until on_loaded is through, so no false fault shows in between.
        """
        result: ServiceResult[bool] = ServiceResult.s_Err("", StatusCode.ERROR, False)
        try:
            with self.__m_lock:
                self.__m_state = DenoiseLoadState.LOADING
                self.__m_message = DenoiseConstants.MSG_LOADING
                budget = DenoiseSpeedBudget.s_ForBlock(block, host_rate, stability_ms)
                result = self.__m_load_locked(model, device, host_rate, budget)
                if result.m_is_err():
                    self.__m_message = result.m_get_message()
            self.__m_log_outcome(result)
            if result.m_is_ok() and on_loaded is not None and not on_loaded():
                result = self.__m_drop_engine(DenoiseConstants.MSG_SWITCH_IN_FAILED)
            return result
        except Exception as exc:
            result = ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
            return result
        finally:
            if self.__m_state == DenoiseLoadState.LOADING:  # NO_MODEL is set already
                loaded = result.m_is_ok()
                self.__m_state = DenoiseLoadState.LOADED if loaded else DenoiseLoadState.FAILED

    def __m_drop_engine(self, reason: str) -> ServiceResult[bool]:
        """Close an engine that could not be switched in, so a new attempt can be made."""
        try:
            with self.__m_lock:
                self.__m_choice = None
                self.__m_message = reason
                if not self.__m_worker.m_close_engine():
                    reason = f"{reason}. {DenoiseConstants.MSG_STILL_RUNNING}"
            DspLog.s_Warning(reason, DenoiseConstants.LOG_COMPONENT)
            return ServiceResult.s_Err(reason, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_log_outcome(self, result: ServiceResult[bool]) -> bool:
        """Write which model runs, or why none does, to the log."""
        try:
            choice = self.__m_choice
            if result.m_is_err() or choice is None:
                return DspLog.s_Warning(result.m_get_message(), DenoiseConstants.LOG_COMPONENT)
            return DspLog.s_Info(
                result.m_get_message(),
                DenoiseConstants.LOG_COMPONENT,
                running=choice.m_describe(),
            )
        except Exception:
            return False
        finally:
            pass

    def __m_load_locked(
        self, model: str, device: str, host_rate: int, budget: DenoiseSpeedBudget
    ) -> ServiceResult[bool]:
        """Body of m_load: take the first choice that starts and is fast enough."""
        speeds: list[ModelSpeedResult] = []
        try:
            planned = self.__m_planner.m_plan(model, device)
            choices = planned.m_get_data() or ()
            if planned.m_is_err() or not choices:
                self.__m_state = DenoiseLoadState.NO_MODEL
                return planned.m_as_error(False)
            if self.__m_worker.m_is_running():
                return ServiceResult.s_Err(
                    DenoiseConstants.MSG_STILL_RUNNING, StatusCode.ERROR, False
                )
            problems: list[str] = []
            self.__m_refused = []
            for choice in choices:
                started = self.__m_qualifier.m_start(
                    choice, budget if self.__m_is_timed else None
                )
                speed = self.__m_qualifier.m_get_last_speed()
                if speed is not None:
                    speeds.append(speed)
                engine = started.m_get_data()
                if started.m_is_err() or engine is None:
                    self.__m_refused.append(choice)
                    reason = started.m_get_message()
                    DspLog.s_Warning(
                        reason, DenoiseConstants.LOG_COMPONENT, refused=choice.m_describe()
                    )
                    problems.append(
                        DenoiseConstants.MSG_NOT_USABLE.format(
                            choice=choice.m_describe(), reason=reason
                        )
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
                    used = DenoiseConstants.MSG_USED.format(choice=choice.m_describe())
                    self.__m_message = f"{problems[0]}. {used}"
                return ServiceResult.s_Ok(True, self.__m_message)
            message = f"{DenoiseConstants.MSG_STAYS_OFF}. {problems[-1]}"
            return ServiceResult.s_Err(message, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            if speeds:
                self.__m_speed_results = tuple(speeds)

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
            return self.__m_thread.m_stop(DenoiseConstants.LOADER_STOP_WAIT_S).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_request(
        self,
        model: str,
        device: str,
        host_rate: int,
        on_loaded: Callable[[], bool],
        block: int,
        stability_ms: float,
    ) -> bool:
        """Audio thread: hand the load to the armed thread, once. Starts no thread."""
        try:
            waiting = self.__m_state == DenoiseLoadState.WAITING
            if not waiting or not self.__m_thread.m_is_running():
                return False
            self.__m_state = DenoiseLoadState.LOADING
            self.__m_job = (model, device, host_rate, on_loaded, block, stability_ms)
            self.__m_wake.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_request_switch_in(self, switch_in: Callable[[], bool]) -> bool:
        """Audio starts while the worker is still busy with the old rate: the armed thread waits
        for it and then calls switch_in. The loaded engine is kept.
        """
        try:
            if not self.__m_thread.m_is_running():
                return False
            self.__m_state = DenoiseLoadState.LOADING
            self.__m_switch_in = switch_in
            self.__m_wake.set()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_switch_in_requested(self) -> bool:
        """Loader thread: serve m_request_switch_in; given up when audio stops before that."""
        try:
            switch_in, self.__m_switch_in = self.__m_switch_in, None
            if switch_in is None:
                return False
            while self.__m_worker.m_stop().m_is_err():
                if self.__m_thread.m_is_stop_requested():
                    self.__m_state = DenoiseLoadState.LOADED
                    return False
            if switch_in():
                self.__m_state = DenoiseLoadState.LOADED
                return True
            self.__m_drop_engine(DenoiseConstants.MSG_SWITCH_IN_FAILED)
            self.__m_state = DenoiseLoadState.FAILED
            return False
        except Exception:
            self.__m_state = DenoiseLoadState.FAILED
            return False
        finally:
            pass

    def __m_serve(self) -> bool:
        """Thread body: load whatever was requested, also a request made just before a stop."""
        try:
            while self.__m_thread.m_begin_round():
                if self.__m_wake.wait(DenoiseConstants.LOADER_IDLE_S):
                    self.__m_load_requested()
            self.__m_load_requested()  # it keeps the outcome of the load itself
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_load_requested(self) -> bool:
        """Loader thread: run the waiting request, if there is one."""
        try:
            self.__m_wake.clear()
            self.__m_switch_in_requested()
            job, self.__m_job = self.__m_job, None
            return job is not None and self.m_load(*job).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_forget_failure(self) -> bool:
        """Allow another attempt; ignored once an engine runs."""
        try:
            if self.__m_choice is None and self.__m_state != DenoiseLoadState.LOADING:
                self.__m_state = DenoiseLoadState.WAITING
                self.__m_message = DenoiseConstants.MSG_WAITING
            return self.__m_state == DenoiseLoadState.WAITING
        except Exception:
            return False
        finally:
            pass

    def m_retry_when_installed(self, model: str, device: str) -> bool:
        """Status thread: a download has finished, so the next audio block may load it."""
        try:
            if self.__m_state != DenoiseLoadState.NO_MODEL:
                return False
            return self.__m_planner.m_plan(model, device).m_is_ok() and self.m_forget_failure()
        except Exception:
            return False
        finally:
            pass

    def m_unload(self) -> bool:
        """Close the engine (preview copies only)."""
        try:
            self.__m_choice = None
            if self.__m_state != DenoiseLoadState.LOADING:  # the running load says how it ends
                self.__m_state = DenoiseLoadState.WAITING
            return self.__m_worker.m_close_engine()
        except Exception:
            return False
        finally:
            pass

    def m_is_loading(self) -> bool:
        """Return True while an engine starts."""
        try:
            return self.__m_state == DenoiseLoadState.LOADING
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
            if self.__m_state == DenoiseLoadState.LOADING:
                return DenoiseHealth.WARMING_UP
            if self.__m_state == DenoiseLoadState.NO_MODEL:
                return DenoiseHealth.MISSING_MODEL
            if self.__m_state == DenoiseLoadState.WAITING:
                return DenoiseHealth.OFF
            return DenoiseHealth.FAULT
        except Exception:
            return DenoiseHealth.FAULT
        finally:
            pass

    def m_is_restart_required(self, model: str, device: str) -> bool:
        """Return True when these settings would start with something else than what runs now."""
        try:
            if self.__m_choice is None:
                return False
            if (model, device) == self.__m_request:
                return self.__m_can_now_run(model, device)
            choices = self.__m_planner.m_plan(model, device).m_get_data() or ()
            return bool(choices) and not choices[0].m_is_same(self.__m_choice)
        except Exception:
            return False
        finally:
            pass

    def __m_can_now_run(self, model: str, device: str) -> bool:
        """A substitute runs: return True once the model that was asked for has been downloaded.

        Automatic never asks for one, and a model refused at the start would be refused again.
        """
        try:
            running = self.m_get_engine_id()
            if model == DenoiseEngineId.AUTO.value or running == model:
                return False
            choices = self.__m_planner.m_plan(model, device).m_get_data() or ()
            if not choices or choices[0].m_engine_id.value != model:
                return False
            return not any(choices[0].m_is_same(refused) for refused in self.__m_refused)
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

    def m_get_speed_results(self) -> tuple[ModelSpeedResult, ...]:
        """Return what the last timed load measured, refused models included.

        Every timed load puts a new tuple here, so a reader can tell new results from old ones.
        """
        try:
            return self.__m_speed_results
        except Exception:
            return ()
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
