"""M10 S4: HighPassSosDesigner closed-form Butterworth / dominant-stage-Q SOS builder."""

from typing import Any

import numpy as np
import pytest
from scipy import signal

from src.dsp_math import HighPassSosDesigner, SoftKneeCurve, SosResponseEvaluator
from tests.support.m10_hpf_test_constants import M10HpfTestConstants as K


class TestHighPassSosDesigner:
    """T-DES-01..07."""

    @staticmethod
    def c_MagDb(sos: np.ndarray, freqs: np.ndarray) -> np.ndarray:
        """Return |H| in dB of sos at freqs (Hz) at K.FS."""
        try:
            _, h = signal.sosfreqz(sos, worN=freqs, fs=K.FS)
            return 20.0 * np.log10(np.maximum(np.abs(h), 1e-300))
        except Exception:
            raise
        finally:
            pass

    def test_t_des_01_matches_scipy_butter(self) -> None:
        """T-DES-01: at neutral Q the (2,6) cascade matches scipy.signal.butter within 1e-6 dB."""
        try:
            freqs = np.geomspace(1.0, K.FS / 2.0 - 1.0, 2048)
            for order in K.ORDERS:
                for fc in K.CUTOFFS_HZ:
                    sos = HighPassSosDesigner.s_BuildSosMatrix(fc, order, K.BUTTERWORTH_Q, K.FS)
                    assert sos.shape == (2, 6) and sos.dtype == np.float64
                    ref = signal.butter(order, fc, "high", fs=K.FS, output="sos")
                    err = np.max(np.abs(self.c_MagDb(sos, freqs) - self.c_MagDb(ref, freqs)))
                    assert err < K.BUTTER_PARITY_DB, (order, fc, err)
        except Exception:
            raise
        finally:
            pass

    def test_t_des_02_minus_3db_at_cutoff_not_lr4(self) -> None:
        """T-DES-02: every order is -3.0103 dB at fc; a naive 2x Q0.707 cascade is -6.02 dB."""
        try:
            fc = np.array([K.DEFAULT_CUTOFF_HZ])
            for order in K.ORDERS:
                g = self.c_MagDb(
                    HighPassSosDesigner.s_BuildSosMatrix(
                        K.DEFAULT_CUTOFF_HZ, order, K.BUTTERWORTH_Q, K.FS
                    ),
                    fc,
                )
                assert abs(float(g[0]) - K.GAIN_AT_FC_DB) < 1e-3
            lr4 = np.vstack(
                [
                    HighPassSosDesigner.s_BuildSosMatrix(
                        K.DEFAULT_CUTOFF_HZ, 2, K.BUTTERWORTH_Q, K.FS
                    )[1]
                ]
                * 2
            )
            assert abs(float(self.c_MagDb(lr4, fc)[0]) - K.LR4_DROOP_DB) < 1e-3
        except Exception:
            raise
        finally:
            pass

    def test_t_des_03_gain_at_cutoff_equals_q(self) -> None:
        """T-DES-03: for N>=2, |H(fc)| = Q_eff (dominant-stage law) for Q in 0.5..2.0."""
        try:
            fc = np.array([K.DEFAULT_CUTOFF_HZ])
            for order in (2, 3, 4):
                for q in K.Q_SWEEP:
                    g = float(
                        self.c_MagDb(
                            HighPassSosDesigner.s_BuildSosMatrix(
                                K.DEFAULT_CUTOFF_HZ, order, q, K.FS
                            ),
                            fc,
                        )[0]
                    )
                    assert abs(g - 20.0 * np.log10(q)) < K.Q_LAW_TOL_DB + 1e-4, (order, q, g)
        except Exception:
            raise
        finally:
            pass

    def test_t_des_04_peak_bound_and_first_order_ignores_q(self) -> None:
        """T-DES-04: Q=2 peak is +6.29..+6.35 dB for N=2..4; N=1 response is independent of Q."""
        try:
            freqs = np.geomspace(10.0, 2000.0, 8192)
            for order in (2, 3, 4):
                peak = float(
                    np.max(
                        self.c_MagDb(
                            HighPassSosDesigner.s_BuildSosMatrix(
                                K.DEFAULT_CUTOFF_HZ, order, K.MAX_Q, K.FS
                            ),
                            freqs,
                        )
                    )
                )
                assert K.MIN_PEAK_Q2_DB <= peak <= K.MAX_PEAK_Q2_DB, (order, peak)
            a = HighPassSosDesigner.s_BuildSosMatrix(K.DEFAULT_CUTOFF_HZ, 1, K.MIN_Q, K.FS)
            b = HighPassSosDesigner.s_BuildSosMatrix(K.DEFAULT_CUTOFF_HZ, 1, K.MAX_Q, K.FS)
            assert np.array_equal(a, b)
        except Exception:
            raise
        finally:
            pass

    def test_t_des_05_stable_and_ordered(self) -> None:
        """T-DES-05: all poles inside the unit circle; dominant (higher-Q) section is last."""
        try:
            for order in K.ORDERS:
                for q in (K.MIN_Q, K.BUTTERWORTH_Q, K.MAX_Q):
                    sos = HighPassSosDesigner.s_BuildSosMatrix(K.MIN_CUTOFF_HZ, order, q, K.FS)
                    radii = [
                        float(np.max(np.abs(np.roots(row[3:]))))
                        if row[5] != 0.0 or row[4] != 0.0
                        else 0.0
                        for row in sos
                    ]
                    assert max(radii) < 1.0
                    assert radii[0] <= radii[1]
        except Exception:
            raise
        finally:
            pass

    def test_t_des_06_into_writes_preallocated_and_clamps(self) -> None:
        """T-DES-06: s_BuildSosMatrixInto fills a caller buffer; cutoff clamps to 0.45*fs."""
        try:
            buf = np.zeros((2, 6), dtype=np.float64)
            assert HighPassSosDesigner.s_BuildSosMatrixInto(
                K.DEFAULT_CUTOFF_HZ, 3, K.BUTTERWORTH_Q, K.FS, buf
            )
            assert np.array_equal(
                buf,
                HighPassSosDesigner.s_BuildSosMatrix(K.DEFAULT_CUTOFF_HZ, 3, K.BUTTERWORTH_Q, K.FS),
            )
            low_fs = 8000
            assert (
                HighPassSosDesigner.s_ClampCutoffHz(
                    5000.0, low_fs, K.MIN_CUTOFF_HZ, K.MAX_CUTOFF_HZ
                )
                <= 0.45 * low_fs
            )
            assert (
                HighPassSosDesigner.s_ClampCutoffHz(1.0, K.FS, K.MIN_CUTOFF_HZ, K.MAX_CUTOFF_HZ)
                == K.MIN_CUTOFF_HZ
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_clamp_or_knee_that_fails_raises(self) -> None:
        """Neither the lowest cutoff nor 0 dB of reduction stands in for a fault."""
        try:
            wrong: Any = "x"
            with pytest.raises(RuntimeError):
                HighPassSosDesigner.s_ClampCutoffHz(wrong, K.FS, 20.0, 400.0)
            with pytest.raises(RuntimeError):
                HighPassSosDesigner.s_ClampCutoffHz(80.0, wrong, 20.0, 400.0)
            with pytest.raises(RuntimeError):
                SoftKneeCurve.s_ReductionDb(-20.0, 4.0, 6.0, wrong)
        except Exception:
            raise
        finally:
            pass

    def test_t_des_07_evaluate_magnitude_matches_sosfreqz(self) -> None:
        """T-DES-07: s_MagnitudeDb of a designed matrix equals sosfreqz magnitude within 1e-9 dB."""
        try:
            sos = HighPassSosDesigner.s_BuildSosMatrix(K.DEFAULT_CUTOFF_HZ, 4, K.MAX_Q, K.FS)
            freqs = np.geomspace(K.MIN_CUTOFF_HZ, 20000.0, 512)
            got = SosResponseEvaluator.s_MagnitudeDb(sos, freqs, K.FS)
            assert np.max(np.abs(got - self.c_MagDb(sos, freqs))) < 1e-9
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("cutoff_hz", "order", "q_eff", "sample_rate"),
        [
            (80.0, 0, 0.707, 48000),
            (80.0, 5, 0.707, 48000),
            (80.0, 2, 0.0, 48000),
            (80.0, 2, -1.0, 48000),
            (0.0, 2, 0.707, 48000),
            (-10.0, 2, 0.707, 48000),
            (80.0, 2, 0.707, 0),
        ],
    )
    def test_refused_request_raises(
        self, cutoff_hz: float, order: int, q_eff: float, sample_rate: int
    ) -> None:
        """A bad order, Q, cutoff or rate leaves the buffer alone and gives no matrix."""
        try:
            buf = np.full((2, 6), 7.0, dtype=np.float64)
            assert not HighPassSosDesigner.s_BuildSosMatrixInto(
                cutoff_hz, order, q_eff, sample_rate, buf
            )
            assert np.all(buf == 7.0)
            with pytest.raises(RuntimeError):
                HighPassSosDesigner.s_BuildSosMatrix(cutoff_hz, order, q_eff, sample_rate)
        except Exception:
            raise
        finally:
            pass
