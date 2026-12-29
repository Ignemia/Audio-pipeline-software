"""Detector switch and gate rules of SpeechGateNode."""

from collections.abc import Mapping

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig


def Sgate_Apply_Settings(
    engine: SpeechDecisionEngine,
    output: GateOutputStage,
    cfg: SpeechGateParameterConfig,
    sample_rate: int,
) -> bool:
    """Push decision parameters to the engine and ramp times to the fade."""
    try:
        fade_ok = output.m_configure_fade(
            sample_rate,
            cfg.m_get(SpeechGateParamKeys.ATTACK_MS),
            cfg.m_get(SpeechGateParamKeys.RELEASE_MS),
            cfg.m_get(SpeechGateParamKeys.FLOOR_DB),
        )
        return engine.m_configure(cfg) and fade_ok
    except Exception:
        return False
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
        for key in (SpeechGateParamKeys.BACKEND, SpeechGateParamKeys.MODEL_PATH):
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
                return Sgate_Refused(SpeechGateConstants.MSG_STORE_FAILED)
        if is_restored and changes and not engine.m_get_host().m_restore_backend(cfg):
            return Sgate_Refused(SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED)
        return ServiceResult.s_Ok(True, "")
    except Exception as exc:
        return Sgate_Refused(f"{SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED}: {exc}")
    finally:
        pass


def Sgate_Refused(message: str) -> ServiceResult[bool]:
    """A setting that was not taken over, with the reason for the user."""
    try:
        return ServiceResult.s_Err(message, StatusCode.ERROR, False)
    except Exception as exc:
        return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
    finally:
        pass


def Sgate_Sync_Detector(
    engine: SpeechDecisionEngine,
    cfg: SpeechGateParameterConfig,
    stored: dict[str, object],
    wanted: Mapping[str, object],
) -> bool:
    """Take over another node's backend and modelPath when they differ; True when they hold."""
    try:
        detector = (SpeechGateParamKeys.BACKEND, SpeechGateParamKeys.MODEL_PATH)
        if all(wanted.get(key) == stored.get(key) for key in detector):
            return True
        return Sgate_Switch_Detector(engine, cfg, stored, wanted, is_restored=True).m_is_ok()
    except Exception:
        return False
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
