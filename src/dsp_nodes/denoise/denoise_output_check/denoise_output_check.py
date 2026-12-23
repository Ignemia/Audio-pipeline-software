"""Compares a model on a new kind of chip with the same model on the processor."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants
from src.dsp_math import DspUnitConverter, LevelMeter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class DenoiseOutputCheck:
    """NPUs calculate with fewer digits; some turn quiet speech into silence without an error."""

    @staticmethod
    def s_TestSignal() -> np.ndarray:
        """Return a voice-like sound: a gliding tone with overtones, in syllables."""
        try:
            rate = InferenceConstants.SAMPLE_RATE
            count = DenoiseConstants.OUTPUT_CHECK_HOPS * InferenceConstants.HOP_SAMPLES
            seconds = np.arange(count, dtype=np.float64) / rate
            glide = np.sin(2.0 * np.pi * DenoiseConstants.OUTPUT_CHECK_GLIDE_HZ * seconds)
            swing = DenoiseConstants.OUTPUT_CHECK_PITCH_SWING_HZ * glide
            pitch = DenoiseConstants.OUTPUT_CHECK_PITCH_HZ + swing
            phase = 2.0 * np.pi * np.cumsum(pitch) / rate
            voice = np.zeros(count)
            for harmonic in range(1, DenoiseConstants.OUTPUT_CHECK_HARMONICS + 1):
                voice += np.sin(harmonic * phase) / harmonic
            beat = 2.0 * np.pi * DenoiseConstants.OUTPUT_CHECK_SYLLABLE_HZ * seconds
            syllables = 0.5 - 0.5 * np.cos(beat)
            noise = np.random.default_rng(0).standard_normal(count)
            hiss = noise * DenoiseConstants.OUTPUT_CHECK_HISS_LEVEL
            return voice / np.max(np.abs(voice)) * syllables + hiss
        except Exception as exc:
            raise RuntimeError("Output check signal failed") from exc
        finally:
            pass

    @staticmethod
    def c_Run(engine: DenoiseEngine, signal: np.ndarray) -> np.ndarray | None:
        """Return what the engine makes of the signal; None when a block fails."""
        try:
            engine.m_reset()
            hop = InferenceConstants.HOP_SAMPLES
            result = np.zeros_like(signal)
            for start in range(0, signal.size, hop):
                end = start + hop
                if not engine.m_process_hop(signal[start:end], result[start:end]):
                    return None
            return result if np.isfinite(result).all() else None
        except Exception:
            return None
        finally:
            engine.m_reset()

    @staticmethod
    def s_IsAlike(result: np.ndarray, expected: np.ndarray) -> bool:
        """Return True when the difference is far below the expected sound."""
        try:
            wanted = LevelMeter.s_MeanSquare(expected.astype(np.float64), expected.size)
            if wanted <= DenoiseConstants.OUTPUT_CHECK_MIN_POWER:
                return True  # the model itself removes this sound: nothing to compare
            error = LevelMeter.s_MeanSquare(result.astype(np.float64) - expected, expected.size)
            ratio = wanted / max(error, DenoiseConstants.OUTPUT_CHECK_ERROR_FLOOR)
            ratio_db = float(DspUnitConverter.s_PowerRatioToDb(ratio))
            return ratio_db >= DenoiseConstants.OUTPUT_CHECK_MIN_SNR_DB
        except Exception:
            return False
        finally:
            pass

    def m_matches(self, engine: DenoiseEngine, reference: DenoiseEngine) -> ServiceResult[bool]:
        """Run normal and very quiet speech through both."""
        try:
            signal = DenoiseOutputCheck.s_TestSignal()
            for level_db in DenoiseConstants.OUTPUT_CHECK_LEVELS_DB:
                gain = float(DspUnitConverter.s_DbToLinear(level_db))
                block = (signal * gain).astype(np.float32)
                expected = DenoiseOutputCheck.c_Run(reference, block)
                result = DenoiseOutputCheck.c_Run(engine, block)
                if expected is None or result is None:
                    return ServiceResult.s_Err(
                        DenoiseConstants.MSG_WRONG_OUTPUT, StatusCode.ERROR, False
                    )
                if not DenoiseOutputCheck.s_IsAlike(result, expected):
                    return ServiceResult.s_Err(
                        DenoiseConstants.MSG_WRONG_OUTPUT, StatusCode.ERROR, False
                    )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
