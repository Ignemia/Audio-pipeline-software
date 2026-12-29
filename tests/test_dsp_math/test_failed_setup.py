"""A setup that fails must not leave an object that looks ready."""

from collections.abc import Callable
from typing import Any

import pytest

from src.dsp_math import (
    CascadedBoxSmoother,
    CircularDelayLine,
    ClockDriftController,
    DryWetMixer,
    KWeightingLoudnessMeter,
    ParametricCrossfader,
    StftFrameProcessor,
    StreamingResampler,
)

MISSING: Any = None  # a caller that forgot the value


class TestFailedSetup:
    """Constructors raise and configure steps answer False."""

    @pytest.mark.parametrize(
        "build",
        [
            lambda: ParametricCrossfader(48000, float("nan"), 64),
            lambda: ParametricCrossfader(48000, float("inf"), 64),
            lambda: CircularDelayLine(MISSING),
            lambda: DryWetMixer(MISSING, 64),
            lambda: StftFrameProcessor(512, 100),
            lambda: StreamingResampler(384000, 48000),
            lambda: ClockDriftController(384000, 48000),
            lambda: KWeightingLoudnessMeter(384000),
            lambda: CascadedBoxSmoother(MISSING),
        ],
    )
    def test_constructor_raises(self, build: Callable[[], object]) -> None:
        """A value that cannot be set up raises at construction."""
        try:
            with pytest.raises(RuntimeError):
                build()
        except Exception:
            raise
        finally:
            pass

    def test_mixer_passes_a_refused_rate_on(self) -> None:
        """A part that refuses the rate makes the whole configure step answer False."""
        try:
            mixer = DryWetMixer(48000, 64)
            assert mixer.m_configure(MISSING) is False
        except Exception:
            raise
        finally:
            pass
