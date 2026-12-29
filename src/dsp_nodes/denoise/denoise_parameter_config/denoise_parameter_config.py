"""Validate-then-commit store of the denoise parameters."""

import re
from typing import Any, ClassVar

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceDeviceKey
from src.dsp_math import DspValueValidator
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_preset_catalog import DenoisePresetCatalog
from src.dsp_nodes.denoise.enums import (
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseGpuPriority,
    DenoisePresetId,
)


class DenoiseParameterConfig:
    """Normalizes values; a preset sets the limit and a limit picks the matching preset."""

    USER_ENGINES: tuple[str, ...] = tuple(item.value for item in DenoiseEngineId)

    CHOICES: ClassVar[dict[str, tuple[str, ...]]] = {
        DenoiseParamKeys.MODEL: USER_ENGINES,
        DenoiseParamKeys.PRESET: tuple(item.value for item in DenoisePresetId),
        DenoiseParamKeys.FAIL_POLICY: tuple(item.value for item in DenoiseFailPolicy),
        DenoiseParamKeys.GPU_PRIORITY: tuple(item.value for item in DenoiseGpuPriority),
    }

    RANGES: ClassVar[dict[str, tuple[float, float]]] = {
        DenoiseParamKeys.LIMIT: (DenoiseConstants.MIN_LIMIT_DB, DenoiseConstants.MAX_LIMIT_DB),
        DenoiseParamKeys.STABILITY_MS: (
            DenoiseConstants.MIN_STABILITY_MS,
            DenoiseConstants.MAX_STABILITY_MS,
        ),
    }

    def __init__(self) -> None:
        """Stateless apart from the defaults."""
        try:
            # A settings file is read in this order: the preset goes before the limit it chooses.
            self.__m_defaults: dict[str, object] = {
                DenoiseParamKeys.MODEL: DenoiseEngineId.AUTO.value,
                DenoiseParamKeys.PRESET: DenoisePresetId.BALANCED.value,
                DenoiseParamKeys.LIMIT: DenoiseConstants.DEFAULT_LIMIT_DB,
                DenoiseParamKeys.FAIL_POLICY: DenoiseFailPolicy.DRY.value,
                DenoiseParamKeys.STABILITY_MS: DenoiseConstants.DEFAULT_STABILITY_MS,
                DenoiseParamKeys.DEVICE: InferenceDeviceKey.AUTO.value,
                DenoiseParamKeys.GPU_PRIORITY: DenoiseGpuPriority.AUTO.value,
            }
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseParameterConfig") from exc
        finally:
            pass

    def m_get_defaults(self) -> dict[str, object]:
        """Return a copy of the default parameters."""
        try:
            return dict(self.__m_defaults)
        except Exception:
            return {}
        finally:
            pass

    def m_get_asked(self, parameters: dict[str, object], preview_model: str) -> tuple[str, str]:
        """Return the model and device the settings ask for; a preview copy has its own."""
        try:
            if preview_model:
                return preview_model, InferenceDeviceKey.CPU.value
            text = DenoiseParameterConfig.s_Text
            return text(parameters, DenoiseParamKeys.MODEL), text(
                parameters, DenoiseParamKeys.DEVICE
            )
        except Exception:
            return "", ""
        finally:
            pass

    @staticmethod
    def s_Text(parameters: dict[str, object], name: str) -> str:
        """Return a parameter as text."""
        try:
            return str(parameters.get(name, ""))
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_Number(parameters: dict[str, object], name: str) -> float:
        """Return a parameter as a number."""
        try:
            return float(DenoiseParameterConfig.s_Text(parameters, name))
        except Exception:
            return 0.0
        finally:
            pass

    @staticmethod
    def s_IsMuteWanted(parameters: dict[str, object]) -> bool:
        """Return True when missing clean voice is replaced by silence, not by the microphone."""
        try:
            policy = DenoiseParameterConfig.s_Text(parameters, DenoiseParamKeys.FAIL_POLICY)
            return policy == DenoiseFailPolicy.MUTE.value
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_StabilityMs(parameters: dict[str, object]) -> float:
        """Return the stability buffer the settings ask for."""
        try:
            return DenoiseParameterConfig.s_Number(parameters, DenoiseParamKeys.STABILITY_MS)
        except Exception:
            return 0.0
        finally:
            pass

    def m_validate(self, name: str, value: object) -> ServiceResult[Any]:
        """Side-effect-free check; data is the normalized value."""
        try:
            if name in self.CHOICES:
                return DspValueValidator.s_ParseStrChoice(
                    value, self.CHOICES[name], DenoiseConstants.MSG_INVALID_VALUE
                )
            if name in self.RANGES:
                return DspValueValidator.s_ParseFiniteFloat(
                    value, *self.RANGES[name], DenoiseConstants.MSG_OUT_OF_RANGE
                )
            if name == DenoiseParamKeys.DEVICE:
                known = isinstance(value, str) and re.fullmatch(
                    DenoiseConstants.DEVICE_PATTERN, value
                )
                return DspValueValidator.s_ParseStrChoice(
                    value, (value,) if known else (), DenoiseConstants.MSG_INVALID_VALUE
                )
            return ServiceResult.s_Err(
                f"{DenoiseConstants.MSG_INVALID_PARAMETER}: {name}", StatusCode.INVALID_PARAMETER
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_commit(self, name: str, value: object, parameters: dict[str, object]) -> bool:
        """Store a validated value and keep preset and limit consistent."""
        try:
            checked = self.m_validate(name, value)
            if checked.m_is_err():
                return False
            parameters[name] = checked.m_get_data()
            if name == DenoiseParamKeys.PRESET:
                parameters.update(DenoisePresetCatalog.s_GetPreset(checked.m_get_data()) or {})
            if name == DenoiseParamKeys.LIMIT:
                match = DenoisePresetCatalog.s_Match(float(str(checked.m_get_data())))
                parameters[DenoiseParamKeys.PRESET] = match.value
            return True
        except Exception:
            return False
        finally:
            pass
