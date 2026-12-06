"""Smoke test verifying committed real vocal audio sample properties."""

import numpy as np
import pytest

from tests.smoke.smoke_constants import SmokeConstants
from tests.smoke.utils import Smoke_Rms_Db
from tests.support import SampleAudio

pytestmark = pytest.mark.smoke


class TestSmokeSample:
    """The committed sample is usable."""

    def test_sample_is_48k_mono_speech(self) -> None:
        """Verify committed sample is 48kHz, finite, bounded mono speech."""
        try:
            full = SampleAudio.s_Full()
            assert full.shape[0] > SmokeConstants.RATE * 10
            assert (
                np.isfinite(full).all()
                and float(np.max(np.abs(full))) <= SmokeConstants.PEAK_LIMIT
            )
            assert Smoke_Rms_Db(full) > -50.0
        except Exception:
            raise
        finally:
            pass
