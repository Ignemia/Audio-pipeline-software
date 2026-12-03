"""Per-node timing and metric storage."""



from typing import Any

from src.dsp_core.dsp_base_constants import DspBaseConstants
from src.dsp_core.telemetry_keys import TelemetryKeys


class NodeTelemetry:
    """Thread-safe storage and calculation of per-node micro-benchmarks."""

    def __init__(self, node_id: str) -> None:
        self._node_id: str = node_id
        self._execution_time_ns: int = 0
        self._peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
        self._rms_dbfs: float = DspBaseConstants.SILENCE_DBFS
        self._is_bypassed: bool = False
        self._custom_metrics: dict[str, float | str | bool] = {}

    def update_timing(self, execution_time_ns: int) -> bool:
        """Update last execution time in nanoseconds."""
        self._execution_time_ns = max(0, execution_time_ns)
        return True

    def update_levels(self, peak_dbfs: float, rms_dbfs: float) -> bool:
        """Update signal amplitude levels in dBFS."""
        self._peak_dbfs = peak_dbfs
        self._rms_dbfs = rms_dbfs
        return True

    def set_bypassed(self, bypassed: bool) -> bool:
        """Set whether the node is currently in bypass."""
        self._is_bypassed = bypassed
        return True

    def set_custom_metric(self, key: str, value: float | str | bool) -> bool:
        """Add or update an algorithm-specific custom metric."""
        self._custom_metrics[key] = value
        return True

    def get_execution_time_ns(self) -> int:
        """Return last execution time in nanoseconds."""
        return self._execution_time_ns

    def get_execution_time_us(self) -> float:
        """Return last execution time in microseconds."""
        return self._execution_time_ns / DspBaseConstants.NS_PER_US

    def get_execution_time_ms(self) -> float:
        """Return last execution time in milliseconds."""
        return self._execution_time_ns / DspBaseConstants.NS_PER_MS

    def is_bypassed(self) -> bool:
        """Return True if node was bypassed on the last processing cycle."""
        return self._is_bypassed

    def get_peak_dbfs(self) -> float:
        """Return peak level in dBFS."""
        return self._peak_dbfs

    def get_rms_dbfs(self) -> float:
        """Return RMS level in dBFS."""
        return self._rms_dbfs

    def to_dict(self) -> dict[str, Any]:
        """Serialize telemetry metrics to a dictionary."""
        return {
            TelemetryKeys.NODE_ID: self._node_id,
            TelemetryKeys.EXECUTION_TIME_NS: self._execution_time_ns,
            TelemetryKeys.EXECUTION_TIME_US: self.get_execution_time_us(),
            TelemetryKeys.EXECUTION_TIME_MS: self.get_execution_time_ms(),
            TelemetryKeys.PEAK_DBFS: self._peak_dbfs,
            TelemetryKeys.RMS_DBFS: self._rms_dbfs,
            TelemetryKeys.IS_BYPASSED: self._is_bypassed,
            TelemetryKeys.CUSTOM_METRICS: dict(self._custom_metrics),
        }
