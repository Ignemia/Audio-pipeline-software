"""Smoke checks for the M10 HighPassFilterNode on real vocal audio and a rumble tone."""

import numpy as np
import pytest

from src.dsp_nodes.highpass import HighPassFilterNode, HpfConstants, HpfParamKeys
from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.smoke_signals import SmokeSignals
from tests.smoke.utils import Smoke_Rms_Db, Smoke_Run_Blocks

pytestmark = pytest.mark.smoke


class TestSmokeHighPass:
    """Default preset (85 Hz, 18 dB/oct) cuts sub-bass rumble and leaves the voice intact."""

    RUMBLE_HZ: float = 30.0
    RUMBLE_AMP: float = 0.25
    MIN_RUMBLE_CUT_DB: float = 20.0
    MAX_VOCAL_CHANGE_DB: float = 3.0
    SETTLE_SAMPLES: int = 4800

    def test_rumble_is_cut_and_vocal_level_is_kept(self) -> None:
        """Verify a 30 Hz tone drops >= 20 dB while vocal RMS moves < 3 dB."""
        try:
            clip = SmokeSignals.s_Vocal()
            t = np.arange(clip.shape[0], dtype=np.float64) / SmokeConstants.RATE
            rumble = (self.RUMBLE_AMP * np.sin(2.0 * np.pi * self.RUMBLE_HZ * t)).astype(np.float32)
            node = HighPassFilterNode(sample_rate=SmokeConstants.RATE)
            assert (
                node.m_get_parameter(HpfParamKeys.CUTOFF).m_get_data()
                == HpfConstants.DEFAULT_CUTOFF_HZ
            )
            cut = Smoke_Run_Blocks(node, rumble)[self.SETTLE_SAMPLES :]
            assert np.isfinite(cut).all()
            assert (
                Smoke_Rms_Db(rumble[self.SETTLE_SAMPLES :]) - Smoke_Rms_Db(cut)
                >= self.MIN_RUMBLE_CUT_DB
            )
            node.m_reset()
            voiced = Smoke_Run_Blocks(node, clip)
            assert np.isfinite(voiced).all()
            assert abs(Smoke_Rms_Db(voiced) - Smoke_Rms_Db(clip)) < self.MAX_VOCAL_CHANGE_DB
        except Exception:
            raise
        finally:
            pass
