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
    # Banned by the last part of the resolved name, however the function was imported.
    FORBIDDEN_NAMES: frozenset[str] = frozenset(
        {
            "log10",
            "rfft",
            "irfft",
            "rfftfreq",
            "fftfreq",
            "butter",
            "firwin",
            "firwin2",
            "ellip",
            "cheby1",
            "cheby2",
            "bessel",
            "get_window",
            "hann",
            "hanning",
            "hamming",
            "blackman",
            "bartlett",
            "kaiser",
        }
    )
    # A call into one of these modules is banned whatever its name is.
    FORBIDDEN_MODULES: frozenset[str] = frozenset({"fft", "fftpack", "windows"})
    EXPONENTIAL_NAME: str = "exp"  # banned only as a decay, exp(-t)
    POWER_NAME: str = "power"  # np.power(10, x) is 10 ** x
    ROOT_NAME: str = "sqrt"  # the root of a mean of squares is an RMS
    MEAN_NAMES: frozenset[str] = frozenset({"mean", "average"})
    SUM_NAMES: frozenset[str] = frozenset({"sum", "dot", "vdot"})
    SQUARE_NAME: str = "square"
    ROOT_EXPONENT: float = 0.5
    DECIBEL_BASE: float = 10.0  # 10 ** x converts decibels by hand
    GUARDED_ROOTS: tuple[str, ...] = ("src", "tools")
    LIBRARY_DIR: str = "src/dsp_math"
