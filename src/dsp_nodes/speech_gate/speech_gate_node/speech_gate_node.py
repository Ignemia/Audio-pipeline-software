"""Neural speech gate: lookahead-delayed hard gate driven by a per-hop VAD (M13)."""

from collections.abc import Mapping

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IAsyncWorkerNode,
    IGateStateSource,
    ILatencyReportingNode,
    IPreparedVoiceDetector,
    IVoiceActivitySource,
    IVoiceModelHost,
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
from src.dsp_nodes.speech_gate.enums import GateOutputMode
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_node.utils import (
    Sgate_Apply_Settings,
    Sgate_Gate_Target,
    Sgate_Initial_Open,
    Sgate_Refused,
    Sgate_Switch_Detector,
    Sgate_Sync_Detector,
)
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_status_reporter import SpeechGateStatusReporter
from src.dsp_nodes.speech_gate.vad_edge_publisher import VadEdgePublisher
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class SpeechGateNode(
    AudioNode,
    IVoiceActivitySource,
    IVoiceModelHost,
    IAsyncWorkerNode,
    IGateStateSource,
    ILatencyReportingNode,
):
    """Gates delayed audio on speech; OBSERVE is a unity pass-through that only publishes."""

    def __init__(
        self,
        node_id: str = NodeIds.SPEECH_GATE,
        name: str = SpeechGateConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        runner: VadModelRunner | None = None,
    ) -> None:
        """Build the decision engine, output stage, publisher and default parameters."""
        try:
            super().__init__(node_id, name, sample_rate, implementation_status)
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_cfg: SpeechGateParameterConfig = SpeechGateParameterConfig()
            self.__m_cfg.m_restore_defaults(self.m_parameters)
            self.__m_engine: SpeechDecisionEngine = SpeechDecisionEngine(runner, self.__m_cfg)
            self.__m_lazy_async: bool = False
            self.__m_bypass_released: bool = False
            self.__m_output: GateOutputStage = GateOutputStage()
            self.__m_publisher: VadEdgePublisher = VadEdgePublisher(node_id)
            self.__m_reporter: SpeechGateStatusReporter = SpeechGateStatusReporter(
                self.__m_engine, self.__m_cfg
            )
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
            engine, output, rate = self.__m_engine, self.__m_output, self.m_sample_rate
            max_delay = DspUnitConverter.s_MsToSamples(SpeechGateConstants.MAX_LOOKAHEAD_MS, rate)
            delay_ok = output.m_configure_delay(max_delay)
            rate_ok = engine.m_configure_rate(rate, self.__m_cfg)
            return Sgate_Apply_Settings(engine, output, self.__m_cfg, rate) and delay_ok and rate_ok
        except Exception:
            return False
        finally:
            pass

    def __m_request_geometry(self) -> bool:
        """Lookahead/mode change: apply now on a fresh node, else fade out first (KD-005)."""
        try:
            if self.__m_processed == 0:
                self.__m_output.m_jump_to(Sgate_Initial_Open(self.__m_cfg))
                return self.__m_apply_geometry()
            return self.__m_output.m_request_geometry()
        except Exception:
            return False
        finally:
            pass

    def __m_apply_geometry(self) -> bool:
        """Switch the delay tap and output mode (only while the gain rests at the floor)."""
        try:
            mode, delay = self.__m_cfg.m_gate_mode, self.m_get_latency_samples()
            return self.__m_output.m_apply_geometry(mode, delay)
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
            return Sgate_Refused(f"{SpeechGateConstants.MSG_PARAM_FAILED}: {exc}")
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
                return Sgate_Refused(SpeechGateConstants.MSG_STORE_FAILED)
            engine, output, rate = self.__m_engine, self.__m_output, self.m_sample_rate
            applied = Sgate_Apply_Settings(engine, output, self.__m_cfg, rate)
            if (self.__m_cfg.m_lookahead_ms, self.__m_cfg.m_gate_mode) != old_geometry:
                applied = self.__m_request_geometry() and applied
            self.m_bump_param_version()
            if not applied:
                return Sgate_Refused(SpeechGateConstants.MSG_APPLY_FAILED)
            updated = SpeechGateConstants.MSG_PARAM_UPDATED.format(name=param_name)
            return ServiceResult.s_Ok(True, updated)
        except Exception as exc:
            return Sgate_Refused(f"{SpeechGateConstants.MSG_PARAM_FAILED}: {exc}")
        finally:
            pass

    def m_restore_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Saved value: a detector whose model is missing stays selected and runs its fallback."""
        try:
            if param_name not in (SpeechGateParamKeys.BACKEND, SpeechGateParamKeys.MODEL_PATH):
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
            engine, output, rate = self.__m_engine, self.__m_output, self.m_sample_rate
            done.append(Sgate_Apply_Settings(engine, output, self.__m_cfg, rate))
            return all([*done, self.m_reset()])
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
            failed = SpeechGateConstants.MSG_SAMPLE_RATE_FAILED
            return res if res.m_is_err() else ServiceResult.s_Err(failed)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_SAMPLE_RATE_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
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
            done = [super().m_reset(), self.__m_engine.m_reset(), self.__m_output.m_clear_delay()]
            done.append(self.__m_output.m_jump_to(Sgate_Initial_Open(self.__m_cfg)))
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
            restored = Sgate_Sync_Detector(self.__m_engine, self.__m_cfg, own, wanted)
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
                self.__m_engine.m_get_host().m_add_copy(clone.__m_engine.m_get_host())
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
        """Start the inference thread; until then every block is inferred inline."""
        try:
            return self.__m_engine.m_start_async()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Join the inference thread and infer inline again; the hook is released."""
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
            return self.__m_reporter.m_build_status(snapshot, tripped)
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
        """Bypassed or unwired: close and empty the node (__m_close_and_empty), release the hook."""
        try:
            return self.__m_close_and_empty() and self.__m_publisher.m_force_inactive(reason)
        except Exception:
            return False
        finally:
            pass

    def __m_close_and_empty(self) -> bool:
        """Forget the decision, drop the delayed sound and rest closed (open in OBSERVE, KD-036)."""
        try:
            self.__m_engine.m_forget_decision()
            self.__m_output.m_clear_delay()
            self.__m_apply_geometry()
            return self.__m_output.m_jump_to(self.__m_cfg.m_gate_mode == GateOutputMode.OBSERVE)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_vad_change(
        self, params: Mapping[str, object], from_defaults: bool = False
    ) -> bool:
        """Off the DSP thread: load the detector these settings ask for (IVoiceModelHost)."""
        try:
            return self.__m_engine.m_get_host().m_load_ahead(self.__m_cfg, params, from_defaults)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_vad_model(self, backend: str) -> IPreparedVoiceDetector | None:
        """Off the DSP thread: load the detector when this node is configured for backend."""
        try:
            return self.__m_engine.m_get_host().m_prepare_runner(self.__m_cfg, backend)
        except Exception:
            return None
        finally:
            pass

    def m_reload_vad_model(self, prepared: IPreparedVoiceDetector | None) -> ServiceResult[bool]:
        """DSP thread: install the prepared detector (no restart); OK when it runs."""
        try:
            return self.__m_engine.m_get_host().m_reload_runner(self.__m_cfg, prepared)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Start a lazy shadow worker once, then run the AudioNode template."""
        try:
            self.__m_output.m_begin_block()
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
        """Switched on again: close and empty, hook released, as after unwiring (KD-025, KD-036)."""
        try:
            if self.__m_close_and_empty():
                self.__m_publisher.m_force_inactive(VoiceActivityReason.BYPASS)
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delayed fail-open (or silent fail-closed) output keeps the latency constant."""
        try:
            self.__m_publisher.m_force_inactive(VoiceActivityReason.FAULT)
            gain = self.__m_reporter.m_report_fault(self.m_telemetry)
            return self.__m_output.m_recover_block(audio_buffer, gain)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delay, detect, decide, fade and gate one block (0 alloc, 0 locks)."""
        try:
            sample_count = int(audio_buffer.shape[0])
            output, engine = self.__m_output, self.__m_engine
            if sample_count <= 0 or not output.m_ensure(sample_count):
                return audio_buffer
            if output.m_is_geometry_due():
                self.__m_apply_geometry()
            output.m_store_block(audio_buffer)
            engine.m_run(audio_buffer, sample_count)
            faulted = engine.m_is_faulted()
            target_open = Sgate_Gate_Target(self.__m_cfg, engine, faulted)
            if target_open != self.__m_last_target_open:
                self.__m_last_target_open = target_open
                self.__m_reporter.m_log_edge(self.m_log_slot, target_open)
            floor_db = self.__m_cfg.m_get(SpeechGateParamKeys.FLOOR_DB)
            gated = output.m_render(audio_buffer, target_open, floor_db, faulted)
            self.__m_finish_block(sample_count, output.m_get_last_gain(), faulted)
            self.__m_processed += sample_count
            return gated
        except Exception as exc:
            raise RuntimeError(f"SpeechGateNode processing failed: {exc}") from exc
        finally:
            pass

    def __m_finish_block(self, sample_count: int, gain: float, faulted: bool) -> bool:
        """Advance the push-to-talk hook and publish the telemetry of one block."""
        try:
            latency = self.m_get_latency_samples()
            reading = self.__m_reporter.m_read_block(
                sample_count=sample_count,
                sample_rate=self.m_sample_rate,
                is_enabled=self.m_enabled,
                is_faulted=faulted,
                gain_linear=gain,
                latency_samples=latency,
            )
            is_hook_active = self.__m_publisher.m_follow_block(reading)
            return self.__m_reporter.m_publish_block(self.m_telemetry, reading, is_hook_active)
        except Exception:
            return False
        finally:
            pass

    def m_is_output_silent(self) -> bool:
        """Return True while the closed gate lets nothing through (AI Denoise rests then)."""
        try:
            return self.__m_output.m_is_silent() and self.m_enabled
        except Exception:
            return False
        finally:
            pass
