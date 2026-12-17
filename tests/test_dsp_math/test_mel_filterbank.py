"""MelFilterbank against an independent reference implementation (T-13002-02)."""

import math

import numpy as np

from src.dsp_math import MelFilterbank

RATE = 16000
N_FFT = 512
N_MELS = 64
F_MIN = 50.0
F_MAX = 8000.0


class TestMelFilterbank:
    """Geometry, reference parity and the floor for digital silence."""

    @staticmethod
    def c_Reference(frame: np.ndarray) -> np.ndarray:
        """Direct (loop) HTK log-mel: DFT power per bin, triangles evaluated per bin."""
        try:
            window = 0.5 - 0.5 * np.cos(2.0 * math.pi * np.arange(N_FFT) / N_FFT)
            x = frame.astype(np.float64) * window
            bins = N_FFT // 2 + 1
            power = np.array(
                [
                    abs(np.sum(x * np.exp(-2j * math.pi * k * np.arange(N_FFT) / N_FFT))) ** 2
                    for k in range(bins)
                ]
            )

            def to_mel(hz: float) -> float:
                """HTK mel."""
                return 2595.0 * math.log10(1.0 + hz / 700.0)

            def to_hz(mel: float) -> float:
                """Inverse HTK mel."""
                return 700.0 * (10.0 ** (mel / 2595.0) - 1.0)

            edges = [
                to_hz(to_mel(F_MIN) + i * (to_mel(F_MAX) - to_mel(F_MIN)) / (N_MELS + 1))
                for i in range(N_MELS + 2)
            ]
            out = np.zeros(N_MELS)
            for m in range(N_MELS):
                lo, mid, hi = edges[m], edges[m + 1], edges[m + 2]
                total = 0.0
                for k in range(bins):
                    f = k * RATE / N_FFT
                    w = max(0.0, min((f - lo) / (mid - lo), (hi - f) / (hi - mid)))
                    total += w * power[k]
                out[m] = math.log(max(total, 1e-10))
            return out
        except Exception:
            raise
        finally:
            pass

    def test_matches_reference_on_fixed_frame(self) -> None:
        """A tone-plus-noise frame equals the loop reference (abs err <= 1e-4 in log domain)."""
        try:
            rng = np.random.default_rng(7)
            t = np.arange(N_FFT) / RATE
            tone = 0.3 * np.sin(2 * math.pi * 1200 * t)
            frame = (tone + 0.02 * rng.standard_normal(N_FFT)).astype(np.float32)
            out = np.zeros(N_MELS, dtype=np.float32)
            fb = MelFilterbank()
            assert fb.m_process_into(frame, out) is True
            ref = self.c_Reference(frame)
            assert float(np.max(np.abs(out - ref))) <= 1e-4
            assert int(np.argmax(out)) == int(np.argmax(ref))
        except Exception:
            raise
        finally:
            pass

    def test_geometry_and_silence_floor(self) -> None:
        """64 bands over 512-sample frames; digital silence maps to the log floor."""
        try:
            fb = MelFilterbank()
            assert fb.m_get_band_count() == 64 and fb.m_get_frame_length() == 512
            out = np.ones(64, dtype=np.float32)
            assert fb.m_process_into(np.zeros(512, dtype=np.float32), out) is True
            assert np.allclose(out, math.log(1e-10), atol=1e-4)
            assert fb.m_process_into(np.zeros(100, dtype=np.float32), out) is False
        except Exception:
            raise
        finally:
            pass

    def test_invalid_geometry_is_rejected(self) -> None:
        """f_max above Nyquist is a construction error."""
        try:
            raised = False
            try:
                MelFilterbank(f_max=9000.0)
            except RuntimeError:
                raised = True
            assert raised
        except Exception:
            raise
        finally:
            pass
