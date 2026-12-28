"""Headroom measurement from a block's peak."""

import numpy as np

from src.dsp_math import DspPrimitiveConstants, DspUnitConverter, LevelMeter


class HeadroomMeter:
    """Headroom in dB below full scale."""

    @staticmethod
    def s_HeadroomDb(audio_buffer: np.ndarray, sample_count: int) -> float:
        """Return -20*log10(max(peak, epsilon)) for audio_buffer[:sample_count]."""
        try:
            if audio_buffer is None or sample_count <= 0:
                return -DspUnitConverter.s_LinearToDb(DspPrimitiveConstants.EPSILON)
            peak = LevelMeter.s_Peak(audio_buffer[:sample_count])
            return -DspUnitConverter.s_LinearToDb(max(peak, DspPrimitiveConstants.EPSILON))
        except Exception as exc:
            raise ValueError(f"No headroom for {sample_count!r} samples") from exc
        finally:
            pass
