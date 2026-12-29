"""Settings and gate rules of SpeechGateNode."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import FailPolicy, GateOutputMode
from src.dsp_nodes.speech_gate.gate_output_stage import GateOutputStage
from src.dsp_nodes.speech_gate.speech_decision_engine import SpeechDecisionEngine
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


def Sgate_Refused(message: str) -> ServiceResult[bool]:
    """A setting that was not taken over, with the reason for the user."""
    try:
        return ServiceResult.s_Err(message, StatusCode.ERROR, False)
    except Exception as exc:
        return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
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
