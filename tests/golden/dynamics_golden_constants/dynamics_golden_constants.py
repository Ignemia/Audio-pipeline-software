"""Case names, ceilings, and tolerances for appended compressor/limiter golden arrays."""

from src.dsp_nodes.compressor import CompressorTelemetryKeys
from tests.golden.golden_constants import GoldenConstants


class DynamicsGoldenConstants:
    """Case names, ceilings, and tolerances for the appended dynamics arrays."""

    COMP_CASES: tuple = (GoldenConstants.COMP_BASIC_CASE, GoldenConstants.COMP_ADV_CASE)
    LIMITER_CASES: tuple = (
        GoldenConstants.LIMITER_FAST_CASE,
        GoldenConstants.LIMITER_SMOOTH_CASE,
    )
    LIMITER_CEILING_DB: tuple = (
        GoldenConstants.LIMITER_FAST_CEILING_DB,
        GoldenConstants.LIMITER_SMOOTH_CEILING_DB,
    )
    TELEMETRY_SUFFIX: str = "__"
    CEILING_TOL_DB: float = 0.05
    REDUCTION_KEY: str = CompressorTelemetryKeys.GAIN_REDUCTION_DB
    BOOST_KEY: str = CompressorTelemetryKeys.WHISPER_BOOST_DB
    THRESH_KEY: str = CompressorTelemetryKeys.EFFECTIVE_THRESH_DB
    RATIO_KEY: str = CompressorTelemetryKeys.EFFECTIVE_RATIO
    LATENCY_KEY: str = CompressorTelemetryKeys.LATENCY_SAMPLES
