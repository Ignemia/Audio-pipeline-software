"""Neural speech gate: lookahead-delayed hard gate driven by a per-hop VAD (M13)."""

from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IAsyncWorkerNode,
    IGateStateSource,
    ILatencyReportingNode,
    IVoiceActivitySource,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
    VadStatus,
    VoiceActivityEvent,
    VoiceActivityReason,
)
from src.dsp_math import BypassCrossfader, DspUnitConverter
from src.dsp_nodes.speech_gate.enums import GateOutputMode, VadExecutionMode
from src.dsp_nodes.speech_gate.gate_fade_envelope import GateFadeEnvelope
from src.dsp_nodes.speech_gate.gate_scratch_buffers import GateScratchBuffers
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_delay_line import SpeechDelayLine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_node.utils import (
    Sgate_Build_Vad_Status,
    Sgate_Finish_Block,
    Sgate_Gate_Target,
    Sgate_Initial_Open,
    Sgate_Is_Silent,
    Sgate_Log_Edge,
    Sgate_Report_Fault,
    Sgate_Switch_Detector,
)
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.vad_edge_publisher import VadEdgePublisher


class SpeechGateNode(
    AudioNode, IVoiceActivitySource, IAsyncWorkerNode, IGateStateSource, ILatencyReportingNode
):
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
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_cfg: SpeechGateParameterConfig = SpeechGateParameterConfig()
            self.__m_cfg.m_restore_defaults(self.m_parameters)
            self.__m_engine: SpeechDecisionEngine = SpeechDecisionEngine(
                runner, self.__m_cfg, execution_mode == VadExecutionMode.ASYNC_WORKER
            )
            self.__m_lazy_async: bool = False
            self.__m_bypass_released: bool = False
            self.__m_delay: SpeechDelayLine = SpeechDelayLine(1)
            self.__m_fade: GateFadeEnvelope = GateFadeEnvelope(C.INITIAL_SCRATCH_CAPACITY)
            self.__m_publisher: VadEdgePublisher = VadEdgePublisher(node_id)
            self.__m_scratch: GateScratchBuffers = GateScratchBuffers(C.INITIAL_SCRATCH_CAPACITY)
            self.__m_active_delay: int = 0
            self.__m_active_mode: GateOutputMode = GateOutputMode.GATE
            self.__m_pending_geometry: bool = False
            self.__m_last_target_open: bool = True
            self.__m_processed: int = 0
            self.__m_silent: bool = False
            if not self.__m_configure_rate() or not self.m_reset():
                raise RuntimeError("SpeechGateNode configuration failed")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpeechGateNode: {exc}") from exc
        finally:
            pass

    def __m_configure_rate(self) -> bool:
        """(Re)build rate-dependent state: delay capacity, worker resampler, fades."""
        try:
            max_delay = DspUnitConverter.s_MsToSamples(C.MAX_LOOKAHEAD_MS, self.m_sample_rate)
            delay_ok = self.__m_delay.m_configure(max_delay)
            rate_ok = self.__m_engine.m_configure_rate(self.m_sample_rate, self.__m_cfg)
            return self.__m_reconfigure_dsp() and delay_ok and rate_ok
        except Exception:
            return False
        finally:
            pass

    def __m_reconfigure_dsp(self) -> bool:
        """Push decision parameters to the engine and ramp times to the fade."""
        try:
            config = self.__m_cfg
            fade_ok = self.__m_fade.m_configure(
                self.m_sample_rate,
                config.m_get(P.ATTACK_MS),
                config.m_get(P.RELEASE_MS),
                config.m_get(P.FLOOR_DB),
            )
            return self.__m_engine.m_configure(config) and fade_ok
        except Exception:
            return False
        finally:
            pass

    def __m_request_geometry(self) -> bool:
        """Lookahead/mode change: apply now on a fresh node, else fade out first (KD-005)."""
        try:
            if self.__m_processed == 0:
                self.__m_fade.m_reset(Sgate_Initial_Open(self.__m_cfg))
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
            check = self.__m_cfg.m_validate(param_name, value)
            if check.m_is_err():
                return check.m_as_error(False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_apply_batch_changes(
        self, params: dict[str, object], enabled: bool | None, mode: NodeConfigMode | None
    ) -> ServiceResult[bool]:
        """Change backend and modelPath of a valid batch together, then apply the batch."""
        try:
            res = Sgate_Switch_Detector(self.__m_engine, self.__m_cfg, self.m_parameters, params)
            return res if res.m_is_err() else super().m_apply_batch_changes(params, enabled, mode)
        except Exception as exc:
            return ServiceResult.s_Err(f"{C.MSG_PARAM_FAILED}: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate, commit (presets/macro/effective off) and reconfigure engines."""
        try:
            check = self.__m_cfg.m_validate(param_name, value)
            if check.m_is_err():
                return check.m_as_error(False)
            normalized = check.m_get_data()
            switched = Sgate_Switch_Detector(  # does nothing for the other keys
                self.__m_engine, self.__m_cfg, self.m_parameters, {param_name: normalized}
            )
            if switched.m_is_err():
                return switched
            old_geometry = (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode)
            if not self.__m_cfg.m_commit(param_name, normalized, self.m_parameters):
                return ServiceResult.s_Err(C.MSG_STORE_FAILED, StatusCode.ERROR, False)
            applied = self.__m_reconfigure_dsp()
            if (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode) != old_geometry:
                applied = self.__m_request_geometry() and applied
            self.m_bump_param_version()
            if not applied:
                return ServiceResult.s_Err(C.MSG_APPLY_FAILED, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, C.MSG_PARAM_UPDATED.format(name=param_name))
        except Exception as exc:
            return ServiceResult.s_Err(f"{C.MSG_PARAM_FAILED}: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_restore_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Saved value: a detector whose model is missing stays selected and runs its fallback."""
        try:
            if param_name not in (P.BACKEND, P.MODEL_PATH):
                return super().m_restore_parameter(param_name, value)
            saved = {param_name: value}
            self.m_bump_param_version()
            return Sgate_Switch_Detector(
                self.__m_engine, self.__m_cfg, self.m_parameters, saved, is_restored=True
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore every key to its default (backend rebuilt when it differs)."""
        try:
            previous = (self.__m_cfg.m_backend, self.__m_cfg.m_model_path)
            done = [super().m_clear_parameters()]
            done.append(self.__m_cfg.m_restore_defaults(self.m_parameters))
            done.append(self.__m_engine.m_get_host().m_rebuild_if_changed(previous, self.__m_cfg))
            return all([*done, self.__m_reconfigure_dsp(), self.m_reset()])
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure delay capacity, resampler and fades for the new rate."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            is_set = self.m_sample_rate == sample_rate  # a failed first reset is made good here
            if is_set and self.__m_configure_rate() and self.m_reset():
                return ServiceResult.s_Ok(True, "")
            return res if res.m_is_err() else ServiceResult.s_Err(C.MSG_SAMPLE_RATE_FAILED)
        except Exception as exc:
            return ServiceResult.s_Err(f"{C.MSG_SAMPLE_RATE_FAILED}: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Lookahead L in samples in GATE mode, 0 in OBSERVE."""
        try:
            if self.__m_cfg.m_gate_mode == GateOutputMode.OBSERVE:
                return 0
            return DspUnitConverter.s_MsToSamples(self.__m_cfg.m_lookahead_ms, self.m_sample_rate)
        except Exception:
            return 0
        finally:
            pass

    def m_keeps_delay_when_tripped(self) -> bool:
        """The fault output goes through the lookahead line too, so the delay stays."""
        try:
            return True
        except Exception:
            return True
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear detector, delay, fades and latched faults; warm-up restarts."""
        try:
            done = [super().m_reset(), self.__m_engine.m_reset(), self.__m_delay.m_reset()]
            done.append(self.__m_fade.m_reset(Sgate_Initial_Open(self.__m_cfg)))
            done.append(self.__m_publisher.m_reset())
            self.__m_processed = 0
            return self.__m_apply_geometry() and all(done)
        except Exception:
            return False
        finally:
            pass

    def m_sync_from(self, source: AudioNode) -> bool:
        """Copy parameters only; the detector warms up again when it or the audio path changed."""
        try:
            old_geometry = (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode)
            wanted, own = source.m_get_all_parameters(), self.m_parameters
            is_same = all(wanted.get(key) == own.get(key) for key in (P.BACKEND, P.MODEL_PATH))
            restored = is_same or Sgate_Switch_Detector(
                self.__m_engine, self.__m_cfg, own, wanted, is_restored=True
            ).m_is_ok()
            copied = super().m_sync_from(source)
            moved = (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode) != old_geometry
            return (not moved or self.__m_engine.m_restart()) and copied and restored
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Shadow clone: own runner, never broadcasts, lazy worker when the primary is async."""
        try:
            clone = super().m_create_audition_clone()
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

    def m_get_vad_status(self) -> VadStatus:
        """Return the hook state with what the detector says about its model and faults."""
        try:
            snapshot, tripped = self.m_get_vad_snapshot(), self.m_get_fault_state().m_is_tripped()
            return Sgate_Build_Vad_Status(self.__m_engine, self.__m_cfg, snapshot, tripped)
        except Exception:
            return VadStatus()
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

    def m_release_vad(self, reason: VoiceActivityReason) -> bool:
        """Bypassed or unwired: release the hook; the node comes back closed and empty (KD-036)."""
        try:
            self.__m_engine.m_forget_decision()
            self.__m_delay.m_reset()
            self.__m_apply_geometry()
            self.__m_fade.m_reset(self.__m_active_mode == GateOutputMode.OBSERVE)
            return self.__m_publisher.m_force_inactive(reason)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_vad_model(self, backend: str) -> Any:
        """Off the DSP thread: load the detector when this node is configured for backend."""
        try:
            return self.__m_engine.m_get_host().m_prepare_runner(self.__m_cfg, backend)
        except Exception:
            return None
        finally:
            pass

    def m_reload_vad_model(self, prepared: Any) -> bool:
        """DSP thread: install the prepared detector (no restart); True when it runs."""
        try:
            return self.__m_engine.m_get_host().m_reload_runner(self.__m_cfg, prepared)
        except Exception:
            return False
        finally:
            pass

    def m_process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Start a lazy shadow worker once, then run the AudioNode template."""
        try:
            self.__m_delay.m_begin_block()
            if self.__m_lazy_async and not self.__m_engine.m_is_running():
                self.__m_lazy_async = False
                self.m_start_async_worker()
            if self.m_enabled:
                self.__m_bypass_released = False
            elif not self.__m_bypass_released:  # the key goes up at once, the audio fades (KD-023)
                self.__m_bypass_released = self.__m_publisher.m_force_inactive(
                    VoiceActivityReason.BYPASS
                )
            return super().m_process(audio_buffer)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Switched on again: come back closed and empty, as after unwiring (KD-025, KD-036)."""
        try:
            self.m_release_vad(VoiceActivityReason.BYPASS)
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delayed fail-open (or silent fail-closed) output keeps the latency constant."""
        try:
            self.__m_silent = False
            self.__m_publisher.m_force_inactive(VoiceActivityReason.FAULT)
            gain = Sgate_Report_Fault(self.m_telemetry, self.__m_cfg)
            n = int(audio_buffer.shape[0])
            fits = n <= self.__m_scratch.m_get_capacity()
            if not fits and (gain > 0.0 or not self.__m_scratch.m_ensure(n)):
                return audio_buffer
            delayed = self.__m_scratch.m_get_delayed(n)
            lag, is_muted = self.__m_active_delay, gain == 0.0
            self.__m_delay.m_recover_block(audio_buffer, delayed, lag, is_muted)
            return delayed
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delay, detect, decide, fade and gate one block (0 alloc, 0 locks)."""
        try:
            n = int(audio_buffer.shape[0])
            fits = n > 0 and self.__m_scratch.m_ensure(n) and self.__m_fade.m_ensure_capacity(n)
            if not fits:
                return audio_buffer
            if self.__m_pending_geometry and self.__m_fade.m_is_closed():  # KD-057
                self.__m_apply_geometry()
            delayed = self.__m_scratch.m_get_delayed(n)
            gain = self.__m_scratch.m_get_gain(n)
            out = self.__m_scratch.m_get_out(n)
            self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
            cfg, engine = self.__m_cfg, self.__m_engine
            engine.m_run(audio_buffer, n)
            faulted = engine.m_is_faulted()
            target_open = Sgate_Gate_Target(cfg, engine, faulted)
            if target_open != self.__m_last_target_open:
                self.__m_last_target_open = target_open
                Sgate_Log_Edge(self.m_log_slot, target_open, engine)
            was_unity = self.__m_fade.m_is_unity()
            was_closed = self.__m_fade.m_is_closed()
            self.__m_fade.m_fill_gain(gain, n, target_open)
            is_closed = self.__m_fade.m_is_closed()
            silent = Sgate_Is_Silent(cfg, self.__m_active_mode, was_closed, is_closed)
            self.__m_silent = silent and not faulted
            if self.__m_active_mode == GateOutputMode.GATE:
                np.multiply(delayed, gain, out=out)
            elif was_unity and self.__m_fade.m_is_unity():  # no ramp inside this block
                np.copyto(out, audio_buffer)
            else:
                np.multiply(audio_buffer, gain, out=out)
            condition = (self.m_enabled, faulted)
            block = (n, float(gain[n - 1]), self.m_get_latency_samples(), self.m_sample_rate)
            Sgate_Finish_Block(self.m_telemetry, engine, cfg, self.__m_publisher, condition, block)
            self.__m_processed += n
            return out
        except Exception as exc:
            raise RuntimeError(f"SpeechGateNode processing failed: {exc}") from exc
        finally:
            pass

    def m_is_output_silent(self) -> bool:
        """Return True while the closed gate lets nothing through (AI Denoise rests then)."""
        try:
            return self.__m_silent and self.m_enabled
        except Exception:
            return False
        finally:
            pass
