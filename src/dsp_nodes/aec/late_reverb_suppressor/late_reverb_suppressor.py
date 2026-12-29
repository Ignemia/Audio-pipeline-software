"""Late reverberation (Habets LRSV) estimate and the gain per bin that lowers it."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker


class LateReverbSuppressor:
    """Predicts the room's late tail from the speech of a few hops ago."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Allocate the spectrum memory and take over the default settings."""
        try:
            bins = AecConstants.POST_BINS
            self.__m_stationary: StationaryPsdTracker = StationaryPsdTracker()
            self.__m_psd_ring: np.ndarray = np.zeros(
                (AecConstants.POST_PSD_RING_FRAMES, bins), dtype=np.float32
            )
            self.__m_ring_head: int = 0
            self.__m_reverb_psd: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_transient: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_work: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_settings: AecSettings = AecSettings()
            self.__m_early_frames: int = 1
            self.__m_decay: float = DspConstants.ZERO
            self.__m_reduction_db: float = DspConstants.ZERO
            self.__m_is_running: bool = False
            if not self.m_configure(sample_rate, self.__m_settings):
                raise RuntimeError("Failed computing the reverberation timing")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LateReverbSuppressor: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, settings: AecSettings) -> bool:
        """Take over the room settings and compute the early delay and the decay per hop."""
        try:
            hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
            early_hops = DspUnitConverter.s_MsToHops(settings.m_early_reflect_ms, sample_rate, hop)
            self.__m_early_frames = DspUnitConverter.s_Clamp(
                round(early_hops), 1, AecConstants.POST_PSD_RING_FRAMES - 1
            )
            self.__m_decay = DspUnitConverter.s_Rt60ToPowerCoeff(
                settings.m_room_rt60_ms, hop, sample_rate
            )
            self.__m_settings = settings
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget the room tail, the background noise and the shown reduction."""
        try:
            self.__m_psd_ring.fill(DspConstants.ZERO)
            self.__m_ring_head = 0
            self.__m_reverb_psd.fill(DspConstants.ZERO)
            self.__m_psd_transient.fill(DspConstants.ZERO)
            self.__m_reduction_db = DspConstants.ZERO
            return self.__m_stationary.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_reduction_db(self) -> float:
        """Return the smoothed attenuation of the late tail in positive dB."""
        try:
            return self.__m_reduction_db
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_show_no_reduction(self) -> bool:
        """Report 0 dB while the sound does not pass through here."""
        try:
            self.__m_reduction_db = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    def m_compute_gain(
        self, psd_mic: np.ndarray, gain_floor: float, out_gain: np.ndarray
    ) -> bool:
        """Write the gain per bin; all ones and False while dereverb is off.

        Nothing is measured then; it starts from scratch when dereverb comes back.
        """
        try:
            was_running = self.__m_is_running
            self.__m_is_running = self.__m_settings.m_is_dereverb_effective()
            if not self.__m_is_running:
                self.__m_reduction_db = DspConstants.ZERO
                out_gain.fill(DspConstants.UNITY)
                return False
            if not was_running and not self.m_reset():
                raise RuntimeError("the old room tail could not be cleared")
            self.__m_stationary.m_update_and_extract_transient(psd_mic, self.__m_psd_transient)
            self.__m_update_reverb()
            strength = self.__m_settings.m_dereverb_strength / AecConstants.PERCENT_DIVISOR
            lowest = max(
                gain_floor, DspConstants.UNITY - AecConstants.DEREVERB_FLOOR_SPAN * strength
            )
            work = self.__m_work
            np.add(psd_mic, DspPrimitiveConstants.EPSILON, out=work)
            np.divide(self.__m_reverb_psd, work, out=work)  # share of the late tail
            np.multiply(work, strength, out=work)
            np.add(work, DspConstants.UNITY, out=work)
            np.divide(DspConstants.UNITY, work, out=out_gain)
            np.clip(out_gain, lowest, DspConstants.UNITY, out=out_gain)
            self.__m_measure_reduction(psd_mic, out_gain)
            return True
        except Exception as exc:
            raise RuntimeError(f"Dereverb gain failed: {exc}") from exc
        finally:
            pass

    def __m_update_reverb(self) -> bool:
        """Store the speech of this hop and let the tail follow the speech before it."""
        try:
            frames = AecConstants.POST_PSD_RING_FRAMES
            self.__m_ring_head = (self.__m_ring_head + 1) % frames
            np.copyto(
                self.__m_psd_ring[self.__m_ring_head], self.__m_psd_transient, casting="unsafe"
            )
            earlier = self.__m_psd_ring[(self.__m_ring_head - self.__m_early_frames) % frames]
            decay = self.__m_decay
            share = (DspConstants.UNITY - decay) * AecConstants.DEREVERB_OVER_SUB
            np.multiply(earlier, share, out=self.__m_work)
            np.multiply(self.__m_reverb_psd, decay, out=self.__m_reverb_psd)
            np.add(self.__m_reverb_psd, self.__m_work, out=self.__m_reverb_psd)
            return True
        except Exception as exc:
            raise RuntimeError(f"Reverberation estimate failed: {exc}") from exc
        finally:
            pass

    def __m_measure_reduction(self, psd_mic: np.ndarray, gain: np.ndarray) -> bool:
        """Smooth how much power the gain takes away, for the meter."""
        try:
            before = float(np.sum(psd_mic)) + DspPrimitiveConstants.EPSILON
            np.square(gain, out=self.__m_work)
            np.multiply(psd_mic, self.__m_work, out=self.__m_work)
            after = float(np.sum(self.__m_work)) + DspPrimitiveConstants.EPSILON
            reduction_db = max(
                DspConstants.ZERO, DspUnitConverter.s_PowerRatioToDb(before / after)
            )
            self.__m_reduction_db = OnePoleSmoother.s_Blend(
                self.__m_reduction_db, reduction_db, AecConstants.DEREVERB_TELEM_SMOOTH
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Dereverb meter failed: {exc}") from exc
        finally:
            pass
