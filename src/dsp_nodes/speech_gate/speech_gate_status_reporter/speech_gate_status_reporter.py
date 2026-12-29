"""Turns the state of the detector and the gate into telemetry, log events and the API status."""

from src.dsp_core import (
    DisplayDecimalsConstants,
    DspEventCode,
    DspLog,
    NodeTelemetry,
    TimeUnitConstants,
    VadStatus,
    VoiceActivityEvent,
    VoiceActivityState,
)
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_block_reading import SpeechGateBlockReading
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_telemetry_keys import SpeechGateTelemetryKeys


class SpeechGateStatusReporter:
    """Never changes what the gate does."""

    def __init__(self, engine: SpeechDecisionEngine, config: SpeechGateParameterConfig) -> None:
        """Bind the detector and the settings that are reported."""
        try:
            self.__m_engine: SpeechDecisionEngine = engine
            self.__m_config: SpeechGateParameterConfig = config
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechGateStatusReporter") from exc
        finally:
            pass

    def m_get_backend_name(self) -> str:
        """Return the id of the running detector as a string (enum value or plain string)."""
        try:
            runner = self.__m_engine.m_get_host().m_get_runner()
            if runner is None:
                return ""
            backend = runner.m_get_backend_id()
            return str(getattr(backend, "value", backend))
        except Exception:
            return ""
        finally:
            pass

    def m_log_edge(self, log_slot: int, is_open: bool) -> bool:
        """Real-time log event for a gate that starts to open or close."""
        try:
            code = DspEventCode.SPEECH_GATE_OPENED if is_open else DspEventCode.SPEECH_GATE_CLOSED
            engine = self.__m_engine
            level_db = engine.m_get_input_level_db()
            DspLog.s_RtEvent(code, log_slot, engine.m_get_probability(), level_db)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_read_block(
        self,
        sample_count: int,
        sample_rate: int,
        is_enabled: bool,
        is_faulted: bool,
        gain_linear: float,
        latency_samples: int,
    ) -> SpeechGateBlockReading:
        """Audio thread: complete what the node did to one block with what the detector says."""
        try:
            engine = self.__m_engine
            return SpeechGateBlockReading(
                m_sample_count=sample_count,
                m_sample_rate=sample_rate,
                m_is_enabled=is_enabled,
                m_is_faulted=is_faulted,
                m_is_speech=engine.m_is_open(),
                m_state=engine.m_get_state(),
                m_probability=engine.m_get_probability(),
                m_warmup_hops=engine.m_get_warmup(),
                m_backend=self.m_get_backend_name(),
                m_gain_linear=gain_linear,
                m_latency_samples=latency_samples,
                m_release_hold_samples=self.__m_release_samples(latency_samples, sample_rate),
            )
        except Exception as exc:
            raise RuntimeError(f"Reading the block failed: {exc}") from exc
        finally:
            pass

    def __m_release_samples(self, latency_samples: int, sample_rate: int) -> int:
        """Samples by which the push-to-talk release is held back (0 without release alignment)."""
        try:
            if not self.__m_config.m_ptt_release_align:
                return 0
            release_ms = self.__m_config.m_get(SpeechGateParamKeys.RELEASE_MS)
            return latency_samples + DspUnitConverter.s_MsToSamples(release_ms, sample_rate)
        except Exception:
            return 0
        finally:
            pass

    def m_publish_block(
        self, telemetry: NodeTelemetry, reading: SpeechGateBlockReading, is_hook_active: bool
    ) -> bool:
        """Audio thread: publish the metrics of one block."""
        try:
            keys = SpeechGateTelemetryKeys
            level_db = self.__m_engine.m_get_input_level_db()
            telemetry.m_set_custom_metric(
                keys.INPUT_LEVEL_DBFS, round(level_db, SpeechGateConstants.LEVEL_DB_DECIMALS)
            )
            telemetry.m_set_custom_metric(keys.LEVEL_GATE_OPEN, self.__m_engine.m_is_level_open())
            telemetry.m_set_custom_metric(
                keys.SPEECH_PROBABILITY,
                round(reading.m_probability, DisplayDecimalsConstants.PROBABILITY_DECIMALS),
            )
            telemetry.m_set_custom_metric(keys.SPEECH_ACTIVE, is_hook_active)
            telemetry.m_set_custom_metric(keys.VAD_STATE, reading.m_state.value)
            telemetry.m_set_custom_metric(keys.VAD_BACKEND, reading.m_backend)
            telemetry.m_set_custom_metric(keys.VAD_FAULT, reading.m_is_faulted)
            telemetry.m_set_custom_metric(keys.LATENCY_SAMPLES, reading.m_latency_samples)
            telemetry.m_set_custom_metric(keys.GAIN_LINEAR, reading.m_gain_linear)
            telemetry.m_set_custom_metric(keys.WARMUP_REMAINING, reading.m_warmup_hops)
            block_ms = DspUnitConverter.s_SamplesToMs(reading.m_sample_count, reading.m_sample_rate)
            return self.__m_publish_worker(telemetry, block_ms)
        except Exception:
            return False
        finally:
            pass

    def __m_publish_worker(self, telemetry: NodeTelemetry, block_ms: float) -> bool:
        """Publish the model, the times of the detector and what its queues dropped."""
        try:
            keys = SpeechGateTelemetryKeys
            host = self.__m_engine.m_get_host()
            worker = host.m_get_worker()
            hop_ms = host.m_get_hop_ms()
            inference_us = worker.m_get_last_inference_us()
            inference_ms = inference_us / TimeUnitConstants.US_PER_MS
            decision_ms = hop_ms + inference_ms + worker.m_get_resampler_delay_ms()
            telemetry.m_set_custom_metric(
                keys.VAD_DECISION_LATENCY_MS,
                round(decision_ms, SpeechGateConstants.DECISION_LATENCY_DECIMALS),
            )
            telemetry.m_set_custom_metric(
                keys.VAD_INFERENCE_US,
                round(inference_us, SpeechGateConstants.INFERENCE_US_DECIMALS),
            )
            telemetry.m_set_custom_metric(
                keys.ONSET_CLIP_RISK, self.__m_has_onset_clip_risk(hop_ms, inference_ms, block_ms)
            )
            telemetry.m_set_custom_metric(keys.FRAMES_DROPPED, worker.m_get_dropped_samples())
            telemetry.m_set_custom_metric(keys.VAD_HOPS_DROPPED, worker.m_get_dropped_hops())
            is_loaded = host.m_is_model_loaded(self.__m_config)
            telemetry.m_set_custom_metric(keys.MODEL_LOADED, is_loaded)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_has_onset_clip_risk(self, hop_ms: float, inference_ms: float, block_ms: float) -> bool:
        """True when the lookahead < estimated detection time + ONSET_SAFETY_MS (diagnostic only).

        The detection time includes the minimum speech time (onsetMs): longer onsets clip word
        starts. OBSERVE passes the sound untouched, so it clips none.
        """
        try:
            if self.__m_config.m_gate_mode == GateOutputMode.OBSERVE:
                return False
            onset_ms = self.__m_config.m_get(SpeechGateParamKeys.ONSET_MS)
            hops_ms = SpeechGateConstants.ONSET_RISK_HOPS * hop_ms
            detection_ms = hops_ms + inference_ms + block_ms + onset_ms
            if self.__m_engine.m_is_async():
                detection_ms += SpeechGateConstants.WORKER_IDLE_SLEEP_MS
            lookahead_ms = float(self.__m_config.m_lookahead_ms)
            return lookahead_ms < detection_ms + SpeechGateConstants.ONSET_SAFETY_MS
        except Exception:
            return True
        finally:
            pass

    def m_report_fault(self, telemetry: NodeTelemetry) -> float:
        """Show a block the node could not process: fault, no speech, and the gain returned.

        The fail policy decides that gain, except in OBSERVE, which never mutes.
        """
        gain = 1.0
        try:
            config = self.__m_config
            is_gating = config.m_gate_mode == GateOutputMode.GATE
            if is_gating and config.m_fail_policy == FailPolicy.FAIL_CLOSED:
                gain = 0.0
            silent = VoiceActivityState.SILENT.value
            telemetry.m_set_custom_metric(SpeechGateTelemetryKeys.VAD_FAULT, True)
            telemetry.m_set_custom_metric(SpeechGateTelemetryKeys.SPEECH_ACTIVE, False)
            telemetry.m_set_custom_metric(SpeechGateTelemetryKeys.VAD_STATE, silent)
            telemetry.m_set_custom_metric(SpeechGateTelemetryKeys.GAIN_LINEAR, gain)
            return gain
        except Exception:
            return gain
        finally:
            pass

    def m_build_status(self, event: VoiceActivityEvent, is_tripped: bool) -> VadStatus:
        """Merge the published hook state with the detector's; valid before the first block too."""
        try:
            return VadStatus(
                node_id=event.m_node_id,
                active=event.m_active,
                probability=round(
                    event.m_probability, DisplayDecimalsConstants.PROBABILITY_DECIMALS
                ),
                state=event.m_state.value,
                backend=event.m_backend,
                model_loaded=self.__m_engine.m_get_host().m_is_model_loaded(self.__m_config),
                vad_fault=is_tripped or self.__m_engine.m_is_faulted(),
            )
        except Exception:
            return VadStatus()
        finally:
            pass
