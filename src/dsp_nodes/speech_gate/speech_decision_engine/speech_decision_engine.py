"""Detector side of the speech gate: runner + worker -> smoother -> FSM, with warm-up."""

from collections.abc import Mapping
from typing import Any

import numpy as np

from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode, VoiceActivityState
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_state_machine import SpeechGateStateMachine
from src.dsp_nodes.speech_gate.speech_level_gate import SpeechLevelGate
from src.dsp_nodes.speech_gate.speech_probability_smoother import SpeechProbabilitySmoother
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory


class SpeechDecisionEngine:
    """Owns the VAD runner and turns hop probabilities into a gate decision.

    An injected runner (tests, offline tools) is pinned: backend/modelPath edits are still
    validated by building the backend, but the injected runner keeps running.
    """

    def __init__(
        self,
        runner: Any,
        config: SpeechGateParameterConfig,
        async_mode: bool,
        runner_factory: IVadRunnerFactory | None = None,
    ) -> None:
        """Bind (or build) the runner and create the worker, smoother and FSM."""
        try:
            self.__m_factory: IVadRunnerFactory = runner_factory or VadRunnerFactory()
            self.__m_pinned: bool = runner is not None
            self.__m_runner: Any = (
                runner
                if runner is not None
                else self.__m_factory.m_create_with_fallback(config.m_backend, config.m_model_path)
            )
            self.__m_async: bool = async_mode
            self.__m_worker: VadInferenceWorker = VadInferenceWorker()
            self.__m_smoother: SpeechProbabilitySmoother = SpeechProbabilitySmoother()
            self.__m_fsm: SpeechGateStateMachine = SpeechGateStateMachine()
            self.__m_level: SpeechLevelGate = SpeechLevelGate()
            self.__m_sample_rate: int = 0
            self.__m_warmup: int = C.WARMUP_HOPS
            self.__m_hop_buffer: np.ndarray = np.zeros(C.HOP_QUEUE_CAPACITY, dtype=np.float32)
            self.__m_since_hop: int = 0
            self.__m_last_probability: float = 0.0
            self.__m_drop_stale_hops: bool = False
            self.__m_used_choices: set[tuple[VadBackendId, str]] = {
                (config.m_backend, config.m_model_path)
            }
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SpeechDecisionEngine: {exc}") from exc
        finally:
            pass

    def m_configure_rate(self, sample_rate: int, config: SpeechGateParameterConfig) -> bool:
        """Point the worker resampler at sample_rate (worker restarted if running)."""
        try:
            self.__m_sample_rate = sample_rate
            level_ok = self.__m_level.m_configure(sample_rate, config.m_get(P.MIN_LEVEL_DB))
            return self.m_install_runner(self.__m_runner, config) and level_ok
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, config: SpeechGateParameterConfig) -> bool:
        """Push thresholds, timers, smoothing and the singing toggle."""
        try:
            fsm_ok = self.__m_fsm.m_configure(
                config.m_get(P.ON_THRESH),
                config.m_get(P.OFF_THRESH),
                config.m_get(P.ONSET_MS),
                config.m_get(P.MIN_HOLD_MS),
                config.m_get(P.HANGOVER_MS),
            )
            smoother_ok = self.__m_smoother.m_configure(
                config.m_get(P.SMOOTH_MS), self.m_get_hop_ms()
            )
            level_ok = self.__m_level.m_set_threshold(config.m_get(P.MIN_LEVEL_DB))
            singing_ok = self.__m_worker.m_set_singing_opens_gate(config.m_singing_opens_gate)
            return fsm_ok and smoother_ok and level_ok and singing_ok
        except Exception:
            return False
        finally:
            pass

    def m_install_runner(self, runner: Any, config: SpeechGateParameterConfig) -> bool:
        """Swap the backend only when the worker accepts it; the detector restarts (warm-up).

        A thread too busy to stop keeps its worker and runner until it ends; new ones take over.
        """
        try:
            was_running = self.__m_worker.m_is_running()
            is_left = was_running and self.__m_worker.m_stop().m_is_err()
            if is_left and runner is self.__m_runner:
                if self.__m_pinned:
                    self.__m_worker.m_start()  # takes the stop back
                    return False
                runner = self.__m_factory.m_create_with_fallback(
                    config.m_backend, config.m_model_path
                )
            if is_left:
                self.__m_worker = VadInferenceWorker.s_ReplaceBusy()
            configured_ok = self.__m_worker.m_configure(self.__m_sample_rate, runner).m_is_ok()
            if configured_ok:
                self.__m_runner = runner
            elif not is_left:
                self.__m_worker.m_configure(self.__m_sample_rate, self.__m_runner)
            self.m_restart()
            if was_running:
                self.__m_worker.m_start()
            return configured_ok and self.m_configure(config)
        except Exception:
            return False
        finally:
            pass

    def m_switch_backend(
        self, changes: Mapping[str, object], config: SpeechGateParameterConfig
    ) -> ServiceResult[bool]:
        """Build the detector for new backend/modelPath values; errors keep the old runner.

        A choice that was configured since the settings were loaded stays selectable without
        its model, so Cancel and rollback can always return to it (KD-046, KD-050).
        """
        try:
            backend = VadBackendId(changes.get(P.BACKEND, config.m_backend))
            path = str(changes.get(P.MODEL_PATH, config.m_model_path))
            if backend == config.m_backend and path == config.m_model_path:
                return ServiceResult.s_Ok(True, "")
            runner_result = self.__m_factory.m_create(backend, path)
            if runner_result.m_is_err() and path and path == config.m_model_path:
                default_path = C.DEFAULT_MODEL_PATH  # that file was chosen for the other detector
                runner_result = self.__m_factory.m_create(backend, default_path)
            runner = runner_result.m_get_data()
            if runner_result.m_is_err() or runner is None:
                if (backend, path) not in self.__m_used_choices:
                    return ServiceResult.s_Err(
                        runner_result.m_get_message(), StatusCode.ERROR, False
                    )
                runner = self.__m_factory.m_create_with_fallback(backend, path)
            if not self.__m_pinned and not self.m_install_runner(runner, config):
                return ServiceResult.s_Err(C.MSG_BACKEND_SWITCH_FAILED, StatusCode.ERROR, False)
            self.__m_used_choices.add((backend, path))
            return ServiceResult.s_Ok(True, C.MSG_RUNNER_OK)
        except Exception as exc:
            failed = f"{C.MSG_BACKEND_SWITCH_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_rebuild_if_changed(
        self, previous: tuple[VadBackendId, str], config: SpeechGateParameterConfig
    ) -> bool:
        """After a defaults restore, rebuild an unpinned runner whose backend/path changed."""
        try:
            self.__m_used_choices = {(config.m_backend, config.m_model_path)}
            if (config.m_backend, config.m_model_path) == previous or self.__m_pinned:
                return True
            return self.__m_rebuild(config)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_runner(
        self, config: SpeechGateParameterConfig, backend: str
    ) -> tuple[VadBackendId, str, Any] | None:
        """Off the DSP thread: build the runner for backend (runner None = already running).

        Returns None for a pinned runner or when backend changes nothing: the configured detector
        is another one and it runs. If that one is missing, backend may be a better fallback
        (KD-042). The result is handed to m_reload_runner by the caller, so no state is shared.
        """
        try:
            asked = VadBackendId.s_TryFromStr(backend)
            wanted = config.m_backend
            current = self.__m_runner
            running = current.m_get_backend_id() if current.m_is_ready() else None
            if self.__m_pinned or (wanted != asked and running == wanted):
                return None
            if running is not None and running == asked:
                return (config.m_backend, config.m_model_path, None)
            runner = self.__m_factory.m_create_with_fallback(config.m_backend, config.m_model_path)
            return (config.m_backend, config.m_model_path, runner)
        except Exception:
            return None
        finally:
            pass

    def m_reload_runner(
        self, config: SpeechGateParameterConfig, prepared: tuple[VadBackendId, str, Any] | None
    ) -> bool:
        """DSP thread: install a prepared runner, never build one; True when a model runs.

        A model that stands in for a missing one counts, the heuristic last resort does not.
        A missing or stale preparation (settings changed meanwhile) keeps the current runner.
        """
        try:
            if prepared is None or prepared[:2] != (config.m_backend, config.m_model_path):
                return False
            if prepared[2] is not None and not self.m_install_runner(prepared[2], config):
                return False
            stands_in = self.__m_runner.m_get_backend_id() != VadBackendId.HEURISTIC
            ready = bool(self.__m_runner.m_is_ready())
            return self.m_is_model_loaded(config) or (ready and stands_in)
        except Exception:
            return False
        finally:
            pass

    def __m_rebuild(self, config: SpeechGateParameterConfig) -> bool:
        """Control thread: build and install the runner for the current backend/path."""
        try:
            runner = self.__m_factory.m_create_with_fallback(config.m_backend, config.m_model_path)
            return self.m_install_runner(runner, config)
        except Exception:
            return False
        finally:
            pass

    def m_restore_backend(self, config: SpeechGateParameterConfig) -> bool:
        """Saved choice whose model is missing: keep it, run the fallback (KD-039)."""
        try:
            self.__m_used_choices.add((config.m_backend, config.m_model_path))
            return self.__m_pinned or self.__m_rebuild(config)
        except Exception:
            return False
        finally:
            pass

    def m_forget_decision(self) -> bool:
        """Back to silence without a new warm-up: fail-open would open the gate (KD-036)."""
        try:
            self.__m_smoother.m_reset(0.0)
            self.__m_fsm.m_reset()
            self.__m_level.m_reset()
            self.__m_since_hop = 0
            self.__m_last_probability = 0.0
            self.__m_drop_stale_hops = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restart(self) -> bool:
        """Reset smoother, FSM and hop bookkeeping; warm-up restarts."""
        try:
            self.__m_warmup = C.WARMUP_HOPS
            return self.m_forget_decision()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the worker (latched fault included) and restart the detector.

        False when its thread is too busy to stop: the thread keeps its objects and goes on.
        """
        try:
            was_running = self.__m_worker.m_is_running()
            if was_running and self.__m_worker.m_stop().m_is_err():
                self.m_restart()
                self.__m_worker.m_start()  # takes the stop back
                return False
            self.__m_worker.m_reset()
            self.m_restart()
            if was_running:
                self.__m_worker.m_start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_async(self) -> ServiceResult[bool]:
        """Start the inference thread and read decisions from its hop queue."""
        try:
            start_result = self.__m_worker.m_start()
            if start_result.m_is_ok():
                self.__m_async = True
                self.__m_since_hop = 0
            return start_result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async(self) -> ServiceResult[bool]:
        """Join the inference thread; inline inference starts only once that thread is gone."""
        try:
            stop_result = self.__m_worker.m_stop()
            self.__m_async = stop_result.m_is_err()
            return stop_result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the inference thread is alive."""
        try:
            return self.__m_worker.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_is_async(self) -> bool:
        """Return True in ASYNC_WORKER execution."""
        try:
            return self.__m_async
        except Exception:
            return False
        finally:
            pass

    def m_run(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """DSP thread: feed the worker and step smoother/FSM once per hop decision (KD-018 C1)."""
        try:
            self.__m_level.m_update(audio_buffer, sample_count)
            if not self.__m_async:
                return self.__m_run_inline(audio_buffer, sample_count)
            if self.__m_drop_stale_hops:  # decisions about audio from before the restart
                self.__m_worker.m_drain_hops(self.__m_hop_buffer)
                self.__m_drop_stale_hops = False
            self.__m_worker.m_push(audio_buffer, sample_count)
            count = self.__m_step_queued_hops()
            if count <= 0:
                self.__m_since_hop += sample_count
                return 0
            self.__m_since_hop = 0
            return count
        except Exception:
            return 0
        finally:
            pass

    def __m_run_inline(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """SYNCHRONOUS: infer and step in pieces whose decisions fit the hop queue."""
        try:
            count = 0
            for start in range(0, sample_count, DspBaseConstants.MAX_BLOCK_SAMPLES):
                end = min(start + DspBaseConstants.MAX_BLOCK_SAMPLES, sample_count)
                self.__m_worker.m_step_sync(audio_buffer[start:end], end - start)
                count += self.__m_step_queued_hops()
            return count
        except Exception as exc:
            raise RuntimeError("Inline speech detection failed") from exc
        finally:
            pass

    def __m_step_queued_hops(self) -> int:
        """Step smoother and FSM once per queued decision, oldest first."""
        try:
            count = self.__m_worker.m_drain_hops(self.__m_hop_buffer)
            for hop_index in range(count):
                self.__m_on_hop(float(self.__m_hop_buffer[hop_index]))
            return count
        except Exception as exc:
            raise RuntimeError("Stepping the queued hop decisions failed") from exc
        finally:
            pass

    def __m_on_hop(self, raw_probability: float) -> bool:
        """One hop: apply the level condition, smooth, then step the FSM unless warming up."""
        try:
            level_adjusted_probability = self.__m_level.m_apply(
                raw_probability, self.__m_fsm.m_is_open()
            )
            self.__m_last_probability = self.__m_smoother.m_step(level_adjusted_probability)
            if self.__m_warmup > 0:
                self.__m_warmup -= 1
                return True
            self.__m_fsm.m_step(self.__m_last_probability, self.m_get_hop_ms())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_input_level_db(self) -> float:
        """Return the input level envelope in dBFS (what minLevelDb is compared with)."""
        try:
            return self.__m_level.m_get_level_db()
        except Exception:
            return C.LEVEL_FLOOR_DB
        finally:
            pass

    def m_is_level_open(self) -> bool:
        """Return True while the input level satisfies minLevelDb (with hysteresis)."""
        try:
            return self.__m_level.m_is_level_open(self.__m_fsm.m_is_open())
        except Exception:
            return True
        finally:
            pass

    def m_is_faulted(self) -> bool:
        """Runner exception, runner not ready, or (async) no decision for STALL_MS."""
        try:
            if self.__m_worker.m_has_fault() or not self.__m_runner.m_is_ready():
                return True
            stall = DspUnitConverter.s_MsToSamples(C.STALL_MS, self.__m_sample_rate)
            return self.__m_async and self.__m_since_hop > stall
        except Exception:
            return True
        finally:
            pass

    def m_is_open(self) -> bool:
        """FSM decision (ACTIVE or HANGOVER)."""
        try:
            return self.__m_fsm.m_is_open()
        except Exception:
            return False
        finally:
            pass

    def m_get_state(self) -> VoiceActivityState:
        """Return the FSM phase."""
        try:
            return self.__m_fsm.m_get_state()
        except Exception:
            return VoiceActivityState.SILENT
        finally:
            pass

    def m_get_probability(self) -> float:
        """Return the last smoothed probability."""
        try:
            return self.__m_last_probability
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_warmup(self) -> int:
        """Return hops left before decisions are trusted."""
        try:
            return self.__m_warmup
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return the runner hop duration in milliseconds."""
        try:
            return float(self.__m_runner.m_get_hop_ms())
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_runner(self) -> Any:
        """Return the active runner."""
        try:
            return self.__m_runner
        except Exception:
            return None
        finally:
            pass

    def m_is_model_loaded(self, config: SpeechGateParameterConfig) -> bool:
        """Ready runner of the requested backend (or the pinned runner)."""
        try:
            ready = bool(self.__m_runner.m_is_ready())
            return ready and (
                self.__m_pinned or self.__m_runner.m_get_backend_id() == config.m_backend
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_worker(self) -> VadInferenceWorker:
        """Return the inference worker (telemetry: drops, inference time, delay)."""
        try:
            return self.__m_worker
        except Exception as exc:
            raise RuntimeError("VAD worker unavailable") from exc
        finally:
            pass
