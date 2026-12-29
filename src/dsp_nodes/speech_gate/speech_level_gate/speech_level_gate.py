"""Minimum-input-level condition for the speech gate."""

import math

import numpy as np

from src.dsp_math import DspUnitConverter, LevelMeter, OnePoleSmoother
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants


class SpeechLevelGate:
    """Forces P(speech) to 0 while the input level is below minLevelDb.

    The block mean square is followed by a one-pole power envelope (fast attack, slower
    release) measured on the undelayed input, i.e. the same signal the detector hears.
    Once the gate is open the threshold drops by LEVEL_HYSTERESIS_DB so decaying syllables
    do not chatter. minLevelDb <= MIN_LEVEL_OFF_DB disables the condition entirely.
    """

    def __init__(self) -> None:
        """Start disabled-safe at the default threshold with a silent envelope."""
        try:
            self.__m_attack_coeff: float = 0.0
            self.__m_release_coeff: float = 0.0
            self.__m_threshold_db: float = SpeechGateConstants.DEFAULT_MIN_LEVEL_DB
            self.__m_env_power: float = 0.0
            self.__m_level_db: float = SpeechGateConstants.LEVEL_FLOOR_DB
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeechLevelGate") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, min_level_db: float) -> bool:
        """Derive the per-sample envelope coefficients and set the threshold."""
        try:
            attack_ms = SpeechGateConstants.LEVEL_ATTACK_MS
            self.__m_attack_coeff = DspUnitConverter.s_TimeMsToCoeff(attack_ms, sample_rate)
            self.__m_release_coeff = DspUnitConverter.s_TimeMsToCoeff(
                SpeechGateConstants.LEVEL_RELEASE_MS, sample_rate
            )
            return self.m_set_threshold(min_level_db)
        except Exception:
            return False
        finally:
            pass

    def m_set_threshold(self, min_level_db: float) -> bool:
        """Set the minimum level in dBFS (MIN_LEVEL_OFF_DB or lower disables it)."""
        try:
            self.__m_threshold_db = float(min_level_db)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True when a level condition is active."""
        try:
            return self.__m_threshold_db > SpeechGateConstants.MIN_LEVEL_OFF_DB
        except Exception:
            return False
        finally:
            pass

    def m_update(self, audio_buffer: np.ndarray, sample_count: int) -> float:
        """DSP thread: fold one finite block into the power envelope; returns the level."""
        try:
            if sample_count <= 0:
                return self.__m_level_db
            power = LevelMeter.s_MeanSquare(audio_buffer, sample_count)
            if not math.isfinite(power):  # it would stay in the envelope for good
                return self.__m_level_db
            per_sample = (
                self.__m_attack_coeff if power > self.__m_env_power else self.__m_release_coeff
            )
            coeff = per_sample**sample_count
            self.__m_env_power = OnePoleSmoother.s_Blend(self.__m_env_power, power, coeff)
            self.__m_level_db = DspUnitConverter.s_PowerRatioToDb(
                self.__m_env_power, SpeechGateConstants.LEVEL_FLOOR_POWER
            )
            return self.__m_level_db
        except Exception as exc:
            raise RuntimeError("Measuring the input level failed") from exc
        finally:
            pass

    def m_is_level_open(self, gate_open: bool) -> bool:
        """True when the level passes the threshold (lowered by the hysteresis while open)."""
        try:
            if not self.m_is_enabled():
                return True
            hysteresis_db = SpeechGateConstants.LEVEL_HYSTERESIS_DB if gate_open else 0.0
            threshold = self.__m_threshold_db - hysteresis_db
            return self.__m_level_db >= threshold
        except Exception:
            return True
        finally:
            pass

    def m_apply(self, probability: float, gate_open: bool) -> float:
        """Return probability, or 0.0 while the input is too quiet."""
        try:
            return probability if self.m_is_level_open(gate_open) else 0.0
        except Exception:
            return probability
        finally:
            pass

    def m_get_level_db(self) -> float:
        """Return the current envelope level in dBFS."""
        try:
            return self.__m_level_db
        except Exception:
            return SpeechGateConstants.LEVEL_FLOOR_DB
        finally:
            pass

    def m_reset(self) -> bool:
        """Drop the envelope back to silence."""
        try:
            self.__m_env_power = 0.0
            self.__m_level_db = SpeechGateConstants.LEVEL_FLOOR_DB
            return True
        except Exception:
            return False
        finally:
            pass
