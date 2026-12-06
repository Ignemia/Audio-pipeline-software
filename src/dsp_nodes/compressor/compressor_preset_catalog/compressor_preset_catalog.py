"""Calibrated vocal compressor preset catalog (6 presets from §7.3)."""

from typing import ClassVar

from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.enums import CompressorDetectMode, CompressorPresetId


class CompressorPresetCatalog:
    """Six research-calibrated vocal compression presets."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        CompressorPresetId.BALANCED.value: {
            CompressorParamKeys.THRESH: -20.0,
            CompressorParamKeys.RATIO: 3.5,
            CompressorParamKeys.KNEE: 6.0,
            CompressorParamKeys.ATTACK: 12.0,
            CompressorParamKeys.RELEASE: 100.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 2.5,
            CompressorParamKeys.WHISPER_BOOST: 4.5,
            CompressorParamKeys.YELL_TAME: 45.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 10.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 100.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
        CompressorPresetId.UNIFORM.value: {
            CompressorParamKeys.THRESH: -24.0,
            CompressorParamKeys.RATIO: 4.5,
            CompressorParamKeys.KNEE: 8.0,
            CompressorParamKeys.ATTACK: 8.0,
            CompressorParamKeys.RELEASE: 90.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 4.0,
            CompressorParamKeys.WHISPER_BOOST: 7.0,
            CompressorParamKeys.YELL_TAME: 70.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 10.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 100.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
        CompressorPresetId.WHISPERS.value: {
            CompressorParamKeys.THRESH: -26.0,
            CompressorParamKeys.RATIO: 3.5,
            CompressorParamKeys.KNEE: 10.0,
            CompressorParamKeys.ATTACK: 12.0,
            CompressorParamKeys.RELEASE: 110.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 4.5,
            CompressorParamKeys.WHISPER_BOOST: 9.0,
            CompressorParamKeys.YELL_TAME: 35.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 12.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 100.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
        CompressorPresetId.YELLS.value: {
            CompressorParamKeys.THRESH: -16.0,
            CompressorParamKeys.RATIO: 7.0,
            CompressorParamKeys.KNEE: 4.0,
            CompressorParamKeys.ATTACK: 4.0,
            CompressorParamKeys.RELEASE: 65.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 1.5,
            CompressorParamKeys.WHISPER_BOOST: 1.5,
            CompressorParamKeys.YELL_TAME: 90.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 5.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 120.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
        CompressorPresetId.BROADCAST.value: {
            CompressorParamKeys.THRESH: -21.0,
            CompressorParamKeys.RATIO: 4.0,
            CompressorParamKeys.KNEE: 8.0,
            CompressorParamKeys.ATTACK: 10.0,
            CompressorParamKeys.RELEASE: 110.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 3.5,
            CompressorParamKeys.WHISPER_BOOST: 4.0,
            CompressorParamKeys.YELL_TAME: 60.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 10.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 90.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
        CompressorPresetId.GENTLE.value: {
            CompressorParamKeys.THRESH: -15.0,
            CompressorParamKeys.RATIO: 2.2,
            CompressorParamKeys.KNEE: 6.0,
            CompressorParamKeys.ATTACK: 18.0,
            CompressorParamKeys.RELEASE: 130.0,
            CompressorParamKeys.LOOKAHEAD: 0.0,
            CompressorParamKeys.MAKEUP: 1.0,
            CompressorParamKeys.WHISPER_BOOST: 0.0,
            CompressorParamKeys.YELL_TAME: 15.0,
            CompressorParamKeys.TARGET_VOL: 0.0,
            CompressorParamKeys.DETECT_MODE: CompressorDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 15.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 80.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
    }

    @staticmethod
    def s_GetPreset(preset_id: str) -> dict[str, object] | None:
        """Return a shallow copy of the calibrated preset dictionary, or None."""
        try:
            if not isinstance(preset_id, str):
                return None
            found = CompressorPresetCatalog.PRESETS.get(preset_id.strip().lower())
            if found is None:
                return None
            return dict(found)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ListPresetIds() -> tuple[str, ...]:
        """Return canonical ordered tuple of supported preset IDs."""
        try:
            return tuple(CompressorPresetCatalog.PRESETS.keys())
        except Exception:
            return ()
        finally:
            pass

