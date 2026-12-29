"""Seeded VAD augmentation: noise, RIR, gain, clipping, clicks, band limit, pitch, whisper."""

import numpy as np

from src.dsp_math import DspUnitConverter, FftEngine, LevelMeter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadAugmenter:
    """Every transform draws only from the supplied Generator, so items are reproducible."""

    def m_augment(
        self,
        clean: np.ndarray,
        rng: np.random.Generator,
        noise: np.ndarray | None = None,
        snr_db: float | None = None,
    ) -> np.ndarray:
        """Return one augmented copy of clean (same length); snr_db None draws a random SNR."""
        try:
            recipe = VadTrainingConstants
            x = clean.astype(np.float64)
            if rng.random() < recipe.RIR_PROBABILITY:
                x = self.m_apply_rir(x, rng)
            x = x / (float(np.max(np.abs(x))) + recipe.AUGMENT_FLOOR) * recipe.REFERENCE_PEAK
            gain_db = rng.uniform(-recipe.GAIN_DB_MAX, recipe.GAIN_DB_UP_MAX)
            x = x * DspUnitConverter.s_DbToLinear(gain_db)
            if noise is not None and noise.shape[0] > 0:
                low, high = recipe.SNR_DB_MIN, recipe.SNR_DB_MAX
                drawn = rng.uniform(low, high)
                x = self.m_mix_noise(x, noise, drawn if snr_db is None else snr_db, rng)
            if rng.random() < recipe.BAND_LIMIT_PROBABILITY:
                nyquist_hz = recipe.SAMPLE_RATE / 2.0
                x = self.m_band_limit(x, rng.uniform(recipe.BAND_LIMIT_MIN_HZ, nyquist_hz))
            if rng.random() < recipe.CLICK_PROBABILITY:
                x = self.m_add_clicks(x, rng)
            if rng.random() < recipe.CLIP_PROBABILITY:
                drive_db = rng.uniform(0.0, recipe.CLIP_DB_MAX)
                drive = DspUnitConverter.s_DbToLinear(drive_db)
                x = np.clip(x * drive, -1.0, 1.0)
            return np.clip(x, -1.0, 1.0).astype(np.float32)
        except Exception:
            return clean.astype(np.float32)
        finally:
            pass

    def m_mix_noise(
        self, x: np.ndarray, noise: np.ndarray, snr_db: float, rng: np.random.Generator
    ) -> np.ndarray:
        """Add a looped noise excerpt scaled to the requested SNR against x.

        Silent excerpts are drawn again; the last resort starts at the loudest sample (KD-059).
        """
        try:
            recipe = VadTrainingConstants
            reps = int(np.ceil(x.shape[0] / noise.shape[0]))
            looped = np.tile(noise.astype(np.float64), reps + 1)
            starts = rng.integers(0, noise.shape[0], size=recipe.NOISE_DRAWS)
            tiled = looped[:0]
            for start in (*starts, int(np.argmax(np.abs(noise)))):
                tiled = looped[int(start) : int(start) + x.shape[0]]
                if LevelMeter.s_Power(tiled, np.float64) > 10.0 * recipe.AUGMENT_FLOOR:
                    break
            p_x = LevelMeter.s_Power(x, np.float64) + recipe.AUGMENT_FLOOR
            p_n = LevelMeter.s_Power(tiled, np.float64) + recipe.AUGMENT_FLOOR
            return x + tiled * np.sqrt(p_x / p_n) * DspUnitConverter.s_DbToLinear(-snr_db)
        except Exception:
            return x
        finally:
            pass

    def m_apply_rir(self, x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Convolve with a direct path at t = 0 plus a decaying noise tail at a random DRR."""
        try:
            recipe = VadTrainingConstants
            rt60 = rng.uniform(recipe.RT60_MIN_S, recipe.RT60_MAX_S)
            n = int(rt60 * recipe.SAMPLE_RATE)
            t = np.arange(n) / recipe.SAMPLE_RATE
            tail = DspUnitConverter.s_ExponentialDecay(t, rt60 / recipe.T60_NEPERS)
            rir = rng.standard_normal(n) * tail
            rir[0] = 0.0
            drr_db = rng.uniform(recipe.DRR_MIN_DB, recipe.DRR_MAX_DB)
            energy = LevelMeter.s_Energy(rir)
            rir *= DspUnitConverter.s_DbToLinear(-drr_db) / np.sqrt(energy + recipe.AUGMENT_FLOOR)
            rir[0] = 1.0
            size = x.shape[0] + n
            spectrum = FftEngine.s_Rfft(x, size) * FftEngine.s_Rfft(rir, size)
            wet = FftEngine.s_Irfft(spectrum, size)[: x.shape[0]]
            dry_power = LevelMeter.s_Power(x, np.float64) + recipe.AUGMENT_FLOOR
            scale = dry_power / (LevelMeter.s_Power(wet, np.float64) + recipe.AUGMENT_FLOOR)
            return wet * np.sqrt(scale)
        except Exception:
            return x
        finally:
            pass

    def m_band_limit(self, x: np.ndarray, cutoff_hz: float) -> np.ndarray:
        """Brick-wall low-pass (telephone-like bandwidth) in the FFT domain."""
        try:
            spec = FftEngine.s_Rfft(x)
            freqs = np.arange(spec.shape[0]) * VadTrainingConstants.SAMPLE_RATE / x.shape[0]
            spec[freqs > cutoff_hz] = 0.0
            return FftEngine.s_Irfft(spec, x.shape[0])
        except Exception:
            return x
        finally:
            pass

    def m_add_clicks(self, x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Add a few short decaying clicks such as keyboard or mouse noise."""
        try:
            recipe = VadTrainingConstants
            out = x.copy()
            peak = float(np.max(np.abs(x))) + recipe.AUGMENT_FLOOR
            count = rng.integers(recipe.CLICK_COUNT_MIN, recipe.CLICK_COUNT_MAX + 1)
            for _ in range(int(count)):
                duration_s = rng.uniform(recipe.CLICK_MIN_S, recipe.CLICK_MAX_S)
                length = int(duration_s * recipe.SAMPLE_RATE)
                if length >= out.shape[0]:
                    continue
                at = int(rng.integers(0, out.shape[0] - length))
                decay = length / recipe.CLICK_DECAY_PARTS
                fade = DspUnitConverter.s_ExponentialDecay(np.arange(length), decay)
                burst = rng.standard_normal(length) * fade
                loudness = rng.uniform(recipe.CLICK_PEAK_MIN, recipe.CLICK_PEAK_MAX)
                out[at : at + length] += burst * peak * loudness
            return out
        except Exception:
            return x
        finally:
            pass

    def m_pitch_shift(self, clean: np.ndarray, semitones: float) -> np.ndarray:
        """Resample-based pitch (and tempo) shift; apply to clean audio BEFORE labelling."""
        try:
            limit = VadTrainingConstants.SEMITONE_MAX
            factor = 2.0 ** (float(np.clip(semitones, -limit, limit)) / 12.0)
            src = np.arange(0.0, clean.shape[0] - 1.0, factor)
            return np.interp(src, np.arange(clean.shape[0]), clean).astype(np.float32)
        except Exception:
            return clean
        finally:
            pass

    def m_make_whisper(self, clean: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """Synthetic whisper: random-phase spectrum of the clip shaped by its own envelope."""
        try:
            recipe = VadTrainingConstants
            x = clean.astype(np.float64)
            spec = FftEngine.s_Rfft(x)
            phase = np.exp(2j * np.pi * rng.random(spec.shape[0]))
            noise = FftEngine.s_Irfft(np.abs(spec) * phase, x.shape[0])
            win = max(1, int(recipe.ENVELOPE_WINDOW_S * recipe.SAMPLE_RATE))
            kernel = np.ones(win) / win
            env = np.convolve(np.abs(x), kernel, mode="same")
            shaped = noise / (np.max(np.abs(noise)) + recipe.AUGMENT_FLOOR) * env
            peak = float(np.max(np.abs(shaped))) + recipe.AUGMENT_FLOOR
            level = float(np.max(np.abs(x))) / peak
            return (shaped * level * recipe.WHISPER_PEAK_RATIO).astype(np.float32)
        except Exception:
            return clean
        finally:
            pass
