"""Decision side of the speech gate: hop probabilities -> smoother -> FSM, with warm-up."""

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
    DspLog,
    ServiceResult,
    StatusCode,
    VoiceActivityState,
)
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.detector_runner_host import DetectorRunnerHost
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_state_machine import SpeechGateStateMachine
from src.dsp_nodes.speech_gate.speech_level_gate import SpeechLevelGate
from src.dsp_nodes.speech_gate.speech_probability_smoother import SpeechProbabilitySmoother
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class SpeechDecisionEngine:
    """Turns the hop probabilities of the detector into a gate decision.

    DetectorRunnerHost owns the detector; the engine only asks it for the worker and the runner.
    """

    def __init__(
        self,
        runner: VadModelRunner | None,
        config: SpeechGateParameterConfig,
        runner_factory: IVadRunnerFactory | None = None,
    ) -> None:
        """Create the detector host around runner (built when None), the smoother and the FSM."""
        try:
            self.__m_host: DetectorRunnerHost = DetectorRunnerHost(
                runner, config, runner_factory, self.m_restart, self.m_configure
            )
            self.__m_async: bool = False
            self.__m_smoother: SpeechProbabilitySmoother = SpeechProbabilitySmoother()
            self.__m_fsm: SpeechGateStateMachine = SpeechGateStateMachine()
            self.__m_level: SpeechLevelGate = SpeechLevelGate()
            self.__m_sample_rate: int = 0
            self.__m_warmup: int = SpeechGateConstants.WARMUP_HOPS
            self.__m_hop_buffer: np.ndarray = np.zeros(
                SpeechGateConstants.HOP_QUEUE_CAPACITY, dtype=np.float32
            )
            self.__m_since_hop: int = 0
            self.__m_blocks_since_hop: int = 0
            self.__m_last_probability: float = 0.0
            self.__m_drop_stale_hops: bool = False
            self.__m_is_decision_lost: bool = False
            self.__m_log_slot: int = DspLog.s_RegisterComponent(SpeechGateConstants.LOG_COMPONENT)
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize SpeechDecisionEngine: {exc}") from exc
        finally:
            pass

    def m_configure_rate(self, sample_rate: int, config: SpeechGateParameterConfig) -> bool:
        """Point the level gate and the worker resampler at sample_rate; the detector restarts."""
        try:
            self.__m_sample_rate = sample_rate
            min_level_db = config.m_get(SpeechGateParamKeys.MIN_LEVEL_DB)
            level_ok = self.__m_level.m_configure(sample_rate, min_level_db)
            return self.__m_host.m_configure_rate(sample_rate, config) and level_ok
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, config: SpeechGateParameterConfig) -> bool:
        """Push thresholds, timers and smoothing."""
        try:
            fsm_ok = self.__m_fsm.m_configure(
                config.m_get(SpeechGateParamKeys.ON_THRESH),
                config.m_get(SpeechGateParamKeys.OFF_THRESH),
                config.m_get(SpeechGateParamKeys.ONSET_MS),
                config.m_get(SpeechGateParamKeys.MIN_HOLD_MS),
                config.m_get(SpeechGateParamKeys.HANGOVER_MS),
            )
            smoother_ok = self.__m_smoother.m_configure(
                config.m_get(SpeechGateParamKeys.SMOOTH_MS), self.__m_host.m_get_hop_ms()
            )
            min_level_db = config.m_get(SpeechGateParamKeys.MIN_LEVEL_DB)
            level_ok = self.__m_level.m_set_threshold(min_level_db)
            return fsm_ok and smoother_ok and level_ok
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
            self.__m_blocks_since_hop = 0
            self.__m_last_probability = 0.0
            self.__m_drop_stale_hops = True
            self.__m_is_decision_lost = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restart(self) -> bool:
        """Reset smoother, FSM and hop bookkeeping; warm-up restarts."""
        try:
            self.__m_warmup = SpeechGateConstants.WARMUP_HOPS
            return self.m_forget_decision()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the worker (latched fault included) and restart the detector.

        A running worker thread does its part itself, so the DSP thread never waits for it.
        """
        try:
            worker = self.__m_host.m_get_worker()
            is_cleared = (
                worker.m_request_change() if worker.m_is_running() else worker.m_reset()
            )
            return self.m_restart() and is_cleared
        except Exception:
            return False
        finally:
            pass

    def m_start_async(self) -> ServiceResult[bool]:
        """Start the inference thread and read decisions from its hop queue."""
        try:
            start_result = self.__m_host.m_get_worker().m_start()
            if start_result.m_is_ok():
                self.__m_async = True
                self.__m_since_hop = 0
                self.__m_blocks_since_hop = 0
            return start_result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async(self) -> ServiceResult[bool]:
        """Join the inference thread; inline inference starts only once that thread is gone."""
        try:
            stop_result = self.__m_host.m_get_worker().m_stop()
            self.__m_async = stop_result.m_is_err()
            return stop_result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_host(self) -> DetectorRunnerHost:
        """Return the owner of the detector (switch, reload, telemetry)."""
        try:
            return self.__m_host
        except Exception as exc:
            raise RuntimeError("Detector host unavailable") from exc
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True while the inference thread is alive."""
        try:
            return self.__m_host.m_get_worker().m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_is_async(self) -> bool:
        """Return True while decisions come from the worker thread."""
        try:
            return self.__m_async
        except Exception:
            return False
        finally:
            pass

    def m_run(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """DSP thread: feed the worker and step smoother/FSM once per hop decision (KD-018 C1).

        A step that fails is a fault (m_is_faulted) until a later one decides again: the last
        decision must not hold the gate meanwhile.
        """
        try:
            self.__m_level.m_update(audio_buffer, sample_count)
            if not self.__m_async:
                return self.__m_note_decisions(self.__m_run_inline(audio_buffer, sample_count))
            worker = self.__m_host.m_get_worker()
            if self.__m_drop_stale_hops:  # decisions about audio from before the restart
                is_changing = worker.m_is_changing()  # asked before the queue is emptied
                worker.m_drain_hops(self.__m_hop_buffer)
                self.__m_drop_stale_hops = is_changing
            worker.m_push(audio_buffer, sample_count)
            count = 0 if self.__m_drop_stale_hops else self.__m_step_queued_hops()
            if count <= 0:
                self.__m_since_hop += sample_count
                self.__m_blocks_since_hop += 1
                return 0
            self.__m_since_hop = 0
            self.__m_blocks_since_hop = 0
            return self.__m_note_decisions(count)
        except Exception as exc:
            if not self.__m_is_decision_lost:  # one log line, not one per block
                self.__m_is_decision_lost = True
                DspLog.s_RtException(self.__m_log_slot, exc)
            return 0
        finally:
            pass

    def __m_note_decisions(self, count: int) -> int:
        """A new decision ends the fault of a failed step; returns count."""
        try:
            if count > 0:
                self.__m_is_decision_lost = False
            return count
        except Exception as exc:
            raise RuntimeError("Counting the hop decisions failed") from exc
        finally:
            pass

    def __m_run_inline(self, audio_buffer: np.ndarray, sample_count: int) -> int:
        """Inline: infer and step in pieces whose decisions fit the hop queue."""
        try:
            count = 0
            for start in range(0, sample_count, DspBaseConstants.MAX_BLOCK_SAMPLES):
                end = min(start + DspBaseConstants.MAX_BLOCK_SAMPLES, sample_count)
                self.__m_host.m_get_worker().m_step_sync(audio_buffer[start:end], end - start)
                count += self.__m_step_queued_hops()
            return count
        except Exception as exc:
            raise RuntimeError(f"Inline speech detection failed: {exc}") from exc
        finally:
            pass

    def __m_step_queued_hops(self) -> int:
        """Step smoother and FSM once per queued decision, oldest first."""
        try:
            count = self.__m_host.m_get_worker().m_drain_hops(self.__m_hop_buffer)
            for hop_index in range(count):
                self.__m_on_hop(float(self.__m_hop_buffer[hop_index]))
            return count
        except Exception as exc:
            raise RuntimeError(f"Stepping the queued hop decisions failed: {exc}") from exc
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
            self.__m_fsm.m_step(self.__m_last_probability, self.__m_host.m_get_hop_ms())
            return True
        except Exception as exc:
            raise RuntimeError(f"Hop decision failed: {exc}") from exc
        finally:
            pass

    def m_get_input_level_db(self) -> float:
        """Return the input level envelope in dBFS (what minLevelDb is compared with)."""
        try:
            return self.__m_level.m_get_level_db()
        except Exception:
            return SpeechGateConstants.LEVEL_FLOOR_DB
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
        """Runner exception or not ready, a failed decision, or (async) none for too long.

        Too long is more than STALL_MS and at least STALL_MIN_BLOCKS blocks: one block can be
        longer than STALL_MS.
        """
        try:
            if self.__m_is_decision_lost or self.__m_host.m_has_fault():
                return True
            stall_ms = SpeechGateConstants.STALL_MS
            stall = DspUnitConverter.s_MsToSamples(stall_ms, self.__m_sample_rate)
            is_waited_for = self.__m_blocks_since_hop >= SpeechGateConstants.STALL_MIN_BLOCKS
            return self.__m_async and is_waited_for and self.__m_since_hop > stall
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
