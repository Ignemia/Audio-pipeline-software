"""Telemetry and timing helpers for SpeechGateNode."""

from collections.abc import Mapping
from typing import Any

from src.dsp_core import (
    DspBaseConstants,
    DspEventCode,
    DspLog,
    NodeTelemetry,
    ServiceResult,
    StatusCode,
    VadStatus,
    VoiceActivityEvent,
    VoiceActivityReason,
    VoiceActivityState,
)
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.speech_gate_telemetry_keys import SpeechGateTelemetryKeys as T
from src.dsp_nodes.speech_gate.vad_edge_publisher import VadEdgePublisher


def Sgate_Backend_Name(runner: Any) -> str:
    """Return the runner backend id as a string (enum value or plain string)."""
    try:
        if runner is None:
            return ""
        backend = runner.m_get_backend_id()
        return str(getattr(backend, "value", backend))
    except Exception:
        return ""
    finally:
        pass


def Sgate_Switch_Detector(
    engine: SpeechDecisionEngine,
    cfg: SpeechGateParameterConfig,
    stored: dict[str, object],
    wanted: Mapping[str, object],
    is_restored: bool = False,
) -> ServiceResult[bool]:
    """Take over backend and modelPath from wanted in one step: a model fits one backend only.

    is_restored keeps a saved choice whose model is missing and runs a stand-in (KD-039).
    """
    try:
        changes: dict[str, object] = {}
        for key in (P.BACKEND, P.MODEL_PATH):
            if key not in wanted:
                continue
            check = cfg.m_validate(key, wanted[key])
            if check.m_is_err():
                return check.m_as_error(False)
            changes[key] = check.m_get_data()
        if not is_restored:
            switched = engine.m_get_host().m_switch_backend(changes, cfg)
            if switched.m_is_err():
                return switched
        for key, value in changes.items():
            if not cfg.m_commit(key, value, stored):
                return ServiceResult.s_Err(C.MSG_STORE_FAILED, StatusCode.ERROR, False)
        if is_restored and changes and not engine.m_get_host().m_restore_backend(cfg):
            return ServiceResult.s_Err(C.MSG_BACKEND_SWITCH_FAILED, StatusCode.ERROR, False)
        return ServiceResult.s_Ok(True, "")
    except Exception as exc:
        failed = f"{C.MSG_BACKEND_SWITCH_FAILED}: {exc}"
        return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
    finally:
        pass


def Sgate_Initial_Open(cfg: SpeechGateParameterConfig) -> bool:
    """Fresh/warm-up gate position: open for fail-open or OBSERVE."""
    try:
        fail_open = cfg.m_fail_policy == FailPolicy.FAIL_OPEN
        return fail_open or cfg.m_gate_mode == GateOutputMode.OBSERVE
    except Exception:
        return True
    finally:
        pass


def Sgate_Log_Edge(log_slot: int, is_open: bool, engine: SpeechDecisionEngine) -> bool:
    """Real-time log event for a gate that starts to open or close."""
    try:
        code = DspEventCode.SPEECH_GATE_OPENED if is_open else DspEventCode.SPEECH_GATE_CLOSED
        DspLog.s_RtEvent(code, log_slot, engine.m_get_probability(), engine.m_get_input_level_db())
        return True
    except Exception:
        return False
    finally:
        pass


def Sgate_Onset_Clip_Risk(
    lookahead_ms: float,
    hop_ms: float,
    inference_us: float,
    block_ms: float,
    is_async: bool,
    onset_ms: float = 0.0,
) -> bool:
    """True when L < estimated T_det + ONSET_SAFETY_MS (latency budget, diagnostic only).

    T_det includes the minimum speech time (onsetMs): longer onsets clip word starts.
    """
    try:
        inference_ms = inference_us / DspBaseConstants.US_PER_MS
        t_det = C.ONSET_RISK_HOPS * hop_ms + inference_ms + block_ms + onset_ms
        if is_async:
            t_det += C.WORKER_IDLE_SLEEP_MS
        return lookahead_ms < t_det + C.ONSET_SAFETY_MS
    except Exception:
        return True
    finally:
        pass


