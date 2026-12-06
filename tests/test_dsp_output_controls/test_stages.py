"""Unit tests for GainStage, CeilingCap, HeadroomMeter (refactor stage S4.1)."""

import math

import numpy as np

from src.dsp_core import StatusCode
from src.dsp_output_controls import (
    CeilingCap,
    GainStage,
    GainStageConfig,
    HeadroomMeter,
    ILevelStage,
    LevelStageConstants,
)


class StageTestConstants:
    """Shared geometry for stage tests."""

    RATE: int = 48000
    BLOCK: int = 128
    MIN_DB: float = -24.0
    MAX_DB: float = 24.0
    SMOOTH_MS: float = 5.0
    MAX_SMOOTH_MS: float = 30.0
    SIX_DB: float = 6.0206
    HALF_PEAK_HEADROOM_DB: float = 6.0206
    MSG_GAIN: str = "bad gain"
    MSG_SMOOTH: str = "bad smooth"
    MSG_CAP: str = "bad cap"
    HUGE: float = 1e9


class StageFactory:
    """Builds configured stages."""

    @classmethod
    def gain(cls, smooth_ms: float = StageTestConstants.SMOOTH_MS) -> GainStage:
        return GainStage(
            StageTestConstants.RATE,
            GainStageConfig(
                StageTestConstants.MIN_DB,
                StageTestConstants.MAX_DB,
                smooth_ms,
                StageTestConstants.MAX_SMOOTH_MS,
                StageTestConstants.MSG_GAIN,
                StageTestConstants.MSG_SMOOTH,
            ),
        )

    @classmethod
    def cap(cls, smooth_ms: float = 0.0) -> CeilingCap:
        return CeilingCap(StageTestConstants.RATE, smooth_ms, StageTestConstants.MSG_CAP)


class TestGainStage:
    """Gain, polarity, validation, smoothing."""

    def test_is_a_level_stage_and_validates_range(self) -> None:
        stage = StageFactory.gain()
        assert isinstance(stage, ILevelStage)
        for bad in (True, "6", float("nan"), float("inf"), 99.0, -99.0):
            res = stage.m_set_gain_db(bad)
            assert res.m_is_err() and res.m_get_code() == StatusCode.INVALID_PARAMETER
            assert res.m_get_message() == StageTestConstants.MSG_GAIN
        assert (
            stage.m_set_gain_db(StageTestConstants.SIX_DB).m_get_data() == StageTestConstants.SIX_DB
        )

    def test_instant_gain_with_zero_smoothing_and_invert(self) -> None:
        stage = StageFactory.gain(smooth_ms=0.0)
        stage.m_set_gain_db(StageTestConstants.SIX_DB)
        buf = np.full(StageTestConstants.BLOCK, 0.25, dtype=np.float32)
        assert stage.m_process_inplace(buf, StageTestConstants.BLOCK) is True
        np.testing.assert_allclose(
            buf, 0.25 * 10.0 ** (StageTestConstants.SIX_DB / 20.0), rtol=1e-5
        )
        stage.m_set_invert(True)
        buf2 = np.full(StageTestConstants.BLOCK, 0.25, dtype=np.float32)
        stage.m_process_inplace(buf2, StageTestConstants.BLOCK)
        np.testing.assert_allclose(buf2, -buf, rtol=1e-5)

    def test_smoothing_ramps_after_first_block(self) -> None:
        stage = StageFactory.gain(smooth_ms=StageTestConstants.SMOOTH_MS)
        warm = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
        stage.m_process_inplace(warm, StageTestConstants.BLOCK)
        stage.m_set_gain_db(-StageTestConstants.MAX_DB)
        buf = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
        stage.m_process_inplace(buf, StageTestConstants.BLOCK)
        assert buf[0] > buf[-1] > 0.0

    def test_identity_defaults_reset_and_finite_edges(self) -> None:
        stage = StageFactory.gain()
        assert stage.m_is_identity() and stage.m_get_gain_db() == 0.0 and not stage.m_get_invert()
        stage.m_set_gain_db(StageTestConstants.SIX_DB)
        stage.m_set_invert(True)
        assert not stage.m_is_identity()
        stage.m_restore_defaults()
        assert stage.m_is_identity() and not stage.m_has_processed_block()
        for edge in (
            np.zeros(StageTestConstants.BLOCK, np.float32),
            np.full(StageTestConstants.BLOCK, 1.0, np.float32),
        ):
            buf = edge.copy()
            stage.m_process_inplace(buf, StageTestConstants.BLOCK)
            assert buf.dtype == np.float32 and np.isfinite(buf).all()
        assert stage.m_reset() is True and stage.m_configure(StageTestConstants.RATE) is True

    def test_smooth_validation(self) -> None:
        stage = StageFactory.gain()
        assert stage.m_set_smooth_ms(StageTestConstants.MAX_SMOOTH_MS + 1.0).m_is_err()
        assert (
            stage.m_set_smooth_ms(StageTestConstants.MAX_SMOOTH_MS).m_get_data()
            == StageTestConstants.MAX_SMOOTH_MS
        )
        assert stage.m_get_smooth_ms() == StageTestConstants.MAX_SMOOTH_MS

    def test_grows_ramp_for_large_blocks(self) -> None:
        stage = StageFactory.gain(smooth_ms=0.0)
        big = LevelStageConstants.INITIAL_RAMP_CAPACITY * 2
        buf = np.ones(big, dtype=np.float32)
        stage.m_set_gain_db(StageTestConstants.SIX_DB)
        assert stage.m_process_inplace(buf, big) is True
        assert np.isfinite(buf).all()


