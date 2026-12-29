"""The sine that test signals are made of."""

import numpy as np


class ToneGenerator:
    """One formula for every test tone."""

    @staticmethod
    def s_Sine(
        freq_hz: float,
        count: int,
        rate: int,
        amp: float = 1.0,
        phase: float = 0.0,
        first: int = 0,
    ) -> np.ndarray:
        """Return count float64 samples of amp * sin(2 pi freq_hz t + phase).

        t starts at sample number first, so that blocks of one tone join without a step.
        """
        try:
            time_s = np.arange(first, first + count, dtype=np.float64) / rate
            return amp * np.sin(2.0 * np.pi * freq_hz * time_s + phase)
        except Exception:
            raise
        finally:
            pass
