"""Level measurement and gains of DenoiseStreamAligner."""

import numpy as np

from src.dsp_math import DspUnitConverter, LevelMeter, OnePoleSmoother
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


def Denoise_Reduction_Db(dry: np.ndarray, out: np.ndarray, previous: float) -> float:
    """Return how much quieter the output is than the microphone, smoothed; 0 to 60 dB."""
    try:
        power_in = LevelMeter.s_MeanSquare(dry, dry.shape[0])
        if power_in < DenoiseConstants.MIN_POWER:
            return previous
        power_out = max(
            LevelMeter.s_MeanSquare(out, out.shape[0]), DenoiseConstants.MIN_POWER * power_in
        )
        reduction = float(DspUnitConverter.s_PowerRatioToDb(power_in / power_out))
        reduction = max(0.0, min(DenoiseConstants.MAX_LIMIT_DB, reduction))
        return OnePoleSmoother.s_Blend(previous, reduction, DenoiseConstants.REDUCTION_SMOOTH)
    except Exception:
        return previous
    finally:
        pass


def Denoise_Dry_Gain(limit_db: float) -> float:
    """Return how much microphone stays: 10^(-limit/20), and nothing at the maximum."""
    try:
        if limit_db >= DenoiseConstants.MAX_LIMIT_DB:
            return 0.0
        return float(DspUnitConverter.s_DbToLinear(-limit_db))
    except Exception:
        return 0.0
    finally:
        pass
