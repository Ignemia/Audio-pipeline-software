"""Decision, telemetry and status helpers for FormantVadNode."""

from src.dsp_core import (
    DspEventCode,
    DspLog,
    NodeTelemetry,
    TelemetryKeys,
    VadStatusKeys,
    VoiceActivityEvent,
)
from src.dsp_nodes.formant_vad.formant_decision_engine import FormantDecisionEngine
from src.dsp_nodes.formant_vad.formant_vad_constants import FormantVadConstants as K
from src.dsp_nodes.formant_vad.formant_vad_param_keys import FormantVadParamKeys as P
from src.dsp_nodes.formant_vad.formant_vad_telemetry_keys import FormantVadTelemetryKeys as T
from src.dsp_nodes.voice_gate_common import (
    FailPolicy,
    GateOutputMode,
    VoiceGateConstants,
    VoiceGateParameterConfig,
)


def Fvad_Initial_Open(config: VoiceGateParameterConfig) -> bool:
    """Position of a fresh gate: open for fail-open or OBSERVE."""
    try:
        observing = config.m_gate_mode == GateOutputMode.OBSERVE
        return observing or config.m_fail_policy == FailPolicy.FAIL_OPEN
    except Exception:
        return True
    finally:
        pass


def Fvad_Gate_Target(
    config: VoiceGateParameterConfig, engine: FormantDecisionEngine, faulted: bool
) -> bool:
    """Wanted position: open in OBSERVE, the fail policy without a model or while warming up."""
    try:
        if faulted or engine.m_get_warmup() > 0:
            return Fvad_Initial_Open(config)
        return config.m_gate_mode == GateOutputMode.OBSERVE or engine.m_is_open()
    except Exception:
        return True
    finally:
        pass


def Fvad_Release_Samples(config: VoiceGateParameterConfig, latency: int, sample_rate: int) -> int:
    """Samples by which the push-to-talk release waits for the delayed audio."""
    try:
        if not config.m_ptt_release_align:
            return 0
        fade = config.m_get(P.RELEASE_MS) * sample_rate / VoiceGateConstants.MS_PER_S
        return latency + int(fade)
    except Exception:
        return 0
    finally:
        pass


def Fvad_Log_Edge(log_slot: int, is_open: bool, engine: FormantDecisionEngine) -> bool:
    """Real-time log event for a gate that starts to open or close."""
    try:
        code = DspEventCode.SPEECH_GATE_OPENED if is_open else DspEventCode.SPEECH_GATE_CLOSED
        DspLog.s_RtEvent(code, log_slot, engine.m_get_probability(), engine.m_get_input_level_db())
        return True
    except Exception:
        return False
    finally:
        pass


def Fvad_Publish_Telemetry(
    telemetry: NodeTelemetry,
    engine: FormantDecisionEngine,
    active: bool,
    faulted: bool,
    latency: int,
    gain: float,
) -> bool:
    """Publish every FormantVadTelemetryKeys metric for the last block."""
    try:
        metric = telemetry.m_set_custom_metric
        metric(T.SPEECH_PROBABILITY, round(engine.m_get_probability(), 4))
        metric(T.SPEECH_ACTIVE, active)
        metric(T.VAD_STATE, engine.m_get_state().value)
        metric(T.VAD_BACKEND, K.BACKEND_NAME)
        metric(T.VAD_INFERENCE_US, round(engine.m_get_inference_us(), 1))
        metric(T.VAD_FAULT, faulted)
        metric(T.MODEL_LOADED, engine.m_is_ready())
        metric(T.LATENCY_SAMPLES, latency)
        metric(T.GAIN_LINEAR, gain)
        metric(T.WARMUP_REMAINING, engine.m_get_warmup())
        metric(T.INPUT_LEVEL_DBFS, round(engine.m_get_input_level_db(), 1))
        metric(T.LEVEL_GATE_OPEN, engine.m_is_level_open())
        metric(T.VOICE_KIND, engine.m_get_voice_kind().name.lower())
        decision = engine.m_get_decision()
        for formant in range(K.FORMANT_COUNT):
            metric(T.FORMANT_BASE_HZ[formant], round(float(decision.m_base_hz[formant]), 1))
            metric(T.FORMANT_RANGE_HZ[formant], round(float(decision.m_range_hz[formant]), 1))
        return True
    except Exception:
        return False
    finally:
        pass


def Fvad_Build_Status(telemetry: NodeTelemetry, event: VoiceActivityEvent) -> dict[str, object]:
    """Merge the published hook state with the node's model and fault telemetry."""
    try:
        custom = telemetry.m_to_dict().get(TelemetryKeys.CUSTOM_METRICS, {})
        status = event.m_to_dict()
        return {
            VadStatusKeys.NODE_ID: status["node_id"],
            VadStatusKeys.ACTIVE: status["active"],
            VadStatusKeys.PROBABILITY: status["probability"],
            VadStatusKeys.STATE: status["state"],
            VadStatusKeys.BACKEND: K.BACKEND_NAME,
            VadStatusKeys.MODEL_LOADED: bool(custom.get(T.MODEL_LOADED, False)),
            VadStatusKeys.VAD_FAULT: bool(custom.get(T.VAD_FAULT, False)),
        }
    except Exception:
        return {}
    finally:
        pass