def Sgate_Publish_Telemetry(
    telemetry: NodeTelemetry,
    probability: float,
    active: bool,
    state: VoiceActivityState,
    backend: str,
    decision_latency_ms: float,
    inference_us: float,
    fault: bool,
    latency_samples: int,
    gain: float,
    clip_risk: bool,
    dropped: int,
    model_loaded: bool,
    warmup: int,
) -> bool:
    """Publish the decision metrics; Sgate_Publish_Block adds the level and hop-drop ones."""
    try:
        telemetry.m_set_custom_metric(
            T.SPEECH_PROBABILITY,
            round(probability, DspBaseConstants.PROBABILITY_DECIMALS),
        )
        telemetry.m_set_custom_metric(T.SPEECH_ACTIVE, active)
        telemetry.m_set_custom_metric(T.VAD_STATE, state.value)
        telemetry.m_set_custom_metric(T.VAD_BACKEND, backend)
        telemetry.m_set_custom_metric(
            T.VAD_DECISION_LATENCY_MS, round(decision_latency_ms, C.DECISION_LATENCY_DECIMALS)
        )
        telemetry.m_set_custom_metric(
            T.VAD_INFERENCE_US, round(inference_us, C.INFERENCE_US_DECIMALS)
        )
        telemetry.m_set_custom_metric(T.VAD_FAULT, fault)
        telemetry.m_set_custom_metric(T.LATENCY_SAMPLES, latency_samples)
        telemetry.m_set_custom_metric(T.GAIN_LINEAR, gain)
        telemetry.m_set_custom_metric(T.ONSET_CLIP_RISK, clip_risk)
        telemetry.m_set_custom_metric(T.FRAMES_DROPPED, dropped)
        telemetry.m_set_custom_metric(T.MODEL_LOADED, model_loaded)
        telemetry.m_set_custom_metric(T.WARMUP_REMAINING, warmup)
        return True
    except Exception:
        return False
    finally:
        pass


def Sgate_Publish_Block(
    telemetry: NodeTelemetry,
    engine: SpeechDecisionEngine,
    cfg: SpeechGateParameterConfig,
    decision: tuple[bool, bool, VoiceActivityState, str],
    gate: tuple[int, float, int],
    block_ms: float,
) -> bool:
    """Publish one block: decision = active, fault, state, backend; gate = latency, gain, warmup."""
    try:
        active, fault, state, backend = decision
        latency, gain, warmup = gate
        host = engine.m_get_host()
        worker = host.m_get_worker()
        hop_ms = host.m_get_hop_ms()
        inference_us = worker.m_get_last_inference_us()
        clip_risk = Sgate_Onset_Clip_Risk(
            float(cfg.m_lookahead_ms),
            hop_ms,
            inference_us,
            block_ms,
            engine.m_is_async(),
            cfg.m_get(P.ONSET_MS),
        )
        inference_ms = inference_us / DspBaseConstants.US_PER_MS
        decision_ms = hop_ms + inference_ms + worker.m_get_resampler_delay_ms()
        level_db = round(engine.m_get_input_level_db(), C.LEVEL_DB_DECIMALS)
        telemetry.m_set_custom_metric(T.INPUT_LEVEL_DBFS, level_db)
        telemetry.m_set_custom_metric(T.LEVEL_GATE_OPEN, engine.m_is_level_open())
        telemetry.m_set_custom_metric(T.VAD_HOPS_DROPPED, worker.m_get_dropped_hops())
        return Sgate_Publish_Telemetry(
            telemetry,
            engine.m_get_probability(),
            active,
            state,
            backend,
            decision_ms,
            inference_us,
            fault,
            latency,
            gain,
            clip_risk,
            worker.m_get_dropped_samples(),
            host.m_is_model_loaded(cfg),
            warmup,
        )
    except Exception:
        return False
    finally:
        pass


