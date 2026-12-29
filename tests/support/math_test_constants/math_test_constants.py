"""Geometry and tolerances shared by dsp_math tests."""


class MathTestConstants:
    """Geometry and tolerances shared by dsp_math tests."""

    RATE: int = 48000
    N: int = 4096
    FC_HZ: float = 1000.0
    ORDER: int = 4
    HALF_POWER_DB: float = -3.0103
    DB_TOL: float = 0.05
    FFT_N: int = 512
    SUBWIN: int = 4
    BINS: int = 8
    FORBIDDEN_CALLS: tuple = (
        "math.log10",
        "np.log10",
        "np.fft.rfft",
        "np.fft.irfft",
        "signal.butter",
        "np.hanning",
        "np.fft.rfftfreq",
        "rfftfreq",
        "signal.firwin",
        "firwin",
        "signal.ellip",
        "ellip",
    )
    EXPONENTIAL_CALLS: tuple = ("math.exp", "np.exp")  # banned only as a decay, exp(-t)
    DECIBEL_BASE: float = 10.0  # 10 ** x converts decibels by hand
    GUARDED_ROOTS: tuple[str, ...] = ("src", "tools")
    LIBRARY_DIR: str = "src/dsp_math"
