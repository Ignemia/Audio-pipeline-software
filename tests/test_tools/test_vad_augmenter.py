"""VadAugmenter: reproducible, length-preserving transforms with the documented effects."""

import numpy as np

from tools.vad_training.vad_augmenter import VadAugmenter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class TestVadAugmenter:
    """Every transform draws only from the supplied Generator."""

    @staticmethod
    def c_Tone() -> np.ndarray:
        """0.5 s 440 Hz tone at 16 kHz."""
        try:
            t = np.arange(8000) / 16000.0
            return (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
        except Exception:
            raise
        finally:
            pass

    def test_same_seed_same_output_and_length(self) -> None:
        """Identical generators give identical audio of unchanged length."""
        try:
            aug, clean = VadAugmenter(), self.c_Tone()
            noise = np.random.default_rng(1).standard_normal(4000).astype(np.float32)
            a = aug.m_augment(clean, np.random.default_rng(9), noise)
            b = aug.m_augment(clean, np.random.default_rng(9), noise)
            assert a.shape == clean.shape and np.array_equal(a, b)
            assert np.max(np.abs(a)) <= 1.0 and np.isfinite(a).all()
        except Exception:
            raise
        finally:
            pass

    def test_noise_mix_hits_requested_snr(self) -> None:
        """The mixed noise power matches the requested SNR within 0.5 dB."""
        try:
            aug, clean = VadAugmenter(), self.c_Tone().astype(np.float64)
            noise = np.random.default_rng(2).standard_normal(8000)
            mixed = aug.m_mix_noise(clean, noise, 10.0, np.random.default_rng(3))
            residual = mixed - clean
            snr = 10 * np.log10(np.mean(clean**2) / np.mean(residual**2))
            assert abs(snr - 10.0) < 0.5
        except Exception:
            raise
        finally:
            pass

    def test_reverb_keeps_the_voice_stronger_than_the_tail(self) -> None:
        """KD-029: the direct sound is DRR_MIN_DB to DRR_MAX_DB above the tail, for every seed."""
        try:
            aug = VadAugmenter()
            impulse = np.zeros(16000)
            impulse[0] = 1.0
            ratios = []
            for seed in range(50):
                wet = aug.m_apply_rir(impulse, np.random.default_rng(seed))
                ratios.append(10 * np.log10(wet[0] ** 2 / np.sum(wet[1:] ** 2)))
            low, high = VadTrainingConstants.DRR_MIN_DB, VadTrainingConstants.DRR_MAX_DB
            assert min(ratios) >= low - 0.1 and max(ratios) <= high + 0.1
            assert max(ratios) - min(ratios) > 0.5 * (high - low)
        except Exception:
            raise
        finally:
            pass

    def test_band_limit_removes_high_frequencies(self) -> None:
        """A 6 kHz tone vanishes after a 4 kHz band limit; a 1 kHz tone survives."""
        try:
            aug = VadAugmenter()
            t = np.arange(8000) / 16000.0
            high = np.sin(2 * np.pi * 6000 * t)
            low = np.sin(2 * np.pi * 1000 * t)
            assert np.mean(aug.m_band_limit(high, 4000.0) ** 2) < 1e-6
            assert np.mean(aug.m_band_limit(low, 4000.0) ** 2) > 0.4
        except Exception:
            raise
        finally:
            pass

    def test_whisper_keeps_the_envelope_and_pitch_shift_changes_length(self) -> None:
        """Whisper follows the clip's loudness envelope but not its waveform; +4 st shortens it."""
        try:
            aug = VadAugmenter()
            rng = np.random.default_rng(4)
            clean = (0.3 * rng.standard_normal(8000)).astype(np.float32)
            clean[:4000] *= 0.05
            whisper = aug.m_make_whisper(clean, np.random.default_rng(5))
            assert whisper.shape == clean.shape and np.isfinite(whisper).all()
            assert abs(float(np.corrcoef(whisper, clean)[0, 1])) < 0.5
            loud = float(np.sqrt(np.mean(whisper[4000:] ** 2)))
            quiet = float(np.sqrt(np.mean(whisper[:4000] ** 2)))
            assert loud > 3.0 * quiet
            shifted = aug.m_pitch_shift(clean, 4.0)
            assert shifted.shape[0] < clean.shape[0]
        except Exception:
            raise
        finally:
            pass

    def test_noise_excerpt_is_never_silent(self) -> None:
        """KD-059: a noise clip with long pauses still reaches the requested SNR every time."""
        try:
            aug = VadAugmenter()
            t = np.arange(2 * 16000) / 16000.0
            clean = 0.3 * np.sin(2.0 * np.pi * 200.0 * t)
            noise = np.zeros(10 * 16000, dtype=np.float32)
            noise[:800] = np.random.default_rng(1).standard_normal(800).astype(np.float32) * 0.1
            for seed in range(200):
                mixed = aug.m_mix_noise(clean, noise, 0.0, np.random.default_rng(seed))
                snr = 10.0 * np.log10(np.mean(clean**2) / np.mean((mixed - clean) ** 2))
                assert abs(snr) < 0.1, seed
        except Exception:
            raise
        finally:
            pass
