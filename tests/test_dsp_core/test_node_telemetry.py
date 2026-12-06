"""Unit tests verifying NodeTelemetry metrics, conversions, and serialization."""

from src.dsp_core import NodeTelemetry, TelemetryKeys


class TestNodeTelemetry:
    """Test suite verifying telemetry metrics, time unit conversions, and serialization."""

    def setup_method(self) -> bool:
        """Initialize NodeTelemetry instance under test."""
        try:
            self.telemetry = NodeTelemetry(node_id="test_node")
            return True
        except Exception:
            raise
        finally:
            pass

    def test_timing_conversions(self) -> None:
        """Verify nanoseconds to microseconds and milliseconds conversions."""
        try:
            self.telemetry.m_update_timing(1_500_000)
            assert self.telemetry.m_get_execution_time_ns() == 1_500_000
            assert abs(self.telemetry.m_get_execution_time_us() - 1500.0) < 1e-6
            assert abs(self.telemetry.m_get_execution_time_ms() - 1.5) < 1e-6
        except Exception:
            raise
        finally:
            pass

    def test_levels_and_custom_metrics(self) -> None:
        """Verify peak/RMS tracking and custom metric dictionary additions."""
        try:
            self.telemetry.m_update_levels(peak_dbfs=-3.2, rms_dbfs=-14.5)
            assert abs(self.telemetry.m_get_peak_dbfs() - (-3.2)) < 1e-6
            assert abs(self.telemetry.m_get_rms_dbfs() - (-14.5)) < 1e-6

            self.telemetry.m_set_custom_metric("reduction_db", 6.0)
            self.telemetry.m_set_bypassed(True)
            assert self.telemetry.m_is_bypassed() is True

            d = self.telemetry.m_to_dict()
            assert d[TelemetryKeys.NODE_ID] == "test_node"
            assert d[TelemetryKeys.PEAK_DBFS] == -3.2
            assert d[TelemetryKeys.RMS_DBFS] == -14.5
            assert d[TelemetryKeys.IS_BYPASSED] is True
            custom = d[TelemetryKeys.CUSTOM_METRICS]
            assert isinstance(custom, dict)
            assert custom["reduction_db"] == 6.0
        except Exception:
            raise
        finally:
            pass
