"""Typed, validated Speech Gate parameter state (validate-then-commit, presets, macro)."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspValueValidator
from src.dsp_nodes.speech_gate.enums import (
    FailPolicy,
    GateOutputMode,
    SpeechGatePresetId,
    VadBackendId,
)
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P
from src.dsp_nodes.speech_gate.speech_gate_preset_catalog import SpeechGatePresetCatalog


class SpeechGateParameterConfig:
    """Owns the typed values behind SpeechGateNode.m_parameters."""

    FLOAT_RANGES: dict[str, tuple[float, float]] = {
        P.SENSITIVITY: (C.MIN_SENSITIVITY, C.MAX_SENSITIVITY),
        P.ON_THRESH: (C.MIN_ON_THRESH, C.MAX_ON_THRESH),
        P.OFF_THRESH: (C.MIN_OFF_THRESH, C.MAX_OFF_THRESH),
        P.ONSET_MS: (C.MIN_ONSET_MS, C.MAX_ONSET_MS),
        P.HANGOVER_MS: (C.MIN_HANGOVER_MS, C.MAX_HANGOVER_MS),
        P.MIN_HOLD_MS: (C.MIN_HOLD_MS, C.MAX_HOLD_MS),
        P.ATTACK_MS: (C.MIN_ATTACK_MS, C.MAX_ATTACK_MS),
        P.RELEASE_MS: (C.MIN_RELEASE_MS, C.MAX_RELEASE_MS),
        P.SMOOTH_MS: (C.MIN_SMOOTH_MS, C.MAX_SMOOTH_MS),
        P.FLOOR_DB: (C.MIN_FLOOR_DB, C.MAX_FLOOR_DB),
        P.MIN_LEVEL_DB: (C.MIN_LEVEL_OFF_DB, C.MAX_LEVEL_DB),
    }
    BOOL_KEYS: frozenset[str] = frozenset({P.SINGING_OPENS_GATE, P.PTT_RELEASE_ALIGN})

    def __init__(self) -> None:
        """Start from the plan defaults."""
        try:
            self.m_preset: SpeechGatePresetId = SpeechGatePresetId.CONVERSATION
            self.m_gate_mode: GateOutputMode = GateOutputMode.GATE
            self.m_fail_policy: FailPolicy = FailPolicy.FAIL_OPEN
            self.m_backend: VadBackendId = VadBackendId.SILERO_ONNX
            self.m_values: dict[str, float] = {}
            self.m_off_raw: float = C.DEFAULT_OFF_THRESH
            self.m_singing_opens_gate: bool = C.DEFAULT_SINGING_OPENS_GATE
            self.m_ptt_release_align: bool = C.DEFAULT_PTT_RELEASE_ALIGN
            self.m_lookahead_ms: int = C.DEFAULT_LOOKAHEAD_MS
            self.m_model_path: str = C.DEFAULT_MODEL_PATH
            self.m_restore_defaults({})
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpeechGateParameterConfig: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Defaults() -> dict[str, object]:
        """Return the default parameter map (plan section 4 table)."""
        try:
            return {
                P.PRESET: SpeechGatePresetId.CONVERSATION.value,
                P.SENSITIVITY: C.DEFAULT_SENSITIVITY,
                P.GATE_MODE: GateOutputMode.GATE.value,
                P.FAIL_POLICY: FailPolicy.FAIL_OPEN.value,
                P.BACKEND: VadBackendId.SILERO_ONNX.value,
                P.ON_THRESH: C.DEFAULT_ON_THRESH,
                P.OFF_THRESH: C.DEFAULT_OFF_THRESH,
                P.ONSET_MS: C.DEFAULT_ONSET_MS,
                P.HANGOVER_MS: C.DEFAULT_HANGOVER_MS,
                P.MIN_HOLD_MS: C.DEFAULT_HOLD_MS,
                P.SINGING_OPENS_GATE: C.DEFAULT_SINGING_OPENS_GATE,
                P.PTT_RELEASE_ALIGN: C.DEFAULT_PTT_RELEASE_ALIGN,
                P.LOOKAHEAD_MS: C.DEFAULT_LOOKAHEAD_MS,
                P.ATTACK_MS: C.DEFAULT_ATTACK_MS,
                P.RELEASE_MS: C.DEFAULT_RELEASE_MS,
                P.SMOOTH_MS: C.DEFAULT_SMOOTH_MS,
                P.FLOOR_DB: C.DEFAULT_FLOOR_DB,
                P.MIN_LEVEL_DB: C.DEFAULT_MIN_LEVEL_DB,
                P.MODEL_PATH: C.DEFAULT_MODEL_PATH,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_restore_defaults(self, params: dict[str, object]) -> bool:
        """Reset typed values and write the default map into params."""
        try:
            defaults = SpeechGateParameterConfig.s_Defaults()
            self.m_preset = SpeechGatePresetId.CONVERSATION
            self.m_gate_mode = GateOutputMode.GATE
            self.m_fail_policy = FailPolicy.FAIL_OPEN
            self.m_backend = VadBackendId.SILERO_ONNX
            self.m_values = {
                k: SpeechGateParameterConfig.c_ToFloat(defaults[k]) for k in self.FLOAT_RANGES
            }
            self.m_off_raw = C.DEFAULT_OFF_THRESH
            self.m_singing_opens_gate = C.DEFAULT_SINGING_OPENS_GATE
            self.m_ptt_release_align = C.DEFAULT_PTT_RELEASE_ALIGN
            self.m_lookahead_ms = C.DEFAULT_LOOKAHEAD_MS
            self.m_model_path = C.DEFAULT_MODEL_PATH
            params.update(defaults)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get(self, key: str) -> float:
        """Return a float-valued parameter (thresholds, times, floor)."""
        try:
            return self.m_values[key]
        except Exception:
            return 0.0
        finally:
            pass

    def m_validate(self, key: str, value: object) -> ServiceResult[object]:
        """Side-effect-free parse; returns the normalized value or INVALID_PARAMETER."""
        try:
            if key in self.FLOAT_RANGES:
                lo, hi = self.FLOAT_RANGES[key]
                res = DspValueValidator.s_ParseFiniteFloat(value, lo, hi, C.MSG_INVALID_FLOAT)
                return SpeechGateParameterConfig.c_Wrap(res, key)
            if key in self.BOOL_KEYS:
                res_b = DspValueValidator.s_ParseBool(value, C.MSG_INVALID_BOOL)
                return SpeechGateParameterConfig.c_Wrap(res_b, key)
            if key == P.LOOKAHEAD_MS:
                return SpeechGateParameterConfig.c_ParseLookahead(value)
            if key == P.MODEL_PATH:
                if not isinstance(value, str):
                    return ServiceResult.s_Err(C.MSG_INVALID_PATH, StatusCode.INVALID_PARAMETER)
                return ServiceResult.s_Ok(value.strip())
            parsers = {
                P.PRESET: SpeechGatePresetId.try_from_str,
                P.GATE_MODE: GateOutputMode.try_from_str,
                P.FAIL_POLICY: FailPolicy.try_from_str,
                P.BACKEND: VadBackendId.try_from_str,
            }
            if key in parsers:
                member = parsers[key](value)
                if member is None:
                    return ServiceResult.s_Err(
                        f"{C.MSG_INVALID_CHOICE}: {key}={value!r}", StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(member.value)
            return ServiceResult.s_Ok(value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Wrap(res: ServiceResult, key: str) -> ServiceResult[object]:
        """Prefix a parse error with the offending key."""
        try:
            if res.m_is_err():
                return ServiceResult.s_Err(f"{res.m_get_message()}: {key}", res.m_get_code())
            return ServiceResult.s_Ok(res.m_get_data())
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_ToFloat(value: object) -> float:
        """Convert an already-validated numeric value to float (0.0 otherwise)."""
        try:
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
            return 0.0
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def c_ParseLookahead(value: object) -> ServiceResult[object]:
        """Accept an integral number of ms in [MIN_LOOKAHEAD_MS, MAX_LOOKAHEAD_MS]."""
        try:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return ServiceResult.s_Err(C.MSG_INVALID_LOOKAHEAD, StatusCode.INVALID_PARAMETER)
            ms = float(value)
            if not ms.is_integer() or not C.MIN_LOOKAHEAD_MS <= ms <= C.MAX_LOOKAHEAD_MS:
                return ServiceResult.s_Err(C.MSG_INVALID_LOOKAHEAD, StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(int(value))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_commit(self, key: str, value: object, params: dict[str, object]) -> bool:
        """Store an already-validated value, expanding presets and the sensitivity macro."""
        try:
            if key == P.PRESET:
                return self.m_apply_preset(str(value), params)
            if key in SpeechGatePresetCatalog.s_OwnedKeys():
                if params.get(key) == value:
                    return True
                self.m_preset = SpeechGatePresetId.CUSTOM
                params[P.PRESET] = SpeechGatePresetId.CUSTOM.value
            if key == P.SENSITIVITY:
                return self.m_apply_sensitivity(SpeechGateParameterConfig.c_ToFloat(value), params)
            if key == P.OFF_THRESH:
                self.m_off_raw = SpeechGateParameterConfig.c_ToFloat(value)
                return self.m_refresh_off(params)
            if key in self.FLOAT_RANGES:
                self.m_values[key] = SpeechGateParameterConfig.c_ToFloat(value)
                params[key] = value
                return self.m_refresh_off(params) if key == P.ON_THRESH else True
            return self.m_commit_choice(key, value, params)
        except Exception:
            return False
        finally:
            pass

    def m_commit_choice(self, key: str, value: object, params: dict[str, object]) -> bool:
        """Store a bool / enum / lookahead / path value."""
        try:
            params[key] = value
            if key == P.SINGING_OPENS_GATE:
                self.m_singing_opens_gate = bool(value)
            elif key == P.PTT_RELEASE_ALIGN:
                self.m_ptt_release_align = bool(value)
            elif key == P.LOOKAHEAD_MS:
                self.m_lookahead_ms = int(SpeechGateParameterConfig.c_ToFloat(value))
            elif key == P.MODEL_PATH:
                self.m_model_path = str(value)
            elif key == P.GATE_MODE:
                self.m_gate_mode = GateOutputMode(value)
            elif key == P.FAIL_POLICY:
                self.m_fail_policy = FailPolicy(value)
            elif key == P.BACKEND:
                self.m_backend = VadBackendId(value)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_apply_preset(self, preset: str, params: dict[str, object]) -> bool:
        """Load the preset's owned keys (custom keeps current values)."""
        try:
            self.m_preset = SpeechGatePresetId(preset)
            params[P.PRESET] = preset
            values = SpeechGatePresetCatalog.s_Get(preset)
            if values is None:
                return True
            for key, val in values.items():
                if key == P.LOOKAHEAD_MS:
                    self.m_lookahead_ms = int(SpeechGateParameterConfig.c_ToFloat(val))
                    params[key] = self.m_lookahead_ms
                elif key == P.OFF_THRESH:
                    self.m_off_raw = SpeechGateParameterConfig.c_ToFloat(val)
                else:
                    self.m_values[key] = SpeechGateParameterConfig.c_ToFloat(val)
                    params[key] = val
            return self.m_refresh_off(params)
        except Exception:
            return False
        finally:
            pass

    def m_apply_sensitivity(self, sens: float, params: dict[str, object]) -> bool:
        """theta_on = 0.80 - 0.60 s/100; theta_off = max(0.01, theta_on - 0.15) (C-R1)."""
        try:
            on = C.SENS_ON_AT_ZERO - C.SENS_ON_SPAN * sens / C.MAX_SENSITIVITY
            on = round(min(C.MAX_ON_THRESH, max(C.MIN_ON_THRESH, on)), 6)
            self.m_values[P.SENSITIVITY] = sens
            self.m_values[P.ON_THRESH] = on
            self.m_off_raw = round(max(C.OFF_THRESH_FLOOR, on - C.SENS_OFF_GAP), 6)
            params[P.SENSITIVITY] = sens
            params[P.ON_THRESH] = on
            return self.m_refresh_off(params)
        except Exception:
            return False
        finally:
            pass

    def m_refresh_off(self, params: dict[str, object]) -> bool:
        """Effective off = clamp(raw off, 0.01, on - 0.05) so on/off never collapse."""
        try:
            on = self.m_values[P.ON_THRESH]
            hi = max(C.OFF_THRESH_FLOOR, on - C.THRESH_GAP_MIN)
            eff = round(min(hi, max(C.OFF_THRESH_FLOOR, self.m_off_raw)), 6)
            self.m_values[P.OFF_THRESH] = eff
            params[P.OFF_THRESH] = eff
            return True
        except Exception:
            return False
        finally:
            pass
