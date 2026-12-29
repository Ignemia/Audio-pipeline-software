"""Typed, validated Speech Gate parameter state (validate-then-commit, presets, macro)."""

from src.common import JsonNumber
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import ModelAssetLocator
from src.dsp_math import DspValueValidator
from src.dsp_nodes.speech_gate.enums import (
    FailPolicy,
    GateOutputMode,
    SpeechGatePresetId,
    VadBackendId,
)
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_preset_catalog import SpeechGatePresetCatalog


class SpeechGateParameterConfig:
    """Owns the typed values behind SpeechGateNode.m_parameters."""

    FLOAT_RANGES: dict[str, tuple[float, float]] = {
        SpeechGateParamKeys.SENSITIVITY: (
            SpeechGateConstants.MIN_SENSITIVITY,
            SpeechGateConstants.MAX_SENSITIVITY,
        ),
        SpeechGateParamKeys.ON_THRESH: (
            SpeechGateConstants.MIN_ON_THRESH,
            SpeechGateConstants.MAX_ON_THRESH,
        ),
        SpeechGateParamKeys.OFF_THRESH: (
            SpeechGateConstants.MIN_OFF_THRESH,
            SpeechGateConstants.MAX_OFF_THRESH,
        ),
        SpeechGateParamKeys.ONSET_MS: (
            SpeechGateConstants.MIN_ONSET_MS,
            SpeechGateConstants.MAX_ONSET_MS,
        ),
        SpeechGateParamKeys.HANGOVER_MS: (
            SpeechGateConstants.MIN_HANGOVER_MS,
            SpeechGateConstants.MAX_HANGOVER_MS,
        ),
        SpeechGateParamKeys.MIN_HOLD_MS: (
            SpeechGateConstants.MIN_HOLD_MS,
            SpeechGateConstants.MAX_HOLD_MS,
        ),
        SpeechGateParamKeys.ATTACK_MS: (
            SpeechGateConstants.MIN_ATTACK_MS,
            SpeechGateConstants.MAX_ATTACK_MS,
        ),
        SpeechGateParamKeys.RELEASE_MS: (
            SpeechGateConstants.MIN_RELEASE_MS,
            SpeechGateConstants.MAX_RELEASE_MS,
        ),
        SpeechGateParamKeys.SMOOTH_MS: (
            SpeechGateConstants.MIN_SMOOTH_MS,
            SpeechGateConstants.MAX_SMOOTH_MS,
        ),
        SpeechGateParamKeys.FLOOR_DB: (
            SpeechGateConstants.MIN_FLOOR_DB,
            SpeechGateConstants.MAX_FLOOR_DB,
        ),
        SpeechGateParamKeys.MIN_LEVEL_DB: (
            SpeechGateConstants.MIN_LEVEL_OFF_DB,
            SpeechGateConstants.MAX_LEVEL_DB,
        ),
    }
    BOOL_KEYS: frozenset[str] = frozenset(
        {SpeechGateParamKeys.SINGING_OPENS_GATE, SpeechGateParamKeys.PTT_RELEASE_ALIGN}
    )

    def __init__(self) -> None:
        """Start from the plan defaults."""
        try:
            self.m_restore_defaults({})
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpeechGateParameterConfig: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Defaults() -> dict[str, object]:
        """Return the default parameter map."""
        try:
            return {
                SpeechGateParamKeys.PRESET: SpeechGatePresetId.CONVERSATION.value,
                SpeechGateParamKeys.SENSITIVITY: SpeechGateConstants.DEFAULT_SENSITIVITY,
                SpeechGateParamKeys.GATE_MODE: GateOutputMode.GATE.value,
                SpeechGateParamKeys.FAIL_POLICY: FailPolicy.FAIL_OPEN.value,
                SpeechGateParamKeys.BACKEND: VadBackendId.SILERO_ONNX.value,
                SpeechGateParamKeys.ON_THRESH: SpeechGateConstants.DEFAULT_ON_THRESH,
                SpeechGateParamKeys.OFF_THRESH: SpeechGateConstants.DEFAULT_OFF_THRESH,
                SpeechGateParamKeys.ONSET_MS: SpeechGateConstants.DEFAULT_ONSET_MS,
                SpeechGateParamKeys.HANGOVER_MS: SpeechGateConstants.DEFAULT_HANGOVER_MS,
                SpeechGateParamKeys.MIN_HOLD_MS: SpeechGateConstants.DEFAULT_HOLD_MS,
                SpeechGateParamKeys.SINGING_OPENS_GATE: (
                    SpeechGateConstants.DEFAULT_SINGING_OPENS_GATE
                ),
                SpeechGateParamKeys.PTT_RELEASE_ALIGN: (
                    SpeechGateConstants.DEFAULT_PTT_RELEASE_ALIGN
                ),
                SpeechGateParamKeys.LOOKAHEAD_MS: SpeechGateConstants.DEFAULT_LOOKAHEAD_MS,
                SpeechGateParamKeys.ATTACK_MS: SpeechGateConstants.DEFAULT_ATTACK_MS,
                SpeechGateParamKeys.RELEASE_MS: SpeechGateConstants.DEFAULT_RELEASE_MS,
                SpeechGateParamKeys.SMOOTH_MS: SpeechGateConstants.DEFAULT_SMOOTH_MS,
                SpeechGateParamKeys.FLOOR_DB: SpeechGateConstants.DEFAULT_FLOOR_DB,
                SpeechGateParamKeys.MIN_LEVEL_DB: SpeechGateConstants.DEFAULT_MIN_LEVEL_DB,
                SpeechGateParamKeys.MODEL_PATH: SpeechGateConstants.DEFAULT_MODEL_PATH,
            }
        except Exception:
            return {}
        finally:
            pass

    def m_restore_defaults(self, params: dict[str, object]) -> bool:
        """Reset typed values and write the default map into params."""
        try:
            defaults = SpeechGateParameterConfig.s_Defaults()
            self.m_gate_mode = GateOutputMode.GATE
            self.m_fail_policy = FailPolicy.FAIL_OPEN
            self.m_backend = VadBackendId.SILERO_ONNX
            self.m_values = {
                key: SpeechGateParameterConfig.c_ToFloat(defaults[key]) for key in self.FLOAT_RANGES
            }
            self.m_off_raw = SpeechGateConstants.DEFAULT_OFF_THRESH
            self.m_singing_opens_gate = SpeechGateConstants.DEFAULT_SINGING_OPENS_GATE
            self.m_ptt_release_align = SpeechGateConstants.DEFAULT_PTT_RELEASE_ALIGN
            self.m_lookahead_ms = SpeechGateConstants.DEFAULT_LOOKAHEAD_MS
            self.m_model_path = SpeechGateConstants.DEFAULT_MODEL_PATH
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
                lowest, highest = self.FLOAT_RANGES[key]
                message = SpeechGateConstants.MSG_INVALID_FLOAT
                res = DspValueValidator.s_ParseFiniteFloat(value, lowest, highest, message)
                return SpeechGateParameterConfig.c_Wrap(res, key)
            if key in self.BOOL_KEYS:
                res_b = DspValueValidator.s_ParseBool(value, SpeechGateConstants.MSG_INVALID_BOOL)
                return SpeechGateParameterConfig.c_Wrap(res_b, key)
            if key == SpeechGateParamKeys.LOOKAHEAD_MS:
                return SpeechGateParameterConfig.c_ParseLookahead(value)
            if key == SpeechGateParamKeys.MODEL_PATH:
                if not isinstance(value, str):
                    message = SpeechGateConstants.MSG_INVALID_PATH
                    return ServiceResult.s_Err(message, StatusCode.INVALID_PARAMETER)
                path = value.strip()
                if path and not ModelAssetLocator.s_InModelDir(path):
                    message = SpeechGateConstants.MSG_PATH_OUTSIDE
                    return ServiceResult.s_Err(message, StatusCode.INVALID_PARAMETER)
                return ServiceResult.s_Ok(path)
            parsers = {
                SpeechGateParamKeys.PRESET: SpeechGatePresetId.s_TryFromStr,
                SpeechGateParamKeys.GATE_MODE: GateOutputMode.s_TryFromStr,
                SpeechGateParamKeys.FAIL_POLICY: FailPolicy.s_TryFromStr,
                SpeechGateParamKeys.BACKEND: VadBackendId.s_TryFromStr,
            }
            if key in parsers:
                member = parsers[key](value)
                if member is None:
                    return ServiceResult.s_Err(
                        f"{SpeechGateConstants.MSG_INVALID_CHOICE}: {key}={value!r}",
                        StatusCode.INVALID_PARAMETER,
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
            return JsonNumber.s_Float(value) or 0.0
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def c_ParseLookahead(value: object) -> ServiceResult[object]:
        """Accept an integral number of ms in [MIN_LOOKAHEAD_MS, MAX_LOOKAHEAD_MS]."""
        try:
            milliseconds = JsonNumber.s_Float(value)
            if (
                milliseconds is None
                or not milliseconds.is_integer()
                or milliseconds < SpeechGateConstants.MIN_LOOKAHEAD_MS
                or milliseconds > SpeechGateConstants.MAX_LOOKAHEAD_MS
            ):
                message = SpeechGateConstants.MSG_INVALID_LOOKAHEAD
                return ServiceResult.s_Err(message, StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(int(milliseconds))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_commit(self, key: str, value: object, params: dict[str, object]) -> bool:
        """Store an already-validated value, expanding presets and the sensitivity macro."""
        try:
            if key == SpeechGateParamKeys.PRESET:
                return self.__m_apply_preset(str(value), params)
            if key in SpeechGatePresetCatalog.s_OwnedKeys():
                if params.get(key) == value:
                    return True
                params[SpeechGateParamKeys.PRESET] = SpeechGatePresetId.CUSTOM.value
            if key == SpeechGateParamKeys.SENSITIVITY:
                return self.m_apply_sensitivity(SpeechGateParameterConfig.c_ToFloat(value), params)
            if key == SpeechGateParamKeys.OFF_THRESH:
                self.m_off_raw = SpeechGateParameterConfig.c_ToFloat(value)
                return self.__m_refresh_off(params)
            if key in self.FLOAT_RANGES:
                self.m_values[key] = SpeechGateParameterConfig.c_ToFloat(value)
                params[key] = value
                is_on_threshold = key == SpeechGateParamKeys.ON_THRESH
                return self.__m_refresh_off(params) if is_on_threshold else True
            return self.__m_commit_choice(key, value, params)
        except Exception:
            return False
        finally:
            pass

    def __m_commit_choice(self, key: str, value: object, params: dict[str, object]) -> bool:
        """Store a bool / enum / lookahead / path value."""
        try:
            params[key] = value
            if key == SpeechGateParamKeys.SINGING_OPENS_GATE:
                self.m_singing_opens_gate = bool(value)
            elif key == SpeechGateParamKeys.PTT_RELEASE_ALIGN:
                self.m_ptt_release_align = bool(value)
            elif key == SpeechGateParamKeys.LOOKAHEAD_MS:
                self.m_lookahead_ms = int(SpeechGateParameterConfig.c_ToFloat(value))
            elif key == SpeechGateParamKeys.MODEL_PATH:
                self.m_model_path = str(value)
            elif key == SpeechGateParamKeys.GATE_MODE:
                self.m_gate_mode = GateOutputMode(value)
            elif key == SpeechGateParamKeys.FAIL_POLICY:
                self.m_fail_policy = FailPolicy(value)
            elif key == SpeechGateParamKeys.BACKEND:
                self.m_backend = VadBackendId(value)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_apply_preset(self, preset: str, params: dict[str, object]) -> bool:
        """Load the preset's owned keys (custom keeps current values)."""
        try:
            params[SpeechGateParamKeys.PRESET] = preset
            values = SpeechGatePresetCatalog.s_GetPreset(preset)
            if values is None:
                return True
            for key, value in values.items():
                if key == SpeechGateParamKeys.LOOKAHEAD_MS:
                    self.m_lookahead_ms = int(SpeechGateParameterConfig.c_ToFloat(value))
                    params[key] = self.m_lookahead_ms
                elif key == SpeechGateParamKeys.OFF_THRESH:
                    self.m_off_raw = SpeechGateParameterConfig.c_ToFloat(value)
                else:
                    self.m_values[key] = SpeechGateParameterConfig.c_ToFloat(value)
                    params[key] = value
            return self.__m_refresh_off(params)
        except Exception:
            return False
        finally:
            pass

    def m_apply_sensitivity(self, sens: float, params: dict[str, object]) -> bool:
        """theta_on = 0.80 - 0.60 s/100; theta_off = max(0.01, theta_on - 0.15)."""
        try:
            limits = SpeechGateConstants
            share = sens / limits.MAX_SENSITIVITY
            on_threshold = limits.SENS_ON_AT_ZERO - limits.SENS_ON_SPAN * share
            on_threshold = min(limits.MAX_ON_THRESH, max(limits.MIN_ON_THRESH, on_threshold))
            on_threshold = round(on_threshold, limits.THRESHOLD_DECIMALS)
            self.m_values[SpeechGateParamKeys.SENSITIVITY] = sens
            self.m_values[SpeechGateParamKeys.ON_THRESH] = on_threshold
            off_threshold = max(limits.OFF_THRESH_FLOOR, on_threshold - limits.SENS_OFF_GAP)
            self.m_off_raw = round(off_threshold, limits.THRESHOLD_DECIMALS)
            params[SpeechGateParamKeys.SENSITIVITY] = sens
            params[SpeechGateParamKeys.ON_THRESH] = on_threshold
            return self.__m_refresh_off(params)
        except Exception:
            return False
        finally:
            pass

    def __m_refresh_off(self, params: dict[str, object]) -> bool:
        """Effective off = clamp(raw off, 0.01, on - 0.05) so on/off never collapse."""
        try:
            on_threshold = self.m_values[SpeechGateParamKeys.ON_THRESH]
            limits = SpeechGateConstants
            highest = max(limits.OFF_THRESH_FLOOR, on_threshold - limits.THRESH_GAP_MIN)
            effective = min(highest, max(limits.OFF_THRESH_FLOOR, self.m_off_raw))
            effective = round(effective, limits.THRESHOLD_DECIMALS)
            self.m_values[SpeechGateParamKeys.OFF_THRESH] = effective
            params[SpeechGateParamKeys.OFF_THRESH] = effective
            return True
        except Exception:
            return False
        finally:
            pass
