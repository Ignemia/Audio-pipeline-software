"""A setup that fails must not leave an object that looks ready."""

from collections.abc import Callable
from typing import Any

import numpy as np
import pytest

from src.dsp_math import (
    AudioHopFramer,
    BiquadSosCascade,
    BypassCrossfader,
    CascadedBoxSmoother,
    CircularDelayLine,
    ClockDriftController,
    DriftPiLoop,
    DryWetMixer,
    FadingDelayLine,
    FillLevelDriftController,
    KWeightingLoudnessMeter,
    ParametricCrossfader,
    SampleFifo,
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

    @pytest.mark.parametrize(
        ("build", "part"),
        [
            (lambda: ClockDriftController(48000, 48000), DriftPiLoop),
            (FillLevelDriftController, DriftPiLoop),
            (lambda: KWeightingLoudnessMeter(48000), BiquadSosCascade),
        ],
    )
    def test_reset_reports_a_part_that_refused(
        self, monkeypatch: pytest.MonkeyPatch, build: Callable[[], Any], part: type
    ) -> None:
        """An owner does not claim a reset that its part refused."""
        try:
            owner = build()
            assert owner.m_reset() is True
            monkeypatch.setattr(part, "m_reset", lambda _self: False)
            assert owner.m_reset() is False
        except Exception:
            raise
        finally:
            pass

    def test_a_framer_without_cleared_buffers_is_not_built(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The first hop would otherwise be missing from the output."""
        try:
            monkeypatch.setattr(SampleFifo, "m_clear", lambda _self, **_options: False)
            with pytest.raises(RuntimeError):
                AudioHopFramer(hop_size=128)
        except Exception:
            raise
        finally:
            pass

    def test_a_blend_that_does_not_start_is_a_fault(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without the blend the sound would jump, unseen by the fault counter."""
        try:
            line = FadingDelayLine(48000, 480, 10.0, 128)
            switch = BypassCrossfader(48000)
            block = np.zeros(128, dtype=np.float32)
            line.m_process_into(block, block.copy(), 0)
            switch.m_begin_block(True)
            monkeypatch.setattr(ParametricCrossfader, "m_start", lambda _self: False)
            with pytest.raises(RuntimeError):
                line.m_process_into(block, block.copy(), 64)
            with pytest.raises(RuntimeError):
                switch.m_begin_block(False)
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
