"""Unit tests for the shared dsp_math library classes and the no-ad-hoc-math guard (refactor stage
S2).
"""

import ast
import math
from pathlib import Path

import numpy as np
from scipy import signal

from src.dsp_math import (
    BiquadDesigner,
    BiquadSosCascade,
    DspConstants,
    DspUnitConverter,
    FftEngine,
    FilterKind,
    LevelMeter,
    OnePoleSmoother,
    SubWindowMinimum,
    WindowFactory,
)


class MathTestConstants:
    """Geometry and tolerances shared by dsp_math tests."""

    RATE: int = 48000
    N: int = 4096
    FC_HZ: float = 1000.0
    ORDER: int = 4
    HALF_POWER_DB: float = -3.0103
    DB_TOL: float = 0.05
    FFT_N: int = 512
    SUBWIN: int = 4
    BINS: int = 8
    FORBIDDEN_CALLS: tuple = (
        "math.log10",
        "np.log10",
        "np.fft.rfft",
        "np.fft.irfft",
        "signal.butter",
        "np.hanning",
    )
    GUARDED_DIRS: tuple = ("src/dsp_nodes", "src/dsp", "src/audio", "src/visualizer", "src/dsp_cli")


class TestUnitConverterAdditions:
    """New converter helpers used by gate, AEC, telemetry and recorder."""

    def test_linear_to_db_floor_and_epsilon_policy(self) -> None:
        assert abs(DspUnitConverter.s_LinearToDb(0.5, -120.0) - 20.0 * math.log10(0.5)) < 1e-12
        assert DspUnitConverter.s_LinearToDb(0.0, -120.0) == -120.0
        assert DspUnitConverter.s_LinearToDb(-0.5, -120.0) == DspUnitConverter.s_LinearToDb(
            0.5, -120.0
        )

    def test_power_ratio_to_db(self) -> None:
        assert abs(DspUnitConverter.s_PowerRatioToDb(100.0) - 20.0) < 1e-9
        assert DspUnitConverter.s_PowerRatioToDb(0.5, DspConstants.UNITY) == 0.0
        assert math.isfinite(DspUnitConverter.s_PowerRatioToDb(0.0))

    def test_amp_and_power_to_db_into_clip_and_stay_finite(self) -> None:
        work = np.array([0.0, 0.5, 1.0, -2.0], dtype=np.float32)
        out = np.zeros(4, dtype=np.float32)
        DspUnitConverter.s_AmpToDbInto(work, out, 1e-12, -120.0, 0.0)
        assert np.isfinite(out).all()
        assert out[0] == -120.0 and out[2] == 0.0 and out[3] == 0.0
        power = np.array([0.0, 0.25, 4.0], dtype=np.float64)
        DspUnitConverter.s_PowerToDbInto(power, 1e-12, -120.0, 0.0)
        assert np.isfinite(power).all()
        assert power[0] == -120.0 and abs(power[1] - (-6.0206)) < 1e-3 and power[2] == 0.0

    def test_db_to_linear_into_float32_and_float64(self) -> None:
        db = np.array([-120.0, -20.0, -6.0205999, 0.0, 6.0205999], dtype=np.float64)
        out32 = np.zeros(5, dtype=np.float32)
        out64 = np.zeros(5, dtype=np.float64)
        assert DspUnitConverter.s_DbToLinearInto(db, out32) is True
        assert DspUnitConverter.s_DbToLinearInto(db, out64) is True
        expected = np.array([1e-6, 0.1, 0.5, 1.0, 2.0], dtype=np.float64)
        np.testing.assert_allclose(out32, expected, rtol=1e-5, atol=1e-6)
        np.testing.assert_allclose(out64, expected, rtol=1e-6, atol=1e-7)


class TestLevelMeter:
    """One RMS/peak implementation."""

    def test_full_scale_sine_is_minus_three_db(self) -> None:
        t = np.arange(MathTestConstants.N) / MathTestConstants.RATE
        sine = np.sin(2.0 * math.pi * 1000.0 * t).astype(np.float32)
        assert (
            abs(LevelMeter.s_RmsDbfs(sine) - MathTestConstants.HALF_POWER_DB)
            < MathTestConstants.DB_TOL
        )
        assert abs(LevelMeter.s_Peak(sine) - 1.0) < 1e-3

    def test_silence_and_per_channel(self) -> None:
        zeros = np.zeros(256, dtype=np.float32)
        empty = np.zeros(0, dtype=np.float32)
        assert LevelMeter.s_Rms(zeros) == 0.0
        assert LevelMeter.s_RmsDbfs(zeros) == DspUnitConverter.s_LinearToDb(0.0)
        assert LevelMeter.s_PeakDbfs(empty) == -120.0
        assert LevelMeter.s_RmsDbfs(empty) == -120.0
        half = np.full(64, 0.5, dtype=np.float32)
        assert abs(LevelMeter.s_PeakDbfs(half) - (-6.0206)) < 1e-2
        stereo = np.stack([np.ones(64, np.float32), np.zeros(64, np.float32)], axis=1)
        per = LevelMeter.s_RmsPerChannel(stereo)
        assert per.shape == (2,) and per[0] == 1.0 and per[1] == 0.0


