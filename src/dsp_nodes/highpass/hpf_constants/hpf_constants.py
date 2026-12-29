"""High-pass filter node ranges, defaults and real-time guard constants."""

from src.dsp_core import DspBaseConstants
from src.dsp_nodes.highpass.enums import HpfSlopeOrder


class HpfConstants:
    """Ranges, defaults and click-guard timings for HighPassFilterNode."""

    DEFAULT_NAME: str = "High-Pass Filter"
    MIN_CUTOFF_HZ: float = 20.0
    MAX_CUTOFF_HZ: float = 300.0
    DEFAULT_CUTOFF_HZ: float = 85.0
    DEFAULT_SLOPE: HpfSlopeOrder = HpfSlopeOrder.ORDER_3
    MIN_Q_FACTOR: float = 0.5
    MAX_Q_FACTOR: float = 2.0
    DEFAULT_Q_FACTOR: float = 0.707
    PARAM_SMOOTH_TAU_MS: float = 10.0
    RAMP_SUB_BLOCK_SAMPLES: int = 32
    SLOPE_CROSSFADE_MS: float = 20.0
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    METRIC_DECIMALS: int = 3
    Q_DECIMALS: int = 4

    MSG_INVALID_CUTOFF: str = (
        f"cutoff must be a finite number in [{MIN_CUTOFF_HZ:g}, {MAX_CUTOFF_HZ:g}] Hz"
    )
    MSG_INVALID_SLOPE: str = "slope must be one of " + ", ".join(
        f"'{member.value}'" for member in HpfSlopeOrder
    )
    MSG_INVALID_Q: str = f"qFactor must be a finite number in [{MIN_Q_FACTOR}, {MAX_Q_FACTOR}]"
    MSG_UNKNOWN_PRESET: str = "Unknown high-pass preset"
    MSG_DSP_REJECTED: str = "The high-pass filter could not apply the new settings"
