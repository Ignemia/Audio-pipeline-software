"""Validation and storage of the Noise Gate parameters."""

from collections.abc import Mapping
from dataclasses import replace
from types import MappingProxyType
from typing import Any, ClassVar

from src.dsp_core import FloatParamSpec, NodeConfigMode, ServiceResult, StatusCode
from src.dsp_math import DspValueValidator, LevelDetectMode
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_settings import GateSettings


class GateParameterConfig:
    """Checks parameter values and keeps the accepted ones as one GateSettings."""

    # Range, refusal message and GateSettings field of every number.
    NUMBERS: ClassVar[Mapping[str, FloatParamSpec]] = MappingProxyType(
        {
            GateParamKeys.THRESH: FloatParamSpec(
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_THRESH,
                "m_thresh_db",
            ),
            GateParamKeys.CLOSE_THRESH: FloatParamSpec(
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_CLOSE_THRESH,
                "m_close_thresh_db",
            ),
            GateParamKeys.ATTACK: FloatParamSpec(
                GateConstants.MIN_ATTACK_MS,
                GateConstants.MAX_ATTACK_MS,
                GateConstants.MSG_INVALID_ATTACK,
                "m_attack_ms",
            ),
            GateParamKeys.HOLD: FloatParamSpec(
                GateConstants.MIN_HOLD_MS,
                GateConstants.MAX_HOLD_MS,
                GateConstants.MSG_INVALID_HOLD,
                "m_hold_ms",
            ),
            GateParamKeys.RELEASE: FloatParamSpec(
                GateConstants.MIN_RELEASE_MS,
                GateConstants.MAX_RELEASE_MS,
                GateConstants.MSG_INVALID_RELEASE,
                "m_release_ms",
            ),
            GateParamKeys.FLOOR: FloatParamSpec(
                GateConstants.MIN_FLOOR_DB,
                GateConstants.MAX_FLOOR_DB,
                GateConstants.MSG_INVALID_FLOOR,
                "m_floor_db",
            ),
            GateParamKeys.SIDECHAIN_HPF_HZ: FloatParamSpec(
                GateConstants.MIN_SIDECHAIN_HPF_HZ,
                GateConstants.MAX_SIDECHAIN_HPF_HZ,
                GateConstants.MSG_INVALID_SC_HPF,
                "m_sidechain_hpf_hz",
            ),
            GateParamKeys.SIDECHAIN_LPF_HZ: FloatParamSpec(
                GateConstants.MIN_SIDECHAIN_LPF_HZ,
                GateConstants.MAX_SIDECHAIN_LPF_HZ,
                GateConstants.MSG_INVALID_SC_LPF,
                "m_sidechain_lpf_hz",
            ),
            GateParamKeys.RMS_WINDOW_MS: FloatParamSpec(
                GateConstants.MIN_RMS_WINDOW_MS,
                GateConstants.MAX_RMS_WINDOW_MS,
                GateConstants.MSG_INVALID_RMS_WINDOW,
                "m_rms_window_ms",
            ),
            GateParamKeys.LOOKAHEAD_MS: FloatParamSpec(
                GateConstants.MIN_LOOKAHEAD_MS,
                GateConstants.MAX_LOOKAHEAD_MS,
                GateConstants.MSG_INVALID_LOOKAHEAD,
                "m_lookahead_ms",
            ),
        }
    )
    SWITCHES: ClassVar[Mapping[str, str]] = MappingProxyType(
        {
            GateParamKeys.SIDECHAIN_ENABLED: "m_sidechain_enabled",
            GateParamKeys.AUTO_FLOOR_MARGIN: "m_auto_floor_margin",
        }
    )

    def __init__(self) -> None:
        """Start at the factory defaults."""
        try:
            self.__m_settings: GateSettings = GateSettings()
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GateParameterConfig: {exc}") from exc
        finally:
            pass

    def m_get_settings(self) -> GateSettings:
        """Return the values in use."""
        try:
            return self.__m_settings
        except Exception as exc:
            raise RuntimeError(f"Gate settings are missing: {exc}") from exc
        finally:
            pass

    def m_restore(self, settings: GateSettings) -> bool:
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
            self.__m_settings = GateSettings()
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
                switch = DspValueValidator.s_ParseBool(value, GateConstants.MSG_INVALID_BOOL)
                if switch.m_is_err():
                    return switch.m_as_error()
                return ServiceResult.s_Ok(switch.m_get_data())
            if key == GateParamKeys.DETECT_MODE:
                mode = LevelDetectMode.s_TryFromStr(value)
                if mode is None:
                    return ServiceResult.s_Err(
                        GateConstants.MSG_INVALID_DETECT_MODE, code=StatusCode.INVALID_PARAMETER
                    )
                return ServiceResult.s_Ok(mode.value)
            return ServiceResult.s_Ok(value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Parameter parse error: {exc}", code=StatusCode.INVALID_PARAMETER
            )
        finally:
            pass

    def m_store(
        self, key: str, canonical: object, config_mode: NodeConfigMode
    ) -> dict[str, object]:
        """Store a parsed value; return every parameter it changed, none for an unknown key.

        In Basic mode the open threshold takes the close threshold with it.
        """
        try:
            changes: dict[str, Any]
            spec = self.NUMBERS.get(key)
            is_basic_thresh = key == GateParamKeys.THRESH and config_mode == NodeConfigMode.BASIC
            if is_basic_thresh and isinstance(canonical, float):
                close_db = canonical - GateConstants.BASIC_HYSTERESIS_DB
                return self.m_store_thresholds(
                    canonical, max(GateConstants.MIN_THRESH_DB, close_db)
                )
            if spec is not None:
                changes = {spec.m_field: canonical}
            elif key in self.SWITCHES:
                changes = {self.SWITCHES[key]: canonical}
            elif key == GateParamKeys.DETECT_MODE:
                changes = {"m_detect_mode": LevelDetectMode(canonical)}
            else:
                return {}
            self.__m_settings = replace(self.__m_settings, **changes)
            return {key: canonical}
        except Exception as exc:
            raise RuntimeError(f"GateParameterConfig could not store {key}: {exc}") from exc
        finally:
            pass

    def m_preview_band(
        self, params: Mapping[str, object], from_defaults: bool
    ) -> tuple[float, float]:
        """Return the side-chain corners that params would lead to; nothing is stored."""
        try:
            settings = GateSettings() if from_defaults else self.__m_settings
            corners = {
                GateParamKeys.SIDECHAIN_HPF_HZ: settings.m_sidechain_hpf_hz,
                GateParamKeys.SIDECHAIN_LPF_HZ: settings.m_sidechain_lpf_hz,
            }
            for key in corners.keys() & params.keys():
                corner_hz = self.m_parse(key, params[key]).m_get_data()
                if isinstance(corner_hz, float):  # a refused value changes nothing
                    corners[key] = corner_hz
            return corners[GateParamKeys.SIDECHAIN_HPF_HZ], corners[GateParamKeys.SIDECHAIN_LPF_HZ]
        except Exception as exc:
            raise RuntimeError(f"Gate side-chain corners were not read: {exc}") from exc
        finally:
            pass

    def m_store_thresholds(self, open_db: float, close_db: float) -> dict[str, object]:
        """Store both thresholds together; return them under their parameter keys."""
        try:
            self.__m_settings = replace(
                self.__m_settings, m_thresh_db=open_db, m_close_thresh_db=close_db
            )
            return {GateParamKeys.THRESH: open_db, GateParamKeys.CLOSE_THRESH: close_db}
        except Exception as exc:
            raise RuntimeError(f"Gate thresholds could not be stored: {exc}") from exc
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
            params[GateParamKeys.DETECT_MODE] = settings.m_detect_mode.value
            return params
        except Exception as exc:
            raise RuntimeError(f"Gate snapshot failed: {exc}") from exc
        finally:
            pass