class TestOnePoleSmoother:
    """Stateless blend equals the legacy inline expression."""

    def test_scalar_and_array_blend(self) -> None:
        assert OnePoleSmoother.s_Blend(1.0, 0.0, 0.75) == 0.75
        prev = np.array([1.0, 2.0], dtype=np.float32)
        new = np.array([0.0, 4.0], dtype=np.float32)
        np.testing.assert_allclose(OnePoleSmoother.s_Blend(prev, new, 0.5), [0.5, 3.0])

    def test_converges_to_target(self) -> None:
        y = 0.0
        for _ in range(200):
            y = OnePoleSmoother.s_Blend(y, 1.0, 0.9)
        assert abs(y - 1.0) < 1e-6


class TestFftAndWindow:
    """FFT wrapper and periodic Hann."""

    def test_roundtrip_identity(self) -> None:
        x = np.random.default_rng(1).normal(size=MathTestConstants.FFT_N).astype(np.float32)
        y = FftEngine.s_Irfft(
            FftEngine.s_Rfft(x, n=MathTestConstants.FFT_N), n=MathTestConstants.FFT_N
        )
        np.testing.assert_allclose(y, x, atol=1e-5)

    def test_periodic_hann_is_cola_at_half_overlap(self) -> None:
        w = WindowFactory.s_HannPeriodic(MathTestConstants.FFT_N)
        half = MathTestConstants.FFT_N // 2
        np.testing.assert_allclose(w[:half] + w[half:], np.ones(half), atol=1e-12)


class TestBiquadDesigner:
    """Butterworth design equals scipy and has -3 dB at cutoff."""

    def test_matches_scipy_and_half_power_at_cutoff(self) -> None:
        nyq = MathTestConstants.RATE / 2.0
        wn = MathTestConstants.FC_HZ / nyq
        sos = BiquadDesigner.s_ButterSos(FilterKind.LOWPASS, MathTestConstants.ORDER, wn)
        np.testing.assert_array_equal(
            sos, signal.butter(MathTestConstants.ORDER, wn, btype="lowpass", output="sos")
        )
        _, h = signal.sosfreqz(sos, worN=[MathTestConstants.FC_HZ], fs=MathTestConstants.RATE)
        h_arr = np.asarray(h)
        assert (
            abs(20.0 * math.log10(abs(h_arr[0])) - MathTestConstants.HALF_POWER_DB)
            < MathTestConstants.DB_TOL
        )

    def test_highpass_blocks_dc_through_cascade(self) -> None:
        wn = MathTestConstants.FC_HZ / (MathTestConstants.RATE / 2.0)
        cascade = BiquadSosCascade()
        cascade.m_set_sos(
            BiquadDesigner.s_ButterSos(FilterKind.HIGHPASS, MathTestConstants.ORDER, wn)
        )
        out = np.zeros(MathTestConstants.N, dtype=np.float32)
        cascade.m_process_into(np.ones(MathTestConstants.N, dtype=np.float32), out)
        assert abs(float(out[-1])) < 1e-3


class TestSubWindowMinimum:
    """Two-buffer sliding minimum behaviour."""

    def test_tracks_floor_and_forgets_old_minimum(self) -> None:
        tracker = SubWindowMinimum(MathTestConstants.BINS)
        low = np.full(MathTestConstants.BINS, 1.0, dtype=np.float32)
        high = np.full(MathTestConstants.BINS, 5.0, dtype=np.float32)
        tracker.m_prime(low)
        for _ in range(MathTestConstants.SUBWIN - 1):
            tracker.m_update(low, MathTestConstants.SUBWIN)
        assert np.all(tracker.m_get_minimum() == 1.0)
        for _ in range(MathTestConstants.SUBWIN * 3):
            tracker.m_update(high, MathTestConstants.SUBWIN)
        assert np.all(tracker.m_get_minimum() == 5.0)

    def test_reset_and_configure(self) -> None:
        tracker = SubWindowMinimum(MathTestConstants.BINS)
        tracker.m_prime(np.ones(MathTestConstants.BINS, dtype=np.float32))
        assert tracker.m_reset() is True
        assert np.all(tracker.m_get_minimum() == 0.0)
        assert tracker.m_configure(MathTestConstants.BINS * 2) is True
        assert tracker.m_get_minimum().shape == (MathTestConstants.BINS * 2,)


class TestNoAdHocMathGuard:
    """Raw log10, FFT, window and filter-design calls are allowed only inside dsp_math."""

    @classmethod
    def _call_names(cls, path: Path) -> list:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names: list = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                parts: list = []
                target = node.func
                while isinstance(target, ast.Attribute):
                    parts.append(target.attr)
                    target = target.value
                if isinstance(target, ast.Name):
                    parts.append(target.id)
                names.append(".".join(reversed(parts)))
        return names

    def test_no_forbidden_calls_outside_dsp_math(self) -> None:
        repo = Path(__file__).resolve().parents[2]
        offenders: list = []
        for rel in MathTestConstants.GUARDED_DIRS:
            for path in sorted((repo / rel).rglob("*.py")):
                for name in self._call_names(path):
                    if name in MathTestConstants.FORBIDDEN_CALLS:
                        offenders.append(f"{path.relative_to(repo)}:{name}")
        assert offenders == []
