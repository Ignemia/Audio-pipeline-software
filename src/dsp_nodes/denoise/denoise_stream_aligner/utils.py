"""Level measurement of DenoiseStreamAligner."""

import numpy as np

from src.dsp_math import DspUnitConverter, LevelMeter, OnePoleSmoother
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C


def Denoise_Reduction_Db(dry: np.ndarray, out: np.ndarray, previous: float) -> float:
    """Return how much quieter the output is than the microphone, smoothed; 0 to 60 dB."""
    try:
        power_in = LevelMeter.s_MeanSquare(dry, dry.shape[0])
        if power_in < C.MIN_POWER:
            return previous
        power_out = max(LevelMeter.s_MeanSquare(out, out.shape[0]), C.MIN_POWER * power_in)
        reduction = float(DspUnitConverter.s_PowerRatioToDb(power_in / power_out))
        reduction = max(0.0, min(C.MAX_LIMIT_DB, reduction))
        return OnePoleSmoother.s_Blend(previous, reduction, C.REDUCTION_SMOOTH)
    except Exception:
        return previous
    finally:
        pass
