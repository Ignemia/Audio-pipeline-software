"""Typed, validated Speech Gate parameters: the shared ones plus detector and singing."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspValueValidator
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.voice_gate_common.voice_gate_parameter_config import VoiceGateParameterConfig


class SpeechGateParameterConfig(VoiceGateParameterConfig):
    """Owns the typed values behind SpeechGateNode.m_parameters."""

    def __init__(self) -> None:
        """Start from the plan defaults."""
        try:
            self.m_backend: VadBackendId = VadBackendId.SILERO_ONNX
            self.m_singing_opens_gate: bool = C.DEFAULT_SINGING_OPENS_GATE
            self.m_model_path: str = C.DEFAULT_MODEL_PATH
            super().__init__()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpeechGateParameterConfig: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Defaults() -> dict[str, object]:
        """Return the default parameter map (plan section 4 table)."""
        try:
            return {
                **VoiceGateParameterConfig.s_Defaults(),
                P.BACKEND: VadBackendId.SILERO_ONNX.value,
                P.SINGING_OPENS_GATE: C.DEFAULT_SINGING_OPENS_GATE,
                P.MODEL_PATH: C.DEFAULT_MODEL_PATH,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_restore_defaults(self, params: dict[str, object]) -> bool:
        """Reset typed values and write the default map into params."""
        try:
            self.m_backend = VadBackendId.SILERO_ONNX
            self.m_singing_opens_gate = C.DEFAULT_SINGING_OPENS_GATE
            self.m_model_path = C.DEFAULT_MODEL_PATH
            return super().m_restore_defaults(params)
        except Exception:
            return False
        finally:
            pass

    def m_validate_extra(self, key: str, value: object) -> ServiceResult[object]:
        """Check the detector, its model path and the singing switch."""
        try:
            if key == P.SINGING_OPENS_GATE:
                parsed = DspValueValidator.s_ParseBool(value, C.MSG_INVALID_BOOL)
                return VoiceGateParameterConfig.c_Wrap(parsed, key)
            if key == P.MODEL_PATH:
                if not isinstance(value, str):
                    return ServiceResult.s_Err(C.MSG_INVALID_PATH, StatusCode.INVALID_PARAMETER)
                return ServiceResult.s_Ok(value.strip())
            if key == P.BACKEND:
                backend = VadBackendId.try_from_str(value)
                if backend is None:
                    return ServiceResult.s_Err(
                        f"{C.MSG_INVALID_CHOICE}: {key}={value!r}", StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(backend.value)
            return super().m_validate_extra(key, value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_commit_choice(self, key: str, value: object, params: dict[str, object]) -> bool:
        """Store the Speech Gate's own values, then let the shared part store the rest."""
        try:
            if key == P.SINGING_OPENS_GATE:
                self.m_singing_opens_gate = bool(value)
            elif key == P.MODEL_PATH:
                self.m_model_path = str(value)
            elif key == P.BACKEND:
                self.m_backend = VadBackendId(value)
            return super().m_commit_choice(key, value, params)
        except Exception:
            return False
        finally:
            pass
