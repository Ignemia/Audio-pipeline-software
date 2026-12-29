"""Encapsulated AEC/Dereverb parameter state, validation specs, and macro mapping."""

from src.dsp_core import FloatParamSpec, NodeConfigMode
from src.dsp_math import DspConstants
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_param_keys import AecParamKeys
from src.dsp_nodes.aec.enums import AecDelayMode


class AecParameterConfig:
    """Mutable EchoCancellationNode parameter fields, defaults, specs, and Basic macros."""

    def __init__(self) -> None:
        """Initialize AEC and Room Dereverberation parameters to factory defaults."""
        try:
            self.m_cancel_speaker_loop: bool = AecConstants.DEFAULT_CANCEL_SPEAKER_LOOP
            self.m_ref_device: str = AecConstants.DEFAULT_REF_DEVICE
            self.m_aec_strength: float = AecConstants.DEFAULT_AEC_STRENGTH
            self.m_tail_ms: float = AecConstants.DEFAULT_TAIL_MS
            self.m_delay_mode: AecDelayMode = AecConstants.DEFAULT_DELAY_MODE
            self.m_manual_delay_ms: float = AecConstants.MIN_DELAY_MS
            self.m_step_size: float = AecConstants.DEFAULT_STEP_SIZE
            self.m_dtd_sensitivity: float = AecConstants.DEFAULT_DTD_SENS
            self.m_res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
            self.m_gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
            self.m_dereverb_enabled: bool = AecConstants.DEFAULT_DEREVERB_ENABLED
            self.m_dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
            self.m_room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
            self.m_early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
            self.m_divergence_guard: bool = AecConstants.DEFAULT_DIVERGENCE_GUARD
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AecParameterConfig: {exc}") from exc
        finally:
            pass

    def m_restore_defaults(self, target_params: dict[str, object] | None = None) -> bool:
        """Reset all fields to defaults and optionally write them into target_params."""
        try:
            self.m_cancel_speaker_loop = AecConstants.DEFAULT_CANCEL_SPEAKER_LOOP
            self.m_ref_device = AecConstants.DEFAULT_REF_DEVICE
            self.m_aec_strength = AecConstants.DEFAULT_AEC_STRENGTH
            self.m_tail_ms = AecConstants.DEFAULT_TAIL_MS
            self.m_delay_mode = AecConstants.DEFAULT_DELAY_MODE
            self.m_manual_delay_ms = AecConstants.MIN_DELAY_MS
            self.m_step_size = AecConstants.DEFAULT_STEP_SIZE
            self.m_dtd_sensitivity = AecConstants.DEFAULT_DTD_SENS
            self.m_res_depth_db = AecConstants.DEFAULT_RES_DEPTH_DB
            self.m_gain_floor_db = AecConstants.DEFAULT_GAIN_FLOOR_DB
            self.m_dereverb_enabled = AecConstants.DEFAULT_DEREVERB_ENABLED
            self.m_dereverb_strength = AecConstants.DEFAULT_DEREVERB_STRENGTH
            self.m_room_rt60_ms = AecConstants.DEFAULT_RT60_MS
            self.m_early_reflect_ms = AecConstants.DEFAULT_EARLY_REFLECT_MS
            self.m_divergence_guard = AecConstants.DEFAULT_DIVERGENCE_GUARD
            if target_params is not None:
                target_params.update(
                    {
                        AecParamKeys.CANCEL_SPEAKER_LOOP: self.m_cancel_speaker_loop,
                        AecParamKeys.REF_DEVICE: self.m_ref_device,
                        AecParamKeys.AEC_STRENGTH: self.m_aec_strength,
                        AecParamKeys.TAIL_MS: self.m_tail_ms,
                        AecParamKeys.DELAY_MODE: self.m_delay_mode.value,
                        AecParamKeys.MANUAL_DELAY_MS: self.m_manual_delay_ms,
                        AecParamKeys.STEP_SIZE: self.m_step_size,
                        AecParamKeys.DTD_SENSITIVITY: self.m_dtd_sensitivity,
                        AecParamKeys.RES_DEPTH_DB: self.m_res_depth_db,
                        AecParamKeys.GAIN_FLOOR_DB: self.m_gain_floor_db,
                        AecParamKeys.DEREVERB_ENABLED: self.m_dereverb_enabled,
                        AecParamKeys.DEREVERB_STRENGTH: self.m_dereverb_strength,
                        AecParamKeys.ROOM_RT60_MS: self.m_room_rt60_ms,
                        AecParamKeys.EARLY_REFLECT_MS: self.m_early_reflect_ms,
                        AecParamKeys.DIVERGENCE_GUARD: self.m_divergence_guard,
                    }
                )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_aec_effective(self, config_mode: NodeConfigMode) -> bool:
        """Return True when speaker cancellation is enabled and Basic strength > 0%."""
        try:
            if not self.m_cancel_speaker_loop:
                return False
            return not (
                config_mode == NodeConfigMode.BASIC
                and self.m_aec_strength <= DspConstants.ZERO
            )
        except Exception:
            return False
        finally:
            pass

    def m_is_dereverb_effective(self) -> bool:
        """Return True when Room Dereverb is enabled with non-zero strength."""
        try:
            return self.m_dereverb_enabled and self.m_dereverb_strength > DspConstants.ZERO
        except Exception:
            return False
        finally:
            pass

    def m_apply_basic_macros(self, target_params: dict[str, object]) -> bool:
        """Derive effective stepSize, resDepthDb, and dtdSensitivity from Basic strength."""
        try:
            if self.m_aec_strength <= DspConstants.ZERO:
                self.m_step_size = DspConstants.ZERO
                self.m_res_depth_db = DspConstants.ZERO
                target_params[AecParamKeys.STEP_SIZE] = AecConstants.BASIC_MIN_STEP_SIZE
                target_params[AecParamKeys.RES_DEPTH_DB] = DspConstants.ZERO
            else:
                frac = self.m_aec_strength / AecConstants.PERCENT_DIVISOR
                self.m_step_size = round(
                    AecConstants.BASIC_MIN_STEP_SIZE + AecConstants.BASIC_SPAN_STEP_SIZE * frac,
                    AecConstants.MACRO_DECIMALS,
                )
                self.m_res_depth_db = round(
                    AecConstants.BASIC_MAX_RES_DEPTH_DB * frac, AecConstants.GAIN_DECIMALS
                )
                self.m_dtd_sensitivity = round(
                    AecConstants.BASIC_MIN_DTD_SENS + AecConstants.BASIC_SPAN_DTD_SENS * frac,
                    AecConstants.MACRO_DECIMALS,
                )
                target_params[AecParamKeys.STEP_SIZE] = self.m_step_size
                target_params[AecParamKeys.RES_DEPTH_DB] = self.m_res_depth_db
                target_params[AecParamKeys.DTD_SENSITIVITY] = self.m_dtd_sensitivity
            return True
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_FloatParamSpecs() -> dict[str, FloatParamSpec]:
        """Return the range, message and field of every bounded AEC float parameter."""
        try:
            return {
                AecParamKeys.AEC_STRENGTH: FloatParamSpec(
                    AecConstants.MIN_AEC_STRENGTH,
                    AecConstants.MAX_AEC_STRENGTH,
                    AecConstants.MSG_INVALID_STRENGTH,
                    "m_aec_strength",
                ),
                AecParamKeys.TAIL_MS: FloatParamSpec(
                    AecConstants.MIN_TAIL_MS,
                    AecConstants.MAX_TAIL_MS,
                    AecConstants.MSG_INVALID_TAIL,
                    "m_tail_ms",
                ),
                AecParamKeys.MANUAL_DELAY_MS: FloatParamSpec(
                    AecConstants.MIN_DELAY_MS,
                    AecConstants.MAX_DELAY_MS,
                    AecConstants.MSG_INVALID_DELAY_MS,
                    "m_manual_delay_ms",
                ),
                AecParamKeys.STEP_SIZE: FloatParamSpec(
                    AecConstants.MIN_STEP_SIZE,
                    AecConstants.MAX_STEP_SIZE,
                    AecConstants.MSG_INVALID_STEP,
                    "m_step_size",
                ),
                AecParamKeys.DTD_SENSITIVITY: FloatParamSpec(
                    AecConstants.MIN_DTD_SENS,
                    AecConstants.MAX_DTD_SENS,
                    AecConstants.MSG_INVALID_DTD,
                    "m_dtd_sensitivity",
                ),
                AecParamKeys.RES_DEPTH_DB: FloatParamSpec(
                    AecConstants.MIN_RES_DEPTH_DB,
                    AecConstants.MAX_RES_DEPTH_DB,
                    AecConstants.MSG_INVALID_RES,
                    "m_res_depth_db",
                ),
                AecParamKeys.GAIN_FLOOR_DB: FloatParamSpec(
                    AecConstants.MIN_GAIN_FLOOR_DB,
                    AecConstants.MAX_GAIN_FLOOR_DB,
                    AecConstants.MSG_INVALID_FLOOR,
                    "m_gain_floor_db",
                ),
                AecParamKeys.DEREVERB_STRENGTH: FloatParamSpec(
                    AecConstants.MIN_DEREVERB_STRENGTH,
                    AecConstants.MAX_DEREVERB_STRENGTH,
                    AecConstants.MSG_INVALID_DEREVERB_STRENGTH,
                    "m_dereverb_strength",
                ),
                AecParamKeys.ROOM_RT60_MS: FloatParamSpec(
                    AecConstants.MIN_RT60_MS,
                    AecConstants.MAX_RT60_MS,
                    AecConstants.MSG_INVALID_RT60,
                    "m_room_rt60_ms",
                ),
                AecParamKeys.EARLY_REFLECT_MS: FloatParamSpec(
                    AecConstants.MIN_EARLY_REFLECT_MS,
                    AecConstants.MAX_EARLY_REFLECT_MS,
                    AecConstants.MSG_INVALID_EARLY,
                    "m_early_reflect_ms",
                ),
            }
        except Exception as exc:
            raise RuntimeError(f"Failed returning AEC float specs: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_BoolParamAttrs() -> dict[str, str]:
        """Return the attr name for each boolean AEC parameter key."""
        try:
            return {
                AecParamKeys.CANCEL_SPEAKER_LOOP: "m_cancel_speaker_loop",
                AecParamKeys.DEREVERB_ENABLED: "m_dereverb_enabled",
                AecParamKeys.DIVERGENCE_GUARD: "m_divergence_guard",
            }
        except Exception as exc:
            raise RuntimeError(f"Failed returning AEC bool attrs: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_PostFilterKeys() -> tuple[str, ...]:
        """Return the float keys that require a spectral post-filter resync."""
        try:
            return (
                AecParamKeys.RES_DEPTH_DB,
                AecParamKeys.GAIN_FLOOR_DB,
                AecParamKeys.DEREVERB_STRENGTH,
                AecParamKeys.ROOM_RT60_MS,
                AecParamKeys.EARLY_REFLECT_MS,
            )
        except Exception as exc:
            raise RuntimeError(f"Failed returning AEC post-filter keys: {exc}") from exc
        finally:
            pass
