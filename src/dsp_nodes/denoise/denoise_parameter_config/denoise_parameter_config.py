"""Validate-then-commit store of the denoise parameters."""

import re
from typing import Any, ClassVar

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspValueValidator as V
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys as P
from src.dsp_nodes.denoise.denoise_preset_catalog import DenoisePresetCatalog
from src.dsp_nodes.denoise.enums import (
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseGpuPriority,
    DenoisePresetId,
)


class DenoiseParameterConfig:
    """Normalizes values; a preset sets the limit and a limit picks the matching preset."""

    USER_ENGINES: tuple[str, ...] = (
        DenoiseEngineId.AUTO.value,
        DenoiseEngineId.INWORLD.value,
        DenoiseEngineId.DPDFNET_8.value,
        DenoiseEngineId.DPDFNET_2.value,
        DenoiseEngineId.FASTENHANCER_S.value,
        DenoiseEngineId.FASTENHANCER_M.value,
    )

    DEMANDING_ENGINES: tuple[str, ...] = (
        DenoiseEngineId.INWORLD.value,
        DenoiseEngineId.FASTENHANCER_M.value,
    )

    CHOICES: ClassVar[dict[str, tuple[str, ...]]] = {
        P.MODEL: USER_ENGINES,
        P.PRESET: tuple(item.value for item in DenoisePresetId),
        P.FAIL_POLICY: tuple(item.value for item in DenoiseFailPolicy),
        P.GPU_PRIORITY: tuple(item.value for item in DenoiseGpuPriority),
    }

    RANGES: ClassVar[dict[str, tuple[float, float]]] = {
        P.LIMIT: (C.MIN_LIMIT_DB, C.MAX_LIMIT_DB),
        P.STABILITY_MS: (C.MIN_STABILITY_MS, C.MAX_STABILITY_MS),
    }

    def __init__(self) -> None:
        """Stateless apart from the defaults."""
        try:
            self.__m_defaults: dict[str, object] = {
                P.MODEL: DenoiseEngineId.AUTO.value,
                P.LIMIT: C.DEFAULT_LIMIT_DB,
                P.PRESET: DenoisePresetId.BALANCED.value,
                P.FAIL_POLICY: DenoiseFailPolicy.DRY.value,
                P.STABILITY_MS: C.DEFAULT_STABILITY_MS,
                P.DEVICE: C.DEVICE_AUTO,
                P.GPU_PRIORITY: DenoiseGpuPriority.AUTO.value,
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

    @staticmethod
    def s_IsPriorityOn(setting: str, engine_id: str) -> bool:
        """Resolve "auto": demanding models go first on the graphics card, small ones do not."""
        try:
            if setting == DenoiseGpuPriority.AUTO.value:
                return engine_id in DenoiseParameterConfig.DEMANDING_ENGINES
            return setting == DenoiseGpuPriority.ON.value
        except Exception:
            return False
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

    def m_validate(self, name: str, value: object) -> ServiceResult[Any]:
        """Side-effect-free check; data is the normalized value."""
        try:
            if name in self.CHOICES:
                return V.s_ParseStrChoice(value, self.CHOICES[name], C.MSG_INVALID_VALUE)
            if name in self.RANGES:
                return V.s_ParseFiniteFloat(value, *self.RANGES[name], C.MSG_OUT_OF_RANGE)
            if name == P.DEVICE:
                known = isinstance(value, str) and re.fullmatch(C.DEVICE_PATTERN, value)
                return V.s_ParseStrChoice(value, (value,) if known else (), C.MSG_INVALID_VALUE)
            return ServiceResult.s_Err(
                f"{C.MSG_INVALID_PARAMETER}: {name}", StatusCode.INVALID_PARAMETER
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
            if name == P.PRESET:
                preset = DenoisePresetCatalog.s_Get(str(checked.m_get_data()))
                if preset.m_is_ok():
                    parameters.update(preset.m_get_data() or {})
            if name == P.LIMIT:
                match = DenoisePresetCatalog.s_Match(float(str(checked.m_get_data())))
                parameters[P.PRESET] = match.value
            return True
        except Exception:
            return False
        finally:
            pass
