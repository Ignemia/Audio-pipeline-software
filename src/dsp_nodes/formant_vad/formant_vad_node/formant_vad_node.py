"""Formant activation VAD: passes speech through, detected by a tiny network on formant bands."""

from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    ILatencyReportingNode,
    IVoiceActivitySource,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
    VoiceActivityEvent,
    VoiceActivityReason,
    VoiceKind,
)
from src.dsp_math import BypassCrossfader, CircularDelayLine, ScratchBuffer
from src.dsp_nodes.formant_vad.formant_decision_engine import FormantDecisionEngine
from src.dsp_nodes.formant_vad.formant_detector import FormantDetector
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.formant_vad_node.utils import (
    Fvad_Build_Status,
    Fvad_Gate_Target,
    Fvad_Initial_Open,
    Fvad_Log_Edge,
    Fvad_Publish_Telemetry,
    Fvad_Release_Samples,
)
from src.dsp_nodes.formant_vad.formant_vad_param_keys import FormantVadParamKeys as P
from src.dsp_nodes.voice_gate_common import (
    FailPolicy,
    GateFadeEnvelope,
    GateOutputMode,
    VadEdgePublisher,
    VoiceGateConstants,
    VoiceGateParameterConfig,
)


class FormantVadNode(AudioNode, IVoiceActivitySource, ILatencyReportingNode):
    """Same main output as the Speech Gate; the detector is the node's own network (issue #1)."""

    def __init__(
        self,
        node_id: str = NodeIds.FORMANT_VAD,
        name: str = K.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        detector: FormantDetector | None = None,
    ) -> None:
        """Build the engine, delay, fades and hook; loads the shipped model unless given one."""
        try:
            super().__init__(node_id, name, sample_rate, implementation_status)
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_config: VoiceGateParameterConfig = VoiceGateParameterConfig()
            self.__m_config.m_restore_defaults(self.m_parameters)
            chosen = detector if detector is not None else FormantDetector()
            self.__m_model_message: str = K.MSG_MODEL_OK
            if detector is None:
                self.__m_model_message = chosen.m_load().m_get_message()
            self.__m_engine: FormantDecisionEngine = FormantDecisionEngine(chosen)
            self.__m_delay: CircularDelayLine = CircularDelayLine(1)
            self.__m_fade: GateFadeEnvelope = GateFadeEnvelope()
            self.__m_publisher: VadEdgePublisher = VadEdgePublisher(node_id)
            capacity = K.INITIAL_SCRATCH_CAPACITY
            self.__m_delayed: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_gain: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_out: np.ndarray = np.zeros(capacity, dtype=np.float32)
            self.__m_active_delay: int = 0
            self.__m_active_mode: GateOutputMode = GateOutputMode.GATE
            self.__m_pending_geometry: bool = False
            self.__m_last_target_open: bool = True
            self.__m_has_processed: bool = False
            self.__m_bypass_released: bool = False
            if not self.__m_configure_rate() or not self.m_reset():
                raise RuntimeError("configuration failed")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing FormantVadNode: {exc}") from exc
        finally:
            pass

    def __m_configure_rate(self) -> bool:
        """(Re)build everything that depends on the sample rate."""
        try:
            longest = VoiceGateConstants.MAX_LOOKAHEAD_MS * self.m_sample_rate
            self.__m_delay.m_configure(round(longest / VoiceGateConstants.MS_PER_S))
            rate_ok = self.__m_engine.m_configure_rate(self.m_sample_rate, self.__m_config)
            return self.__m_apply_parameters() and rate_ok
        except Exception:
            return False
        finally:
            pass

    def __m_apply_parameters(self) -> bool:
        """Push thresholds and times to the engine and the fades."""
        try:
            config = self.__m_config
            self.__m_fade.m_configure(
                self.m_sample_rate,
                config.m_get(P.ATTACK_MS),
                config.m_get(P.RELEASE_MS),
                config.m_get(P.FLOOR_DB),
            )
            return self.__m_engine.m_configure(config)
        except Exception:
            return False
        finally:
            pass

    def __m_apply_geometry(self) -> bool:
        """Switch lookahead and output mode; only while closed or before any audio."""
        try:
            self.__m_active_mode = self.__m_config.m_gate_mode
            self.__m_active_delay = self.m_get_latency_samples()
            self.__m_pending_geometry = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the lookahead in samples, 0 in OBSERVE."""
        try:
            if self.__m_config.m_gate_mode == GateOutputMode.OBSERVE:
                return 0
            lookahead = self.__m_config.m_lookahead_ms * self.m_sample_rate
            return round(lookahead / VoiceGateConstants.MS_PER_S)
        except Exception:
            return 0
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Check a value without storing it."""
        try:
            check = self.__m_config.m_validate(param_name, value)
            if check.m_is_err():
                return ServiceResult.s_Err(check.m_get_message(), check.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Check, store and apply a value; a new lookahead or mode waits for a closed gate."""
        try:
            check = self.__m_config.m_validate(param_name, value)
            if check.m_is_err():
                return ServiceResult.s_Err(check.m_get_message(), check.m_get_code(), False)
            before = (self.__m_config.m_lookahead_ms, self.__m_config.m_gate_mode)
            if not self.__m_config.m_commit(param_name, check.m_get_data(), self.m_parameters):
                return ServiceResult.s_Err(f"'{param_name}' was not stored", data=False)
            self.__m_apply_parameters()
            if (self.__m_config.m_lookahead_ms, self.__m_config.m_gate_mode) != before:
                self.__m_request_geometry()
            self.m_bump_param_version()
            return ServiceResult.s_Ok(True, f"Parameter '{param_name}' updated")
        except Exception as exc:
            return ServiceResult.s_Err(f"Failed setting '{param_name}': {exc}", data=False)
        finally:
            pass

    def __m_request_geometry(self) -> bool:
        """New lookahead or mode: apply now on a fresh node, else fade out first."""
        try:
            if self.__m_has_processed:
                self.__m_pending_geometry = True
                return self.__m_fade.m_force(False)
            self.__m_fade.m_reset(Fvad_Initial_Open(self.__m_config))
            return self.__m_apply_geometry()
        except Exception:
            return False
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore every parameter to its default."""
        try:
            cleared = super().m_clear_parameters()
            self.__m_config.m_restore_defaults(self.m_parameters)
            return self.__m_apply_parameters() and self.m_reset() and cleared
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Adapt delay, detector and fades to a new rate."""
        try:
            result = super().m_set_sample_rate(sample_rate)
            if result.m_is_ok():
                self.__m_configure_rate()
                self.m_reset()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(f"Sample rate update failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear detector, delay, fades and hook."""
        try:
            super().m_reset()
            self.__m_engine.m_reset()
            self.__m_delay.m_reset()
            self.__m_fade.m_reset(Fvad_Initial_Open(self.__m_config))
            self.__m_publisher.m_reset()
            self.__m_has_processed = False
            return self.__m_apply_geometry()
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Return a solo copy that never drives the push-to-talk hook."""
        try:
            clone = self.m_clone_by_construction()
            if isinstance(clone, FormantVadNode):
                clone.__m_publisher.m_set_enabled(False)
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning FormantVadNode: {exc}") from exc
        finally:
            pass

    def m_process(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Release the push-to-talk key at once when bypassed, then run the node template."""
        try:
            if self.m_enabled:
                self.__m_bypass_released = False
            elif not self.__m_bypass_released:
                reason = VoiceActivityReason.BYPASS
                self.__m_bypass_released = self.__m_publisher.m_force_inactive(reason)
            return super().m_process(audio_buffer)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Switched on again: start closed and empty."""
        try:
            self.m_release_vad(VoiceActivityReason.BYPASS)
            return 0
        except Exception:
            return 0
        finally:
            pass

    def m_fault_fallback(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Fail open with the same delay, or silent when configured to fail closed."""
        try:
            self.__m_publisher.m_force_inactive(VoiceActivityReason.FAULT)
            count = int(audio_buffer.shape[0])
            if count > self.__m_delayed.shape[0]:
                return audio_buffer
            delayed = self.__m_delayed[:count]
            self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
            if self.__m_config.m_fail_policy == FailPolicy.FAIL_CLOSED:
                delayed.fill(0.0)
            return delayed
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Delay, detect, decide and fade one block."""
        try:
            count = int(audio_buffer.shape[0])
            if count <= 0:
                return audio_buffer
            self.__m_ensure_scratch(count)
            if self.__m_pending_geometry and self.__m_fade.m_is_closed():
                self.__m_apply_geometry()
            delayed, gain = self.__m_delayed[:count], self.__m_gain[:count]
            out = self.__m_out[:count]
            # The detector goes first: if it fails, m_fault_fallback feeds the delay exactly once.
            self.__m_engine.m_run(audio_buffer, count)
            self.__m_delay.m_write_and_read(audio_buffer, delayed, self.__m_active_delay)
            faulted = self.__m_engine.m_is_faulted()
            target_open = Fvad_Gate_Target(self.__m_config, self.__m_engine, faulted)
            if target_open != self.__m_last_target_open:
                self.__m_last_target_open = target_open
                Fvad_Log_Edge(self.m_log_slot, target_open, self.__m_engine)
            self.__m_fade.m_fill_gain(gain, count, target_open)
            observing = self.__m_active_mode == GateOutputMode.OBSERVE
            np.multiply(audio_buffer if observing else delayed, gain, out=out)
            self.__m_finish_block(count, float(gain[count - 1]), faulted)
            self.__m_has_processed = True
            return out
        except Exception as exc:
            raise RuntimeError(f"FormantVadNode processing failed: {exc}") from exc
        finally:
            pass

    def __m_ensure_scratch(self, count: int) -> bool:
        """Grow the working arrays only when a block is larger than ever before."""
        try:
            self.__m_delayed = ScratchBuffer.s_Ensure(self.__m_delayed, count)
            self.__m_gain = ScratchBuffer.s_Ensure(self.__m_gain, count)
            self.__m_out = ScratchBuffer.s_Ensure(self.__m_out, count)
            return self.__m_fade.m_ensure_capacity(count)
        except Exception:
            raise
        finally:
            pass

    def __m_finish_block(self, count: int, gain: float, faulted: bool) -> bool:
        """Advance the push-to-talk hook and publish telemetry."""
        try:
            engine = self.__m_engine
            settled = not faulted and engine.m_get_warmup() == 0
            active = self.m_enabled and settled and engine.m_is_open()
            latency = self.m_get_latency_samples()
            if faulted or not self.m_enabled:
                reason = VoiceActivityReason.FAULT if faulted else VoiceActivityReason.BYPASS
                self.__m_publisher.m_force_inactive(reason)
            else:
                hold = Fvad_Release_Samples(self.__m_config, latency, self.m_sample_rate)
                self.__m_publisher.m_update(
                    active,
                    engine.m_get_probability(),
                    engine.m_get_state(),
                    count,
                    hold,
                    K.BACKEND_NAME,
                )
            return Fvad_Publish_Telemetry(self.m_telemetry, engine, active, faulted, latency, gain)
        except Exception:
            return False
        finally:
            pass

    def m_get_voice_kind(self) -> VoiceKind:
        """Return speech, whisper or singing while the gate is open, else NONE."""
        try:
            return self.__m_engine.m_get_voice_kind()
        except Exception:
            return VoiceKind.NONE
        finally:
            pass

    def m_get_model_message(self) -> str:
        """Return why the model is or is not loaded."""
        try:
            return self.__m_model_message
        except Exception:
            return ""
        finally:
            pass

    def m_get_vad_snapshot(self) -> VoiceActivityEvent:
        """Return the published push-to-talk state."""
        try:
            return self.__m_publisher.m_make_event(VoiceActivityReason.DECISION)
        except Exception:
            return VoiceActivityEvent(active=False, probability=0.0, seq=0)
        finally:
            pass

    def m_get_vad_status(self) -> dict[str, object]:
        """Return hook state, model and fault information."""
        try:
            return Fvad_Build_Status(self.m_telemetry, self.m_get_vad_snapshot())
        except Exception:
            return {}
        finally:
            pass

    def m_consume_vad_events(self, out: list[VoiceActivityEvent], max_n: int) -> int:
        """Hand pending push-to-talk edges to the broadcaster."""
        try:
            return self.__m_publisher.m_consume(out, max_n)
        except Exception:
            return 0
        finally:
            pass

    def m_is_vad_broadcast_enabled(self) -> bool:
        """Return False for solo copies."""
        try:
            return self.__m_publisher.m_is_enabled()
        except Exception:
            return False
        finally:
            pass

    def m_release_vad(self, reason: VoiceActivityReason) -> bool:
        """Bypassed or unwired: release the key and come back closed and empty."""
        try:
            self.__m_engine.m_reset()
            self.__m_delay.m_reset()
            self.__m_apply_geometry()
            self.__m_fade.m_reset(self.__m_active_mode == GateOutputMode.OBSERVE)
            return self.__m_publisher.m_force_inactive(reason)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_vad_model(self, backend: str) -> Any:
        """Downloaded detector models do not concern this node."""
        try:
            del backend
            return None
        except Exception:
            return None
        finally:
            pass

    def m_reload_vad_model(self, prepared: Any) -> bool:
        """Downloaded detector models do not concern this node."""
        try:
            del prepared
            return False
        except Exception:
            return False
        finally:
            pass
