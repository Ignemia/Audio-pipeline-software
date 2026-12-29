"""Suppression strength presets."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.enums import DenoisePresetId


class DenoisePresetCatalog(PresetCatalog):
    """Presets only set the attenuation limit."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        preset.value: {DenoiseParamKeys.LIMIT: limit, DenoiseParamKeys.PRESET: preset.value}
        for preset, limit in DenoiseConstants.PRESET_LIMITS_DB.items()
    }

    @staticmethod
    def s_Match(limit_db: float) -> DenoisePresetId:
        """Return the preset whose limit equals limit_db, or CUSTOM."""
        try:
            for preset_id, limit in DenoiseConstants.PRESET_LIMITS_DB.items():
                if abs(limit - limit_db) <= DenoiseConstants.PRESET_MATCH_TOLERANCE_DB:
                    return preset_id
            return DenoisePresetId.CUSTOM
        except Exception:
            return DenoisePresetId.CUSTOM
        finally:
            pass
