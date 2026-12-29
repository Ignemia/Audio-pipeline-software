"""Smooth decoupled gain envelopes with a program-dependent release and a separate boost."""

import numpy as np

from src.dsp_math.dsp_constants import DspConstants


class DecoupledGainEnvelope:
    """Base of the gain smoothers; subclasses turn their times into the coefficients.

    The reduction follows its target up at once and releases by the higher of a fast and a slow
    stage; the attack then smooths the result. The boost rises and falls with one pole each.
    """

    def __init__(self) -> None:
        """Start without reduction or boost, with coefficients that do not smooth."""
        try:
            self.__m_attack_coeff: float = DspConstants.ZERO
            self.__m_release_coeff: float = DspConstants.ZERO
            self.__m_slow_decay_coeff: float = DspConstants.ZERO
            self.__m_slow_charge_coeff: float = DspConstants.ZERO
            self.__m_boost_rise_coeff: float = DspConstants.ZERO
            self.__m_boost_fall_coeff: float = DspConstants.ZERO
            self.__m_fast_release_state: float = DspConstants.ZERO
            self.__m_slow_release_state: float = DspConstants.ZERO
            self.__m_release_state: float = DspConstants.ZERO
            self.__m_boost_state: float = DspConstants.ZERO
        except Exception as exc:
            raise RuntimeError("Failed to initialize DecoupledGainEnvelope") from exc
        finally:
            pass

    def m_set_coefficients(
        self,
        *,
        attack: float,
        release: float,
        slow_decay: float,
        slow_charge: float,
        boost_rise: float,
        boost_fall: float,
    ) -> bool:
        """Set the one-pole coefficients (0 to below 1); the running envelopes stay."""
        try:
            coeffs = (attack, release, slow_decay, slow_charge, boost_rise, boost_fall)
            if not all(DspConstants.ZERO <= coeff < DspConstants.UNITY for coeff in coeffs):
                return False
            self.__m_attack_coeff = attack
            self.__m_release_coeff = release
            self.__m_slow_decay_coeff = slow_decay
            self.__m_slow_charge_coeff = slow_charge
            self.__m_boost_rise_coeff = boost_rise
            self.__m_boost_fall_coeff = boost_fall
            return True
        except Exception:
            return False
        finally:
            pass

    def m_smooth_into(
        self,
        gr_target: np.ndarray,
        up_target: np.ndarray,
        out_gr: np.ndarray,
        out_up: np.ndarray,
        num_samples: int,
    ) -> bool:
        """Smooth reduction and boost targets (dB, >= 0) into out_gr/out_up[:num_samples].

        Each block is read as a list: a per-sample loop over an array makes a NumPy scalar for
        every value and is several times slower.
        """
        try:
            if num_samples <= 0:
                return True
            gr_list = gr_target[:num_samples].tolist()
            up_list = up_target[:num_samples].tolist()
            y1_fast = self.__m_fast_release_state
            y1_slow = self.__m_slow_release_state
            release_state = self.__m_release_state
            up_smooth = self.__m_boost_state
            att_coeff = self.__m_attack_coeff
            one_minus_att = DspConstants.UNITY - att_coeff
            rel_fast_coeff = self.__m_release_coeff
            one_minus_rel_fast = DspConstants.UNITY - rel_fast_coeff
            rel_slow_coeff = self.__m_slow_decay_coeff
            one_minus_rel_slow = DspConstants.UNITY - rel_slow_coeff
            charge_coeff = self.__m_slow_charge_coeff
            one_minus_charge = DspConstants.UNITY - charge_coeff
            up_in_coeff = self.__m_boost_rise_coeff
            one_minus_up_in = DspConstants.UNITY - up_in_coeff
            up_out_coeff = self.__m_boost_fall_coeff
            one_minus_up_out = DspConstants.UNITY - up_out_coeff

            for idx in range(num_samples):
                target_gr = gr_list[idx]
                decayed_fast = rel_fast_coeff * y1_fast + one_minus_rel_fast * target_gr
                y1_fast = target_gr if target_gr > decayed_fast else decayed_fast
                if y1_fast > y1_slow:
                    y1_slow = charge_coeff * y1_slow + one_minus_charge * y1_fast
                else:
                    y1_slow = rel_slow_coeff * y1_slow + one_minus_rel_slow * y1_fast
                combined_rel = y1_fast if y1_fast > y1_slow else y1_slow
                release_state = att_coeff * release_state + one_minus_att * combined_rel
                out_gr[idx] = release_state
                target_up = up_list[idx]
                if target_up > up_smooth:
                    up_smooth = up_in_coeff * up_smooth + one_minus_up_in * target_up
                else:
                    up_smooth = up_out_coeff * up_smooth + one_minus_up_out * target_up
                out_up[idx] = up_smooth

            self.__m_fast_release_state = y1_fast
            self.__m_slow_release_state = y1_slow
            self.__m_release_state = release_state
            self.__m_boost_state = up_smooth
            return True
        except Exception as exc:
            raise RuntimeError(f"DecoupledGainEnvelope failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out fast/slow release, attack, and upward boost envelope states."""
        try:
            self.__m_fast_release_state = DspConstants.ZERO
            self.__m_slow_release_state = DspConstants.ZERO
            self.__m_release_state = DspConstants.ZERO
            self.__m_boost_state = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass
