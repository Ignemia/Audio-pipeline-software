"""ITU-R BS.1770-4/5 K-weighting filter design."""

import math

import numpy as np

from src.dsp_math.dsp_constants import DspConstants
from src.dsp_math.dsp_unit_converter import DspUnitConverter


class KWeightingSosDesigner:
    """Designs the shelf and the high-pass of the K-weighting for any sample rate."""

    STAGE1_F0_HZ: float = 1681.974450955533
    STAGE1_GAIN_DB: float = 3.999843853973347
    STAGE1_Q: float = 0.7071752369554196
    STAGE1_VB_EXP: float = 0.4996667741545416
    STAGE2_F0_HZ: float = 38.13547087602444
    STAGE2_Q: float = 0.5003270373238773

    @staticmethod
    def s_KWeightingSos(sample_rate: int) -> np.ndarray:
        """Compute bilinear K-weighting SOS matrix for sample_rate."""
        try:
            # BS.1770 bilinear names: fs = rate, k1/k2 = tan(pi * f0 / fs) of stage 1 and 2,
            # vh/vb = high and band gain of the stage 1 shelf.
            fs = float(sample_rate)
            k1 = math.tan(math.pi * KWeightingSosDesigner.STAGE1_F0_HZ / fs)
            vh = DspUnitConverter.s_DbToLinear(KWeightingSosDesigner.STAGE1_GAIN_DB)
            vb = math.pow(vh, KWeightingSosDesigner.STAGE1_VB_EXP)
            k1_sq = k1 * k1
            k1_q = k1 / KWeightingSosDesigner.STAGE1_Q
            a0_1 = DspConstants.UNITY + k1_q + k1_sq
            b0_1 = (vh + vb * k1_q + k1_sq) / a0_1
            b1_1 = 2.0 * (k1_sq - vh) / a0_1
            b2_1 = (vh - vb * k1_q + k1_sq) / a0_1
            a1_1 = 2.0 * (k1_sq - DspConstants.UNITY) / a0_1
            a2_1 = (DspConstants.UNITY - k1_q + k1_sq) / a0_1
            k2 = math.tan(math.pi * KWeightingSosDesigner.STAGE2_F0_HZ / fs)
            k2_sq = k2 * k2
            k2_q = k2 / KWeightingSosDesigner.STAGE2_Q
            a0_2 = DspConstants.UNITY + k2_q + k2_sq
            b0_2 = DspConstants.UNITY
            b1_2 = -2.0
            b2_2 = DspConstants.UNITY
            a1_2 = 2.0 * (k2_sq - DspConstants.UNITY) / a0_2
            a2_2 = (DspConstants.UNITY - k2_q + k2_sq) / a0_2
            return np.array(
                [
                    [b0_1, b1_1, b2_1, DspConstants.UNITY, a1_1, a2_1],
                    [b0_2, b1_2, b2_2, DspConstants.UNITY, a1_2, a2_2],
                ],
                dtype=np.float64,
            )
        except Exception as exc:
            raise RuntimeError("KWeightingSosDesigner.s_KWeightingSos failed") from exc
        finally:
            pass
