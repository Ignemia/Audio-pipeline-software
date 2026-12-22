"""Validate-then-commit store of the denoise parameters."""

import math
import re

from src.dsp_core import ServiceResult, StatusCode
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
    def c_Number(value: object, low: float, high: float) -> ServiceResult[object]:
        """Accept a finite number inside [low, high]."""
        try:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return ServiceResult.s_Err(C.MSG_INVALID_VALUE, StatusCode.INVALID_PARAMETER)
            number = float(value)
            if not math.isfinite(number) or number < low or number > high:
                return ServiceResult.s_Err(C.MSG_OUT_OF_RANGE, StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(number, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Choice(value: object, allowed: tuple[str, ...]) -> ServiceResult[object]:
        """Accept one of the allowed strings."""
        try:
            if isinstance(value, str) and value in allowed:
                return ServiceResult.s_Ok(value, "")
            return ServiceResult.s_Err(C.MSG_INVALID_VALUE, StatusCode.INVALID_PARAMETER)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    def m_validate(self, name: str, value: object) -> ServiceResult[object]:
        """Side-effect-free check; data is the normalized value."""
        try:
            if name == P.MODEL:
                return self.c_Choice(value, self.USER_ENGINES)
            if name == P.LIMIT:
                return self.c_Number(value, C.MIN_LIMIT_DB, C.MAX_LIMIT_DB)
            if name == P.PRESET:
                return self.c_Choice(value, tuple(item.value for item in DenoisePresetId))
            if name == P.FAIL_POLICY:
                return self.c_Choice(value, tuple(item.value for item in DenoiseFailPolicy))
            if name == P.STABILITY_MS:
                return self.c_Number(value, C.MIN_STABILITY_MS, C.MAX_STABILITY_MS)
            if name == P.DEVICE:
                known = isinstance(value, str) and re.fullmatch(C.DEVICE_PATTERN, value)
                return self.c_Choice(value, (value,) if known else ())
            if name == P.GPU_PRIORITY:
                return self.c_Choice(value, tuple(item.value for item in DenoiseGpuPriority))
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
