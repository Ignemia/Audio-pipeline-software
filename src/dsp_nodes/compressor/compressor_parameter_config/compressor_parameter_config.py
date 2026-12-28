"""Encapsulated parameter store and bounds catalog for CompressorNode."""

from src.dsp_core import FloatParamSpec, NodeConfigMode
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_macro_mapper import CompressorMacroMapper
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.enums import CompressorDetectMode


class CompressorParameterConfig:
    """Mutable compressor parameter fields, defaults, float specs, and profile resolver."""

    def __init__(self) -> None:
        """Initialize calibrated default parameters matching balanced preset."""
        try:
            self.m_thresh_db: float = CompressorConstants.DEFAULT_THRESH_DB
            self.m_ratio: float = CompressorConstants.DEFAULT_RATIO
            self.m_knee_db: float = CompressorConstants.DEFAULT_KNEE_DB
            self.m_attack_ms: float = CompressorConstants.DEFAULT_ATTACK_MS
            self.m_release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS
            self.m_lookahead_ms: float = CompressorConstants.DEFAULT_LOOKAHEAD_MS
            self.m_makeup_db: float = CompressorConstants.DEFAULT_MAKEUP_DB
            self.m_whisper_boost_db: float = CompressorConstants.DEFAULT_WHISPER_BOOST_DB
            self.m_yell_tame_pct: float = CompressorConstants.DEFAULT_YELL_TAME_PCT
            self.m_target_vol_db: float = CompressorConstants.DEFAULT_TARGET_VOL_DB
            self.m_detect_mode: CompressorDetectMode = CompressorDetectMode.RMS
            self.m_rms_window_ms: float = CompressorConstants.DEFAULT_RMS_WINDOW_MS
            self.m_sidechain_hpf_hz: float = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ
            self.m_auto_release: bool = CompressorConstants.DEFAULT_AUTO_RELEASE
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorParameterConfig: {exc}") from exc
        finally:
            pass

    def m_restore_defaults(self, target_params: dict[str, object]) -> bool:
        """Populate canonical defaults on self and target_params dictionary."""
        try:
            self.m_thresh_db = CompressorConstants.DEFAULT_THRESH_DB
            self.m_ratio = CompressorConstants.DEFAULT_RATIO
            self.m_knee_db = CompressorConstants.DEFAULT_KNEE_DB
            self.m_attack_ms = CompressorConstants.DEFAULT_ATTACK_MS
            self.m_release_ms = CompressorConstants.DEFAULT_RELEASE_MS
            self.m_lookahead_ms = CompressorConstants.DEFAULT_LOOKAHEAD_MS
            self.m_makeup_db = CompressorConstants.DEFAULT_MAKEUP_DB
            self.m_whisper_boost_db = CompressorConstants.DEFAULT_WHISPER_BOOST_DB
            self.m_yell_tame_pct = CompressorConstants.DEFAULT_YELL_TAME_PCT
            self.m_target_vol_db = CompressorConstants.DEFAULT_TARGET_VOL_DB
            self.m_detect_mode = CompressorDetectMode.RMS
            self.m_rms_window_ms = CompressorConstants.DEFAULT_RMS_WINDOW_MS
            self.m_sidechain_hpf_hz = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ
            self.m_auto_release = CompressorConstants.DEFAULT_AUTO_RELEASE
            target_params.clear()
            target_params.update(
                {
                    CompressorParamKeys.THRESH: self.m_thresh_db,
                    CompressorParamKeys.RATIO: self.m_ratio,
                    CompressorParamKeys.KNEE: self.m_knee_db,
                    CompressorParamKeys.ATTACK: self.m_attack_ms,
                    CompressorParamKeys.RELEASE: self.m_release_ms,
                    CompressorParamKeys.LOOKAHEAD: self.m_lookahead_ms,
                    CompressorParamKeys.MAKEUP: self.m_makeup_db,
                    CompressorParamKeys.WHISPER_BOOST: self.m_whisper_boost_db,
                    CompressorParamKeys.YELL_TAME: self.m_yell_tame_pct,
                    CompressorParamKeys.TARGET_VOL: self.m_target_vol_db,
                    CompressorParamKeys.DETECT_MODE: self.m_detect_mode.value,
                    CompressorParamKeys.RMS_WINDOW_MS: self.m_rms_window_ms,
                    CompressorParamKeys.SIDECHAIN_HPF_HZ: self.m_sidechain_hpf_hz,
                    CompressorParamKeys.AUTO_RELEASE: self.m_auto_release,
                }
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_resolve_profile(self, config_mode: NodeConfigMode) -> EffectiveCompressorProfile:
        """Resolve effective BASIC or ADVANCED compressor parameter profile."""
        try:
            if config_mode == NodeConfigMode.BASIC:
                return CompressorMacroMapper.s_ResolveBasic(
                    whisper_boost_db=self.m_whisper_boost_db,
                    yell_tame_pct=self.m_yell_tame_pct,
                    target_vol_db=self.m_target_vol_db,
                    knee_db=self.m_knee_db,
                    release_ms=self.m_release_ms,
                )
            return CompressorMacroMapper.s_ResolveAdvanced(
                thresh_db=self.m_thresh_db,
                ratio=self.m_ratio,
                knee_db=self.m_knee_db,
                attack_ms=self.m_attack_ms,
                release_ms=self.m_release_ms,
                makeup_db=self.m_makeup_db,
            )
        except Exception as exc:
            raise RuntimeError(f"Profile resolution failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_FloatParamSpecs() -> dict[str, FloatParamSpec]:
        """Return the range, message and field of every bounded float parameter."""
        try:
            return {
                CompressorParamKeys.THRESH: FloatParamSpec(
                    CompressorConstants.MIN_THRESH_DB,
                    CompressorConstants.MAX_THRESH_DB,
                    CompressorConstants.MSG_INVALID_THRESH,
                    "m_thresh_db",
                ),
                CompressorParamKeys.RATIO: FloatParamSpec(
                    CompressorConstants.MIN_RATIO,
                    CompressorConstants.MAX_RATIO,
                    CompressorConstants.MSG_INVALID_RATIO,
                    "m_ratio",
                ),
                CompressorParamKeys.KNEE: FloatParamSpec(
                    CompressorConstants.MIN_KNEE_DB,
                    CompressorConstants.MAX_KNEE_DB,
                    CompressorConstants.MSG_INVALID_KNEE,
                    "m_knee_db",
                ),
                CompressorParamKeys.ATTACK: FloatParamSpec(
                    CompressorConstants.MIN_ATTACK_MS,
                    CompressorConstants.MAX_ATTACK_MS,
                    CompressorConstants.MSG_INVALID_ATTACK,
                    "m_attack_ms",
                ),
                CompressorParamKeys.RELEASE: FloatParamSpec(
                    CompressorConstants.MIN_RELEASE_MS,
                    CompressorConstants.MAX_RELEASE_MS,
                    CompressorConstants.MSG_INVALID_RELEASE,
                    "m_release_ms",
                ),
                CompressorParamKeys.LOOKAHEAD: FloatParamSpec(
                    CompressorConstants.MIN_LOOKAHEAD_MS,
                    CompressorConstants.MAX_LOOKAHEAD_MS,
                    CompressorConstants.MSG_INVALID_LOOKAHEAD,
                    "m_lookahead_ms",
                ),
                CompressorParamKeys.MAKEUP: FloatParamSpec(
                    CompressorConstants.MIN_MAKEUP_DB,
                    CompressorConstants.MAX_MAKEUP_DB,
                    CompressorConstants.MSG_INVALID_MAKEUP,
                    "m_makeup_db",
                ),
                CompressorParamKeys.WHISPER_BOOST: FloatParamSpec(
                    CompressorConstants.MIN_WHISPER_BOOST_DB,
                    CompressorConstants.MAX_WHISPER_BOOST_DB,
                    CompressorConstants.MSG_INVALID_WHISPER_BOOST,
                    "m_whisper_boost_db",
                ),
                CompressorParamKeys.YELL_TAME: FloatParamSpec(
                    CompressorConstants.MIN_YELL_TAME_PCT,
                    CompressorConstants.MAX_YELL_TAME_PCT,
                    CompressorConstants.MSG_INVALID_YELL_TAME,
                    "m_yell_tame_pct",
                ),
                CompressorParamKeys.TARGET_VOL: FloatParamSpec(
                    CompressorConstants.MIN_TARGET_VOL_DB,
                    CompressorConstants.MAX_TARGET_VOL_DB,
                    CompressorConstants.MSG_INVALID_TARGET_VOL,
                    "m_target_vol_db",
                ),
                CompressorParamKeys.RMS_WINDOW_MS: FloatParamSpec(
                    CompressorConstants.MIN_RMS_WINDOW_MS,
                    CompressorConstants.MAX_RMS_WINDOW_MS,
                    CompressorConstants.MSG_INVALID_RMS_WINDOW,
                    "m_rms_window_ms",
                ),
                CompressorParamKeys.SIDECHAIN_HPF_HZ: FloatParamSpec(
                    CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                    CompressorConstants.MAX_SIDECHAIN_HPF_HZ,
                    CompressorConstants.MSG_INVALID_SC_HPF,
                    "m_sidechain_hpf_hz",
                ),
            }
        except Exception as exc:
            raise RuntimeError(f"Failed returning compressor float specs: {exc}") from exc
        finally:
            pass

