"""Suppression strength presets."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.enums import DenoisePresetId


class DenoisePresetCatalog:
    """Presets only set the attenuation limit."""

    LIMITS_DB: dict[DenoisePresetId, float] = {
        DenoisePresetId.NATURAL: 12.0,
        DenoisePresetId.BALANCED: 28.0,
        DenoisePresetId.STRONG: 42.0,
        DenoisePresetId.MAXIMUM: 60.0,
    }

    @staticmethod
    def s_Get(preset_id: str) -> ServiceResult[dict[str, object]]:
        """Return the parameter values of a preset."""
        try:
            limit = DenoisePresetCatalog.LIMITS_DB.get(DenoisePresetId(preset_id))
            if limit is None:
                return ServiceResult.s_Err(
                    f"{DenoiseConstants.MSG_INVALID_VALUE}: {preset_id}", StatusCode.ERROR
                )
            return ServiceResult.s_Ok(
                {DenoiseParamKeys.LIMIT: limit, DenoiseParamKeys.PRESET: preset_id}, ""
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{DenoiseConstants.MSG_INVALID_VALUE}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    @staticmethod
    def s_Match(limit_db: float) -> DenoisePresetId:
        """Return the preset whose limit equals limit_db, or CUSTOM."""
        try:
            for preset_id, limit in DenoisePresetCatalog.LIMITS_DB.items():
                if abs(limit - limit_db) <= DenoiseConstants.PRESET_MATCH_TOLERANCE_DB:
                    return preset_id
            return DenoisePresetId.CUSTOM
        except Exception:
            return DenoisePresetId.CUSTOM
        finally:
            pass
