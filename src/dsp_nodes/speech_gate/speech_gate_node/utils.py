"""Detector switch and gate rules of SpeechGateNode."""

from collections.abc import Mapping

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig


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
