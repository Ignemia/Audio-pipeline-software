"""Validation and storage of the echo and dereverb parameters."""

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import Any, ClassVar

from src.dsp_core import FloatParamSpec, NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import DspConstants, DspUnitConverter, DspValueValidator
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_param_keys import AecParamKeys
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.enums import AecDelayMode


class AecParameterConfig:
    """Checks parameter values and keeps the accepted ones as one AecSettings."""

    # Range, refusal message and AecSettings field of every number.
    NUMBERS: ClassVar[Mapping[str, FloatParamSpec]] = MappingProxyType(
        {
            AecParamKeys.AEC_STRENGTH: FloatParamSpec(
                AecConstants.MIN_AEC_STRENGTH,
                AecConstants.MAX_AEC_STRENGTH,
                AecConstants.MSG_INVALID_STRENGTH,
                "m_aec_strength",
            ),
            AecParamKeys.TAIL_MS: FloatParamSpec(
                AecConstants.MIN_TAIL_MS,
                AecConstants.MAX_TAIL_MS,
                AecConstants.MSG_INVALID_TAIL,
                "m_tail_ms",
            ),
            AecParamKeys.MANUAL_DELAY_MS: FloatParamSpec(
                AecConstants.MIN_DELAY_MS,
                AecConstants.MAX_DELAY_MS,
                AecConstants.MSG_INVALID_DELAY_MS,
                "m_manual_delay_ms",
            ),
            AecParamKeys.STEP_SIZE: FloatParamSpec(
                AecConstants.MIN_STEP_SIZE,
                AecConstants.MAX_STEP_SIZE,
                AecConstants.MSG_INVALID_STEP,
                "m_step_size",
            ),
            AecParamKeys.DTD_SENSITIVITY: FloatParamSpec(
                AecConstants.MIN_DTD_SENS,
                AecConstants.MAX_DTD_SENS,
                AecConstants.MSG_INVALID_DTD,
                "m_dtd_sensitivity",
            ),
            AecParamKeys.RES_DEPTH_DB: FloatParamSpec(
                AecConstants.MIN_RES_DEPTH_DB,
                AecConstants.MAX_RES_DEPTH_DB,
                AecConstants.MSG_INVALID_RES,
                "m_res_depth_db",
            ),
            AecParamKeys.GAIN_FLOOR_DB: FloatParamSpec(
                AecConstants.MIN_GAIN_FLOOR_DB,
                AecConstants.MAX_GAIN_FLOOR_DB,
                AecConstants.MSG_INVALID_FLOOR,
                "m_gain_floor_db",
            ),
            AecParamKeys.DEREVERB_STRENGTH: FloatParamSpec(
                AecConstants.MIN_DEREVERB_STRENGTH,
                AecConstants.MAX_DEREVERB_STRENGTH,
                AecConstants.MSG_INVALID_DEREVERB_STRENGTH,
                "m_dereverb_strength",
            ),
            AecParamKeys.ROOM_RT60_MS: FloatParamSpec(
                AecConstants.MIN_RT60_MS,
                AecConstants.MAX_RT60_MS,
                AecConstants.MSG_INVALID_RT60,
                "m_room_rt60_ms",
            ),
            AecParamKeys.EARLY_REFLECT_MS: FloatParamSpec(
                AecConstants.MIN_EARLY_REFLECT_MS,
                AecConstants.MAX_EARLY_REFLECT_MS,
                AecConstants.MSG_INVALID_EARLY,
                "m_early_reflect_ms",
            ),
        }
    )
    SWITCHES: ClassVar[Mapping[str, str]] = MappingProxyType(
        {
            AecParamKeys.CANCEL_SPEAKER_LOOP: "m_cancel_speaker_loop",
            AecParamKeys.DEREVERB_ENABLED: "m_dereverb_enabled",
            AecParamKeys.DIVERGENCE_GUARD: "m_divergence_guard",
        }
    )

    def __init__(self) -> None:
        """Start at the factory defaults."""
        try:
            self.__m_settings: AecSettings = AecSettings()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AecParameterConfig: {exc}") from exc
        finally:
            pass

    def m_get_settings(self) -> AecSettings:
        """Return the values in use."""
        try:
            return self.__m_settings
        except Exception as exc:
            raise RuntimeError(f"Echo canceller settings are missing: {exc}") from exc
        finally:
            pass

    def m_restore(self, settings: AecSettings) -> bool:
        """Put back values that m_get_settings returned before a change was refused."""
        try:
            self.__m_settings = settings
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset_defaults(self) -> bool:
        """Go back to the factory defaults."""
        try:
            self.__m_settings = AecSettings()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_parse(self, key: str, value: object) -> ServiceResult[object]:
        """Return the value as it is stored, or why it is refused; unknown keys pass."""
        try:
            spec = self.NUMBERS.get(key)
            if spec is not None:
                number = DspValueValidator.s_ParseFiniteFloat(
                    value, spec.m_minimum, spec.m_maximum, spec.m_message
                )
                if number.m_is_err():
                    return number.m_as_error()
                return ServiceResult.s_Ok(number.m_get_data())
            if key in self.SWITCHES:
                switch = DspValueValidator.s_ParseBool(value, AecConstants.MSG_INVALID_BOOL)
                if switch.m_is_err():
                    return switch.m_as_error()
                return ServiceResult.s_Ok(switch.m_get_data())
            if key == AecParamKeys.REF_DEVICE:
                if not isinstance(value, str):
                    return ServiceResult.s_Err(
                        AecConstants.MSG_INVALID_REF_DEVICE, code=StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(value.strip() or AecConstants.DEFAULT_REF_DEVICE)
            if key == AecParamKeys.DELAY_MODE:
                mode = AecDelayMode.s_TryFromStr(value)
                if mode is None:
                    return ServiceResult.s_Err(
                        AecConstants.MSG_INVALID_DELAY_MODE, code=StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(mode.value)
            return ServiceResult.s_Ok(value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed validating AEC parameter: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_store(
        self, key: str, canonical: object, config_mode: NodeConfigMode
    ) -> dict[str, object]:
        """Store a parsed value; return every parameter it changed, none for an unknown key.

        In Basic mode the strength takes the values derived from it along.
        """
        try:
            changes: dict[str, Any]
            spec = self.NUMBERS.get(key)
            if spec is not None:
                changes = {spec.m_field: canonical}
            elif key in self.SWITCHES:
                changes = {self.SWITCHES[key]: canonical}
            elif key == AecParamKeys.REF_DEVICE:
                changes = {"m_ref_device": canonical}
            elif key == AecParamKeys.DELAY_MODE:
                changes = {"m_delay_mode": AecDelayMode(canonical)}
            else:
                return {}
            self.__m_settings = replace(self.__m_settings, **changes)
            stored = {key: canonical}
            if key == AecParamKeys.AEC_STRENGTH and config_mode == NodeConfigMode.BASIC:
                stored.update(self.m_derive_basic())
            return stored
        except Exception as exc:
            raise RuntimeError(f"AecParameterConfig could not store {key}: {exc}") from exc
        finally:
            pass

    def m_derive_basic(self) -> dict[str, object]:
        """Set step size, suppression depth and double-talk sensitivity from the strength.

        Return them under their keys. At 0 % the sensitivity stays as it is.
        """
        try:
            strength = self.__m_settings.m_aec_strength
            if strength <= DspConstants.ZERO:
                step_size = AecConstants.MIN_STEP_SIZE
                self.__m_settings = replace(
                    self.__m_settings, m_step_size=step_size, m_res_depth_db=DspConstants.ZERO
                )
                return {
                    AecParamKeys.STEP_SIZE: step_size,
                    AecParamKeys.RES_DEPTH_DB: DspConstants.ZERO,
                }
            share = strength / AecConstants.PERCENT_DIVISOR
            step_size = DspUnitConverter.s_Clamp(
                round(
                    AecConstants.BASIC_MIN_STEP_SIZE + AecConstants.BASIC_SPAN_STEP_SIZE * share,
                    AecConstants.STEP_SIZE_DECIMALS,
                ),
                AecConstants.MIN_STEP_SIZE,
                AecConstants.MAX_STEP_SIZE,
            )
            depth_db = round(
                AecConstants.BASIC_MAX_RES_DEPTH_DB * share, AecConstants.GAIN_DECIMALS
            )
            sensitivity = round(
                AecConstants.BASIC_MIN_DTD_SENS + AecConstants.BASIC_SPAN_DTD_SENS * share,
                AecConstants.MACRO_DECIMALS,
            )
            self.__m_settings = replace(
                self.__m_settings,
                m_step_size=step_size,
                m_res_depth_db=depth_db,
                m_dtd_sensitivity=sensitivity,
            )
            return {
                AecParamKeys.STEP_SIZE: step_size,
                AecParamKeys.RES_DEPTH_DB: depth_db,
                AecParamKeys.DTD_SENSITIVITY: sensitivity,
            }
        except Exception as exc:
            raise RuntimeError(f"Basic strength could not be applied: {exc}") from exc
        finally:
            pass

    def m_snapshot_params(self) -> dict[str, object]:
        """Return all values under their parameter keys."""
        try:
            settings = self.__m_settings
            params: dict[str, object] = {
                key: getattr(settings, spec.m_field) for key, spec in self.NUMBERS.items()
            }
            params.update({key: getattr(settings, name) for key, name in self.SWITCHES.items()})
            params[AecParamKeys.REF_DEVICE] = settings.m_ref_device
            params[AecParamKeys.DELAY_MODE] = settings.m_delay_mode.value
            return params
        except Exception as exc:
            raise RuntimeError(f"Echo canceller snapshot failed: {exc}") from exc
        finally:
            pass
