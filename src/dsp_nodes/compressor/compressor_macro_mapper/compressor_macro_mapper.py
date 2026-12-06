"""Decoupled Basic-mode macro mapper and Advanced-mode profile resolver."""

from src.dsp_math import DspConstants
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.soft_knee_gain_computer import SoftKneeGainComputer


class CompressorMacroMapper:
    """Maps decoupled Basic macros (whisperBoost, yellTame, targetVol) or Advanced params."""

    @staticmethod
    def s_ResolveBasic(
        whisper_boost_db: float,
        yell_tame_pct: float,
        target_vol_db: float,
        knee_db: float = CompressorConstants.DEFAULT_KNEE_DB,
        release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS,
    ) -> EffectiveCompressorProfile:
        """Resolve decoupled Basic-mode macros into a monotonic EffectiveCompressorProfile."""
        try:
            yt = max(
                CompressorConstants.MIN_YELL_TAME_PCT,
                min(CompressorConstants.MAX_YELL_TAME_PCT, float(yell_tame_pct)),
            )
            yt_norm = yt / CompressorConstants.BASIC_PCT_DIVISOR
            thresh_db = CompressorConstants.BASIC_THRESH_BASE_DB - (
                CompressorConstants.BASIC_THRESH_SLOPE_DB * yt
            )
            ratio = (
                CompressorConstants.BASIC_RATIO_BASE
                + CompressorConstants.BASIC_RATIO_LIN * yt_norm
                + CompressorConstants.BASIC_RATIO_QUAD * (yt_norm * yt_norm)
            )
            attack_ms = CompressorConstants.BASIC_ATTACK_BASE_MS - (
                CompressorConstants.BASIC_ATTACK_SPAN_MS * yt_norm
            )
            wb = max(
                CompressorConstants.MIN_WHISPER_BOOST_DB,
                min(CompressorConstants.MAX_WHISPER_BOOST_DB, float(whisper_boost_db)),
            )
            upward_ratio = DspConstants.UNITY + (
                CompressorConstants.BASIC_UPWARD_RATIO_SLOPE * wb
            )
            gr_ref = SoftKneeGainComputer.s_ComputeNominalGrDb(
                thresh_db=thresh_db,
                ratio=ratio,
                knee_db=knee_db,
                ref_db=CompressorConstants.NOMINAL_SPEECH_REF_DBFS,
            )
            raw_makeup = (
                CompressorConstants.BASIC_MAKEUP_GR_WEIGHT * gr_ref
                + CompressorConstants.BASIC_MAKEUP_BIAS_DB
                + float(target_vol_db)
            )
            makeup_db = max(
                CompressorConstants.BASIC_MAKEUP_MIN_DB,
                min(CompressorConstants.BASIC_MAKEUP_MAX_DB, raw_makeup),
            )
            return EffectiveCompressorProfile(
                m_thresh_db=thresh_db,
                m_ratio=ratio,
                m_knee_db=float(knee_db),
                m_attack_ms=attack_ms,
                m_release_ms=float(release_ms),
                m_makeup_db=makeup_db,
                m_upward_max_db=wb,
                m_upward_ratio=upward_ratio,
                m_upward_thresh_db=CompressorConstants.UPWARD_THRESH_DB,
                m_upward_floor_db=CompressorConstants.UPWARD_FLOOR_DB,
                m_upward_cutoff_db=CompressorConstants.UPWARD_CUTOFF_DB,
            )
        except Exception as exc:
            raise RuntimeError(f"Basic profile resolution failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_ResolveAdvanced(
        thresh_db: float,
        ratio: float,
        knee_db: float,
        attack_ms: float,
        release_ms: float,
        makeup_db: float,
    ) -> EffectiveCompressorProfile:
        """Resolve pure Advanced-mode downward compression profile (upward_max_db = 0.0)."""
        try:
            return EffectiveCompressorProfile(
                m_thresh_db=float(thresh_db),
                m_ratio=float(ratio),
                m_knee_db=float(knee_db),
                m_attack_ms=float(attack_ms),
                m_release_ms=float(release_ms),
                m_makeup_db=float(makeup_db),
                m_upward_max_db=DspConstants.ZERO,
                m_upward_ratio=CompressorConstants.UPWARD_MIN_RATIO,
                m_upward_thresh_db=CompressorConstants.UPWARD_THRESH_DB,
                m_upward_floor_db=CompressorConstants.UPWARD_FLOOR_DB,
                m_upward_cutoff_db=CompressorConstants.UPWARD_CUTOFF_DB,
            )
        except Exception as exc:
            raise RuntimeError(f"Advanced profile resolution failed: {exc}") from exc
        finally:
            pass

