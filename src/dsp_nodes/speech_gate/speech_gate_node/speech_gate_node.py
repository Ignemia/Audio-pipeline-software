"""Neural speech gate: lookahead-delayed hard gate driven by a per-hop VAD (M13)."""

from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    DspEventCode,
    DspLog,
    IAsyncWorkerNode,
    IVoiceActivitySource,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
    VoiceActivityEvent,
    VoiceActivityReason,
)
from src.dsp_math import CircularDelayLine, ScratchBuffer
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode, VadExecutionMode
from src.dsp_nodes.speech_gate.gate_fade_envelope import GateFadeEnvelope
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_node.utils import (
    Sgate_Backend_Name,
    Sgate_Build_Vad_Status,
    Sgate_Onset_Clip_Risk,
    Sgate_Publish_Telemetry,
)
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_telemetry_keys import SpeechGateTelemetryKeys as T
from src.dsp_nodes.speech_gate.vad_edge_publisher import VadEdgePublisher


class SpeechGateNode(AudioNode, IVoiceActivitySource, IAsyncWorkerNode):
    """Gates delayed audio on speech; OBSERVE is a unity pass-through that only publishes."""

    def __init__(
        self,
        node_id: str = NodeIds.SPEECH_GATE,
        name: str = C.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        runner: Any = None,
        execution_mode: VadExecutionMode = VadExecutionMode.SYNCHRONOUS,
    ) -> None:
        """Build the decision engine, delay line, fades, publisher and default parameters."""
        try:
            super().__init__(node_id, name, sample_rate, implementation_status)
            self.__m_cfg: SpeechGateParameterConfig = SpeechGateParameterConfig()
            self.__m_cfg.m_restore_defaults(self.m_parameters)
            async_mode = execution_mode == VadExecutionMode.ASYNC_WORKER
            self.__m_engine: SpeechDecisionEngine = SpeechDecisionEngine(
                runner, self.__m_cfg, async_mode
            )
            self.__m_lazy_async: bool = False
            self.__m_delay: CircularDelayLine = CircularDelayLine(1)
            self.__m_fade: GateFadeEnvelope = GateFadeEnvelope(C.INITIAL_SCRATCH_CAPACITY)
            self.__m_publisher: VadEdgePublisher = VadEdgePublisher(node_id)
            cap = C.INITIAL_SCRATCH_CAPACITY
            self.__m_delayed: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_gain: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_out: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_active_delay: int = 0
            self.__m_active_mode: GateOutputMode = GateOutputMode.GATE
            self.__m_pending_geometry: bool = False
            self.__m_last_target_open: bool = True
            self.__m_processed: int = 0
            if not self.__m_configure_rate() or not self.m_reset():
                raise RuntimeError("SpeechGateNode configuration failed")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpeechGateNode: {exc}") from exc
        finally:
            pass

    def __m_configure_rate(self) -> bool:
        """(Re)build rate-dependent state: delay capacity, worker resampler, fades."""
        try:
            max_delay = round(C.MAX_LOOKAHEAD_MS * self.m_sample_rate / C.MS_PER_S)
            self.__m_delay.m_configure(max_delay)
            ok = self.__m_engine.m_configure_rate(self.m_sample_rate, self.__m_cfg)
            return ok and self.__m_reconfigure_dsp()
        except Exception:
            return False
        finally:
            pass

    def __m_reconfigure_dsp(self) -> bool:
        """Push decision parameters to the engine and ramp times to the fade."""
        try:
            cfg = self.__m_cfg
            self.__m_fade.m_configure(
                self.m_sample_rate,
                cfg.m_get(P.ATTACK_MS),
                cfg.m_get(P.RELEASE_MS),
                cfg.m_get(P.FLOOR_DB),
            )
            return self.__m_engine.m_configure(cfg)
        except Exception:
            return False
        finally:
            pass

    def __m_initial_gate_up(self) -> bool:
        """Fresh/warm-up gate position: open for fail-open or OBSERVE."""
        try:
            return (
                self.__m_cfg.m_fail_policy == FailPolicy.FAIL_OPEN
                or self.__m_cfg.m_gate_mode == GateOutputMode.OBSERVE
            )
        except Exception:
            return True
        finally:
            pass

    def __m_request_geometry(self) -> bool:
        """Lookahead/mode change: apply now on a fresh node, else fade out first (KD-005)."""
        try:
            if self.__m_processed == 0:
                self.__m_fade.m_reset(self.__m_initial_gate_up())
                return self.__m_apply_geometry()
            self.__m_pending_geometry = True
            return self.__m_fade.m_force(False)
        except Exception:
            return False
        finally:
            pass

    def __m_apply_geometry(self) -> bool:
        """Switch the delay tap and output mode (only while the gain rests at the floor)."""
        try:
            self.__m_active_mode = self.__m_cfg.m_gate_mode
            self.__m_active_delay = self.m_get_latency_samples()
            self.__m_pending_geometry = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free domain check used by validate-then-commit batches."""
        try:
            res = self.__m_cfg.m_validate(param_name, value)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), res.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate, commit (presets/macro/effective off) and reconfigure engines."""
        try:
            res = self.__m_cfg.m_validate(param_name, value)
            if res.m_is_err():
                return ServiceResult.s_Err(res.m_get_message(), res.m_get_code(), False)
            norm = res.m_get_data()
            if param_name in (P.BACKEND, P.MODEL_PATH):
                switched = self.__m_engine.m_switch_backend(param_name, norm, self.__m_cfg)
                if switched.m_is_err():
                    return switched
            old_geometry = (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode)
            if not self.__m_cfg.m_commit(param_name, norm, self.m_parameters):
                return ServiceResult.s_Err(C.MSG_INVALID_FLOAT, StatusCode.ERROR, False)
            self.__m_reconfigure_dsp()
            if (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode) != old_geometry:
                self.__m_request_geometry()
            self.m_bump_param_version()
            return ServiceResult.s_Ok(True, f"Parameter '{param_name}' updated")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting SpeechGate parameter: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore every key to its default (backend rebuilt when it differs)."""
        try:
            previous = (self.__m_cfg.m_backend, self.__m_cfg.m_model_path)
            res = super().m_clear_parameters()
            self.__m_cfg.m_restore_defaults(self.m_parameters)
            self.__m_engine.m_rebuild_if_changed(previous, self.__m_cfg)
            self.__m_reconfigure_dsp()
            self.m_reset()
            return res
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure delay capacity, resampler and fades for the new rate."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_ok():
                self.__m_configure_rate()
                self.m_reset()
            return res
        except Exception as exc:
            return ServiceResult.s_Err(f"Sample rate update failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Lookahead L in samples in GATE mode, 0 in OBSERVE."""
        try:
            if self.__m_cfg.m_gate_mode == GateOutputMode.OBSERVE:
                return 0
            return round(self.__m_cfg.m_lookahead_ms * self.m_sample_rate / C.MS_PER_S)
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear detector, delay, fades and latched faults; warm-up restarts."""
        try:
            super().m_reset()
            self.__m_engine.m_reset()
            self.__m_delay.m_reset()
            self.__m_fade.m_reset(self.__m_initial_gate_up())
            self.__m_publisher.m_reset()
            self.__m_processed = 0
            return self.__m_apply_geometry()
        except Exception:
            return False
        finally:
            pass

    def m_sync_from(self, source: AudioNode) -> bool:
        """Copy parameters only; detector state is not copied, so warm-up restarts (D10)."""
        try:
            res = super().m_sync_from(source)
            self.__m_engine.m_restart()
            return res
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Shadow clone: own runner, never broadcasts, lazy worker when the primary is async."""
        try:
            clone = self.m_clone_by_construction()
            if isinstance(clone, SpeechGateNode):
                clone.m_configure_as_shadow(self.m_is_async_worker_running())
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning SpeechGateNode: {exc}") from exc
        finally:
            pass

    def m_configure_as_shadow(self, lazy_async: bool) -> bool:
        """Disable broadcasting; start the worker on first m_process when lazy_async."""
        try:
            self.__m_publisher.m_set_enabled(False)
            self.__m_lazy_async = lazy_async
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start_async_worker(self) -> ServiceResult[bool]:
        """Start the inference thread and switch to ASYNC_WORKER."""
        try:
            return self.__m_engine.m_start_async()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Join the inference thread and return to SYNCHRONOUS; the hook is released."""
        try:
            res = self.__m_engine.m_stop_async()
            self.__m_lazy_async = False
            self.__m_publisher.m_force_inactive(VoiceActivityReason.STOP)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_async_worker_running(self) -> bool:
        """Return True while the inference thread is alive."""
        try:
            return self.__m_engine.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def m_get_vad_snapshot(self) -> VoiceActivityEvent:
        """Return the currently published hook state."""
        try:
            return self.__m_publisher.m_make_event(VoiceActivityReason.DECISION)
        except Exception:
            return VoiceActivityEvent(active=False, probability=0.0, seq=0)
        finally:
            pass

    def m_get_vad_status(self) -> dict[str, object]:
        """Return the hook state merged with model_loaded / vad_fault telemetry."""
        try:
            return Sgate_Build_Vad_Status(self.m_telemetry, self.m_get_vad_snapshot())
        except Exception:
            return {}
        finally:
            pass

    def m_consume_vad_events(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Broadcaster thread: pop pending edge events."""
        try:
            return self.__m_publisher.m_consume(out, max_n)
        except Exception:
            return 0
        finally:
            pass

    def m_is_vad_broadcast_enabled(self) -> bool:
        """False for audition shadow clones."""
        try:
            return self.__m_publisher.m_is_enabled()
        except Exception:
            return False
        finally:
            pass

    def m_reload_vad_model(self) -> bool:
        """Rebuild the detector runner so a downloaded model loads without a restart."""
        try:
            return self.__m_engine.m_reload_runner(self.__m_cfg)
        except Exception:
            return False
        finally:
            pass

    def m_process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Start a lazy shadow worker once, then run the AudioNode template."""
        try:
            if self.__m_lazy_async and not self.__m_engine.m_is_running():
                self.__m_lazy_async = False
                self.m_start_async_worker()
            if not self.m_enabled:
                self.__m_publisher.m_force_inactive(VoiceActivityReason.BYPASS)
            return super().m_process(audio_buffer)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delayed fail-open (or silent fail-closed) output keeps the latency constant (G8)."""
        try:
            self.__m_publisher.m_force_inactive(VoiceActivityReason.FAULT)
            n = int(audio_buffer.shape[0])
            if n > self.__m_delayed.shape[0]:
                return audio_buffer
            delayed = self.__m_delayed[:n]
            self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
            if self.__m_cfg.m_fail_policy == FailPolicy.FAIL_CLOSED:
                delayed.fill(0.0)
            return delayed
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delay, detect, decide, fade and gate one block (0 alloc, 0 locks)."""
        try:
            n = int(audio_buffer.shape[0])
            if n <= 0 or not self.__m_ensure_scratch(n):
                return audio_buffer
            delayed = self.__m_delayed[:n]
            gain = self.__m_gain[:n]
            out = self.__m_out[:n]
            self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
            self.__m_engine.m_run(audio_buffer, n)
            faulted = self.__m_engine.m_is_faulted()
            target_open = self.__m_gate_target(faulted)
            if target_open != self.__m_last_target_open:
                self.__m_last_target_open = target_open
                edge_code = (
                    DspEventCode.SPEECH_GATE_OPENED
                    if target_open
                    else DspEventCode.SPEECH_GATE_CLOSED
                )
                DspLog.s_RtEvent(
                    edge_code,
                    self.m_log_slot,
                    self.__m_engine.m_get_probability(),
                    self.__m_engine.m_get_input_level_db(),
                )
            self.__m_fade.m_fill_gain(gain, n, target_open)
            if self.__m_pending_geometry and self.__m_fade.m_is_closed():
                self.__m_apply_geometry()
            if self.__m_active_mode == GateOutputMode.GATE:
                np.multiply(delayed, gain, out=out)
            elif self.__m_fade.m_is_unity():
                np.copyto(out, audio_buffer)
            else:
                np.multiply(audio_buffer, gain, out=out)
            self.__m_finish_block(n, float(gain[n - 1]), faulted)
            self.__m_processed += n
            return out
        except Exception as exc:
            raise RuntimeError(f"SpeechGateNode processing failed: {exc}") from exc
        finally:
            pass

    def __m_ensure_scratch(self, n: int) -> bool:
        """Grow scratch buffers only when a block exceeds their capacity."""
        try:
            self.__m_delayed = ScratchBuffer.s_Ensure(self.__m_delayed, n)
            self.__m_gain = ScratchBuffer.s_Ensure(self.__m_gain, n)
            self.__m_out = ScratchBuffer.s_Ensure(self.__m_out, n)
            return self.__m_fade.m_ensure_capacity(n)
        except Exception:
            return False
        finally:
            pass

    def __m_gate_target(self, faulted: bool) -> bool:
        """Desired gate position for this block (fail policy while faulted / warming up)."""
        try:
            if self.__m_cfg.m_gate_mode == GateOutputMode.OBSERVE:
                return True
            if faulted or self.__m_engine.m_get_warmup() > 0:
                return self.__m_cfg.m_fail_policy == FailPolicy.FAIL_OPEN
            return self.__m_engine.m_is_open()
        except Exception:
            return True
        finally:
            pass

    def __m_finish_block(self, n: int, gain: float, faulted: bool) -> bool:
        """Advance the hook publisher (PTT release held by L + releaseMs) and telemetry."""
        try:
            eng = self.__m_engine
            cfg = self.__m_cfg
            warmup = eng.m_get_warmup()
            hook_active = not faulted and warmup == 0 and eng.m_is_open()
            backend = Sgate_Backend_Name(eng.m_get_runner())
            latency = self.m_get_latency_samples()
            release = 0
            if cfg.m_ptt_release_align:
                release = latency + int(cfg.m_get(P.RELEASE_MS) * self.m_sample_rate / 1000.0)
            state = eng.m_get_state()
            if faulted:
                self.__m_publisher.m_force_inactive(VoiceActivityReason.FAULT)
            else:
                self.__m_publisher.m_update(
                    hook_active, eng.m_get_probability(), state, n, release, backend
                )
            worker = eng.m_get_worker()
            hop_ms = eng.m_get_hop_ms()
            inference_us = worker.m_get_last_inference_us()
            block_ms = C.MS_PER_S * n / self.m_sample_rate
            clip_risk = Sgate_Onset_Clip_Risk(
                float(cfg.m_lookahead_ms),
                hop_ms,
                inference_us,
                block_ms,
                eng.m_is_async(),
                cfg.m_get(P.ONSET_MS),
            )
            decision_ms = hop_ms + inference_us / 1000.0 + worker.m_get_resampler_delay_ms()
            level_db = round(eng.m_get_input_level_db(), 1)
            self.m_telemetry.m_set_custom_metric(T.INPUT_LEVEL_DBFS, level_db)
            self.m_telemetry.m_set_custom_metric(T.LEVEL_GATE_OPEN, eng.m_is_level_open())
            self.m_telemetry.m_set_custom_metric(T.VAD_HOPS_DROPPED, worker.m_get_dropped_hops())
            return Sgate_Publish_Telemetry(
                self.m_telemetry,
                eng.m_get_probability(),
                hook_active,
                state,
                backend,
                decision_ms,
                inference_us,
                faulted,
                latency,
                gain,
                clip_risk,
                worker.m_get_dropped_samples(),
                eng.m_is_model_loaded(backend, cfg),
                warmup,
            )
        except Exception:
            return False
        finally:
            pass
