"""Six calibrated compressor presets (docs/dsp_research/compressor_and_limiter.md)."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_math import LevelDetectMode
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.enums import CompressorPresetId


class CompressorPresetCatalog(PresetCatalog):
    """Six research-calibrated vocal compression presets."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        CompressorPresetId.BALANCED.value: {
            CompressorParamKeys.THRESH: CompressorConstants.DEFAULT_THRESH_DB,
            CompressorParamKeys.RATIO: CompressorConstants.DEFAULT_RATIO,
            CompressorParamKeys.KNEE: CompressorConstants.DEFAULT_KNEE_DB,
            CompressorParamKeys.ATTACK: CompressorConstants.DEFAULT_ATTACK_MS,
            CompressorParamKeys.RELEASE: CompressorConstants.DEFAULT_RELEASE_MS,
            CompressorParamKeys.LOOKAHEAD: CompressorConstants.DEFAULT_LOOKAHEAD_MS,
            CompressorParamKeys.MAKEUP: CompressorConstants.DEFAULT_MAKEUP_DB,
            CompressorParamKeys.WHISPER_BOOST: CompressorConstants.DEFAULT_WHISPER_BOOST_DB,
            CompressorParamKeys.YELL_TAME: CompressorConstants.DEFAULT_YELL_TAME_PCT,
            CompressorParamKeys.TARGET_VOL: CompressorConstants.DEFAULT_TARGET_VOL_DB,
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: CompressorConstants.DEFAULT_RMS_WINDOW_MS,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
            CompressorParamKeys.AUTO_RELEASE: CompressorConstants.DEFAULT_AUTO_RELEASE,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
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
            CompressorParamKeys.DETECT_MODE: LevelDetectMode.RMS.value,
            CompressorParamKeys.RMS_WINDOW_MS: 15.0,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: 80.0,
            CompressorParamKeys.AUTO_RELEASE: True,
        },
    }
