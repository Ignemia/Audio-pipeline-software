"""Per-node timing and metric storage."""

from typing import Any

from src.dsp_core.dsp_base_constants import DspBaseConstants
from src.dsp_core.telemetry_keys import TelemetryKeys


class NodeTelemetry:
    """Lock-free storage and calculation of per-node micro-benchmarks (values may tear)."""

    def __init__(self, node_id: str) -> None:
        """Initialize telemetry container for node_id."""
        try:
            self.__m_node_id: str = node_id
            self.__m_execution_time_ns: int = 0
            self.__m_peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_rms_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_loudest_peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_loudest_rms_dbfs: float = DspBaseConstants.SILENCE_DBFS
            self.__m_is_bypassed: bool = False
            self.__m_custom_metrics: dict[str, float | str | bool] = {}
        except Exception as exc:
            raise ValueError("Failed to initialize NodeTelemetry") from exc
        finally:
            pass

    def m_update_timing(self, execution_time_ns: int) -> bool:
        """Update last execution time in nanoseconds."""
        try:
            self.__m_execution_time_ns = max(0, execution_time_ns)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_update_levels(self, peak_dbfs: float, rms_dbfs: float) -> bool:
        """Update signal amplitude levels in dBFS and the loudest ones since the last packet."""
        try:
            self.__m_peak_dbfs = peak_dbfs
            self.__m_rms_dbfs = rms_dbfs
            self.__m_loudest_peak_dbfs = max(self.__m_loudest_peak_dbfs, peak_dbfs)
            self.__m_loudest_rms_dbfs = max(self.__m_loudest_rms_dbfs, rms_dbfs)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_bypassed(self, bypassed: bool) -> bool:
        """Set whether the node is currently in bypass."""
        try:
            self.__m_is_bypassed = bypassed
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_custom_metric(self, key: str, value: float | str | bool) -> bool:
        """Add or update an algorithm-specific custom metric."""
        try:
            if not key:
                return False
            self.__m_custom_metrics[key] = value
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_execution_time_ns(self) -> int:
        """Return last execution time in nanoseconds."""
        try:
            return self.__m_execution_time_ns
        except Exception:
            return 0
        finally:
            pass

    def m_get_execution_time_us(self) -> float:
        """Return last execution time in microseconds."""
        try:
            return self.__m_execution_time_ns / DspBaseConstants.NS_PER_US
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_execution_time_ms(self) -> float:
        """Return last execution time in milliseconds."""
        try:
            return self.__m_execution_time_ns / DspBaseConstants.NS_PER_MS
        except Exception:
            return 0.0
        finally:
            pass

    def m_is_bypassed(self) -> bool:
        """Return True if node was bypassed on the last processing cycle."""
        try:
            return self.__m_is_bypassed
        except Exception:
            return False
        finally:
            pass

    def m_take_packet(self) -> dict[str, Any]:
        """Serialize with the loudest levels since the last call; only the telemetry packet asks.

        A packet comes once for many blocks. The level of its last block alone would miss most
        short peaks.
        """
        try:
            packet = self.m_to_dict()
            packet[TelemetryKeys.PEAK_DBFS] = self.__m_loudest_peak_dbfs
            packet[TelemetryKeys.RMS_DBFS] = self.__m_loudest_rms_dbfs
            self.__m_loudest_peak_dbfs = DspBaseConstants.SILENCE_DBFS
            self.__m_loudest_rms_dbfs = DspBaseConstants.SILENCE_DBFS
            return packet
        except Exception:
            return {}
        finally:
            pass

    def m_to_dict(self) -> dict[str, Any]:
        """Serialize telemetry metrics to a dictionary."""
        out: dict[str, Any] = {}
        try:
            out = {
                TelemetryKeys.NODE_ID: self.__m_node_id,
                TelemetryKeys.EXECUTION_TIME_NS: self.__m_execution_time_ns,
                TelemetryKeys.EXECUTION_TIME_US: self.m_get_execution_time_us(),
                TelemetryKeys.EXECUTION_TIME_MS: self.m_get_execution_time_ms(),
                TelemetryKeys.PEAK_DBFS: self.__m_peak_dbfs,
                TelemetryKeys.RMS_DBFS: self.__m_rms_dbfs,
                TelemetryKeys.IS_BYPASSED: self.__m_is_bypassed,
                TelemetryKeys.CUSTOM_METRICS: dict(self.__m_custom_metrics),
            }
            return out
        except Exception:
            return {}
        finally:
            pass