def Sgate_Report_Fault(telemetry: NodeTelemetry, cfg: SpeechGateParameterConfig) -> float:
    """Show a block the node could not process: fault, no speech, and the gain that is returned.

    The fail policy decides that gain, except in OBSERVE, which never mutes.
    """
    gain = 1.0
    try:
        if cfg.m_gate_mode == GateOutputMode.GATE and cfg.m_fail_policy == FailPolicy.FAIL_CLOSED:
            gain = 0.0
        telemetry.m_set_custom_metric(T.VAD_FAULT, True)
        telemetry.m_set_custom_metric(T.SPEECH_ACTIVE, False)
        telemetry.m_set_custom_metric(T.VAD_STATE, VoiceActivityState.SILENT.value)
        telemetry.m_set_custom_metric(T.GAIN_LINEAR, gain)
        return gain
    except Exception:
        return gain
    finally:
        pass


def Sgate_Build_Vad_Status(
    engine: SpeechDecisionEngine,
    cfg: SpeechGateParameterConfig,
    event: VoiceActivityEvent,
    is_tripped: bool,
) -> VadStatus:
    """Merge the published hook state with the detector's; valid before the first block too."""
    try:
        return VadStatus(
            node_id=event.m_node_id,
            active=event.m_active,
            probability=round(event.m_probability, DspBaseConstants.PROBABILITY_DECIMALS),
            state=event.m_state.value,
            backend=event.m_backend,
            model_loaded=engine.m_get_host().m_is_model_loaded(cfg),
            vad_fault=is_tripped or engine.m_is_faulted(),
        )
    except Exception:
        return VadStatus()
    finally:
        pass


def Sgate_Gate_Target(
    cfg: SpeechGateParameterConfig, engine: SpeechDecisionEngine, faulted: bool
) -> bool:
    """Desired gate position: open in OBSERVE, the fail policy while faulted or warming up."""
    try:
        if cfg.m_gate_mode == GateOutputMode.OBSERVE:
            return True
        if faulted or engine.m_get_warmup() > 0:
            return cfg.m_fail_policy == FailPolicy.FAIL_OPEN
        return engine.m_is_open()
    except Exception:
        return True
    finally:
        pass


def Sgate_Release_Samples(cfg: SpeechGateParameterConfig, latency: int, sample_rate: int) -> int:
    """Samples by which the push-to-talk release is held back (0 without release alignment)."""
    try:
        if not cfg.m_ptt_release_align:
            return 0
        return latency + DspUnitConverter.s_MsToSamples(cfg.m_get(P.RELEASE_MS), sample_rate)
    except Exception:
        return 0
    finally:
        pass


def Sgate_Is_Silent(
    cfg: SpeechGateParameterConfig, mode: GateOutputMode, was_closed: bool, is_closed: bool
) -> bool:
    """True when a block was held at the closed level throughout, and that level is silence."""
    try:
        held = was_closed and is_closed and mode == GateOutputMode.GATE
        return held and cfg.m_get(P.FLOOR_DB) <= C.SILENT_FLOOR_DB
    except Exception:
        return False
    finally:
        pass


def Sgate_Finish_Block(
    telemetry: NodeTelemetry,
    engine: SpeechDecisionEngine,
    cfg: SpeechGateParameterConfig,
    publisher: VadEdgePublisher,
    condition: tuple[bool, bool],
    block: tuple[int, float, int, int],
) -> bool:
    """Advance hook and telemetry; condition = enabled, faulted; block = n, gain, delay, rate."""
    try:
        enabled, faulted = condition
        sample_count, gain, latency, sample_rate = block
        warmup = engine.m_get_warmup()
        hook_active = enabled and not faulted and warmup == 0 and engine.m_is_open()
        backend = Sgate_Backend_Name(engine.m_get_host().m_get_runner())
        state = engine.m_get_state()
        if faulted or not enabled:  # fading out after a bypass: the key stays up
            reason = VoiceActivityReason.FAULT if faulted else VoiceActivityReason.BYPASS
            publisher.m_force_inactive(reason)
        else:
            release = Sgate_Release_Samples(cfg, latency, sample_rate)
            publisher.m_update(
                hook_active, engine.m_get_probability(), state, sample_count, release, backend
            )
        return Sgate_Publish_Block(
            telemetry,
            engine,
            cfg,
            (hook_active, faulted, state, backend),
            (latency, gain, warmup),
            DspUnitConverter.s_SamplesToMs(sample_count, sample_rate),
        )
    except Exception:
        return False
    finally:
        pass