class TestCeilingCap:
    """Ceiling, safety limit, counters."""

    def test_clip_and_cap_hit_counts_are_exact(self) -> None:
        cap = StageFactory.cap()
        assert cap.m_set_cap_db(-StageTestConstants.SIX_DB).m_is_ok()
        buf = np.zeros(StageTestConstants.BLOCK, dtype=np.float32)
        buf[:10] = 2.0
        buf[10:30] = 0.8
        assert cap.m_process_inplace(buf, StageTestConstants.BLOCK) is True
        assert cap.m_get_last_clip_hits() == 10
        assert cap.m_get_last_cap_hits() == 30
        assert cap.m_get_total_clipped() == 10
        assert float(np.max(np.abs(buf))) <= 0.5 + 1e-4
        cap.m_process_inplace(
            np.full(StageTestConstants.BLOCK, 3.0, np.float32), StageTestConstants.BLOCK
        )
        assert cap.m_get_total_clipped() == 10 + StageTestConstants.BLOCK
        assert cap.m_reset() is True and cap.m_get_total_clipped() == 0

    def test_validation_and_defaults(self) -> None:
        cap = StageFactory.cap()
        for bad in (True, "x", float("nan"), 1.0, -40.0):
            res = cap.m_set_cap_db(bad)
            assert res.m_is_err() and res.m_get_message() == StageTestConstants.MSG_CAP
        assert cap.m_get_cap_db() == LevelStageConstants.DEFAULT_CAP_DB
        cap.m_set_cap_db(-12.0)
        cap.m_restore_defaults()
        assert cap.m_get_cap_db() == LevelStageConstants.DEFAULT_CAP_DB
        assert (
            cap.m_set_smooth_ms(10.0) is True and cap.m_configure(StageTestConstants.RATE) is True
        )

    def test_silence_and_clipping_stay_finite(self) -> None:
        cap = StageFactory.cap()
        for edge in (
            np.zeros(StageTestConstants.BLOCK, np.float32),
            np.full(StageTestConstants.BLOCK, StageTestConstants.HUGE, np.float32),
        ):
            buf = edge.copy()
            cap.m_process_inplace(buf, StageTestConstants.BLOCK)
            assert (
                np.isfinite(buf).all()
                and float(np.max(np.abs(buf))) <= LevelStageConstants.SAFETY_LIMIT
            )


class TestHeadroomMeter:
    """Headroom math."""

    def test_headroom_values(self) -> None:
        half = np.full(StageTestConstants.BLOCK, 0.5, dtype=np.float32)
        assert (
            abs(
                HeadroomMeter.s_HeadroomDb(half, StageTestConstants.BLOCK)
                - StageTestConstants.HALF_PEAK_HEADROOM_DB
            )
            < 1e-3
        )
        full = np.ones(StageTestConstants.BLOCK, dtype=np.float32)
        assert abs(HeadroomMeter.s_HeadroomDb(full, StageTestConstants.BLOCK)) < 1e-9
        silence = np.zeros(StageTestConstants.BLOCK, dtype=np.float32)
        assert math.isfinite(HeadroomMeter.s_HeadroomDb(silence, StageTestConstants.BLOCK))
