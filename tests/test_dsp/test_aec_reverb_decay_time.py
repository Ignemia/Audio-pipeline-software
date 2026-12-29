"""The estimated room tail of dereverb falls by 60 dB in the room time that is set."""

import math
from dataclasses import replace

import numpy as np
import pytest

from src.dsp_math import DspPrimitiveConstants, DspUnitConverter
from src.dsp_nodes.aec import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.late_reverb_suppressor import LateReverbSuppressor

RATE = 48000
HOP = DspPrimitiveConstants.DEFAULT_STFT_HOP
SPEECH_HOPS = 60
# Longer than the early reflections, so that no speech feeds the tail any more.
SETTLE_HOPS = 40
# Ratios of tail to sound at which the gain is neither limited nor lost in rounding.
READABLE = (0.2, 2.9)


class TestAecReverbDecayTime:
    """Reads the hidden tail through the gain that it gives a quiet sound."""

    @staticmethod
    def c_TailPower(rt60_ms: float, silent_hops: int) -> float:
        """Power of the tail that many silent hops after the speech has left it."""
        try:
            settings = replace(
                AecSettings(),
                m_dereverb_enabled=True,
                m_dereverb_strength=100.0,
                m_room_rt60_ms=rt60_ms,
            )
            silence = np.zeros(AecConstants.POST_BINS, dtype=np.float32)
            gain = np.ones(AecConstants.POST_BINS, dtype=np.float32)
            for probe_power in 10.0 ** np.arange(0.0, -11.0, -0.5):
                reverb = LateReverbSuppressor(RATE)
                assert reverb.m_configure(RATE, settings)
                assert reverb.m_compute_gain(silence, 0.0, gain)
                for _ in range(SPEECH_HOPS):
                    assert reverb.m_compute_gain(np.ones_like(silence), 0.0, gain)
                for _ in range(SETTLE_HOPS + silent_hops - 1):
                    assert reverb.m_compute_gain(silence, 0.0, gain)
                probe = np.full_like(silence, probe_power)
                assert reverb.m_compute_gain(probe, 0.0, gain)
                ratio = 1.0 / float(gain[0]) - 1.0
                if READABLE[0] < ratio < READABLE[1]:
                    return ratio * float(probe_power)
            raise AssertionError("no probe level could read the tail")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("rt60_ms", [200.0, 300.0, 500.0])
    def test_the_tail_falls_60_db_in_the_room_time(self, rt60_ms: float) -> None:
        """An amplitude share used on the power spectrum gave 30 dB."""
        try:
            hops = round(DspUnitConverter.s_MsToHops(rt60_ms, RATE, HOP))
            fall = self.c_TailPower(rt60_ms, 0) / self.c_TailPower(rt60_ms, hops)
            assert math.isclose(10.0 * math.log10(fall), 60.0, abs_tol=1.0)
        except Exception:
            raise
        finally:
            pass
