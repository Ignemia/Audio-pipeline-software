"""Encapsulated parameter state and validation-backed updates for NoiseGateNode."""

from src.dsp_core import NodeConfigMode
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.gate.enums import GateDetectMode
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys


class GateParameterConfig:
    """Mutable Noise Gate parameter configuration state."""

    def __init__(self) -> None:
        """Initialize Noise Gate configuration fields to factory defaults."""
        try:
            self.m_thresh_db: float = GateConstants.DEFAULT_THRESH_DB
            self.m_close_thresh_db: float = GateConstants.DEFAULT_CLOSE_THRESH_DB
            self.m_attack_ms: float = GateConstants.DEFAULT_ATTACK_MS
            self.m_hold_ms: float = GateConstants.DEFAULT_HOLD_MS
            self.m_release_ms: float = GateConstants.DEFAULT_RELEASE_MS
            self.m_floor_db: float = GateConstants.DEFAULT_FLOOR_DB
            self.m_detect_mode: GateDetectMode = GateConstants.DEFAULT_DETECT_MODE
            self.m_sidechain_enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED
            self.m_sidechain_hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
            self.m_sidechain_lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
            self.m_rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS
            self.m_auto_floor_margin: bool = GateConstants.DEFAULT_AUTO_FLOOR_MARGIN
            self.m_lookahead_ms: float = GateConstants.DEFAULT_LOOKAHEAD_MS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GateParameterConfig: {exc}") from exc
        finally:
            pass

    def m_restore_defaults(self, target_params: dict[str, object]) -> bool:
        """Reset all fields to factory defaults and write them to target_params."""
        try:
            self.m_thresh_db = GateConstants.DEFAULT_THRESH_DB
            self.m_close_thresh_db = GateConstants.DEFAULT_CLOSE_THRESH_DB
            self.m_attack_ms = GateConstants.DEFAULT_ATTACK_MS
            self.m_hold_ms = GateConstants.DEFAULT_HOLD_MS
            self.m_release_ms = GateConstants.DEFAULT_RELEASE_MS
            self.m_floor_db = GateConstants.DEFAULT_FLOOR_DB
            self.m_detect_mode = GateConstants.DEFAULT_DETECT_MODE
            self.m_sidechain_enabled = GateConstants.DEFAULT_SIDECHAIN_ENABLED
            self.m_sidechain_hpf_hz = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
            self.m_sidechain_lpf_hz = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
            self.m_rms_window_ms = GateConstants.DEFAULT_RMS_WINDOW_MS
            self.m_auto_floor_margin = GateConstants.DEFAULT_AUTO_FLOOR_MARGIN
            self.m_lookahead_ms = GateConstants.DEFAULT_LOOKAHEAD_MS
            target_params.update(
                {
                    GateParamKeys.THRESH: self.m_thresh_db,
                    GateParamKeys.CLOSE_THRESH: self.m_close_thresh_db,
                    GateParamKeys.ATTACK: self.m_attack_ms,
                    GateParamKeys.HOLD: self.m_hold_ms,
                    GateParamKeys.RELEASE: self.m_release_ms,
                    GateParamKeys.FLOOR: self.m_floor_db,
                    GateParamKeys.DETECT_MODE: self.m_detect_mode.value,
                    GateParamKeys.SIDECHAIN_ENABLED: self.m_sidechain_enabled,
                    GateParamKeys.SIDECHAIN_HPF_HZ: self.m_sidechain_hpf_hz,
                    GateParamKeys.SIDECHAIN_LPF_HZ: self.m_sidechain_lpf_hz,
                    GateParamKeys.RMS_WINDOW_MS: self.m_rms_window_ms,
                    GateParamKeys.AUTO_FLOOR_MARGIN: self.m_auto_floor_margin,
                    GateParamKeys.LOOKAHEAD_MS: self.m_lookahead_ms,
                }
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_active_detect_mode(self, config_mode: NodeConfigMode) -> GateDetectMode:
        """Return RMS in BASIC mode or configured detect_mode in ADVANCED mode."""
        try:
            return (
                GateDetectMode.RMS if config_mode == NodeConfigMode.BASIC else self.m_detect_mode
            )
        except Exception:
            return GateDetectMode.RMS
        finally:
            pass

    def m_get_effective_close_thresh_db(self) -> float:
        """Return close threshold clamped so close_thresh <= thresh_db."""
        try:
            return min(self.m_thresh_db, self.m_close_thresh_db)
        except Exception:
            return self.m_close_thresh_db
        finally:
            pass

    def m_apply_float_param(
        self,
        param_name: str,
        numeric: float,
        config_mode: NodeConfigMode,
        batch_preserves_close: bool,
        target_params: dict[str, object],
    ) -> bool:
        """Store validated float parameter and return True when engines need reconfigure."""
        try:
            if param_name == GateParamKeys.THRESH:
                self.m_thresh_db = numeric
                if config_mode == NodeConfigMode.BASIC and not batch_preserves_close:
                    self.m_close_thresh_db = max(
                        GateConstants.MIN_THRESH_DB,
                        numeric - GateConstants.BASIC_HYSTERESIS_DB,
                    )
                    target_params[GateParamKeys.CLOSE_THRESH] = self.m_close_thresh_db
                return False
            attr_map = {
                GateParamKeys.CLOSE_THRESH: "m_close_thresh_db",
                GateParamKeys.ATTACK: "m_attack_ms",
                GateParamKeys.HOLD: "m_hold_ms",
                GateParamKeys.RELEASE: "m_release_ms",
                GateParamKeys.FLOOR: "m_floor_db",
                GateParamKeys.SIDECHAIN_HPF_HZ: "m_sidechain_hpf_hz",
                GateParamKeys.SIDECHAIN_LPF_HZ: "m_sidechain_lpf_hz",
                GateParamKeys.RMS_WINDOW_MS: "m_rms_window_ms",
                GateParamKeys.LOOKAHEAD_MS: "m_lookahead_ms",
            }
            attr = attr_map.get(param_name)
            if attr is not None:
                setattr(self, attr, numeric)
            return param_name != GateParamKeys.CLOSE_THRESH
        except Exception:
            return False
        finally:
            pass

    def m_get_lookahead_samples(self, sample_rate: int) -> int:
        """Return the lookahead D in samples (0 disables the delay line)."""
        try:
            return DspUnitConverter.s_MsToSamples(self.m_lookahead_ms, sample_rate)
        except Exception:
            return 0
        finally:
            pass

    def m_get_effective_hold_ms(self) -> float:
        """Return hold + lookahead so the delayed tail is not released early (plan 13-001c)."""
        try:
            return self.m_hold_ms + self.m_lookahead_ms
        except Exception:
            return self.m_hold_ms
        finally:
            pass
