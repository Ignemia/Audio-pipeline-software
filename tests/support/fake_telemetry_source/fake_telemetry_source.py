"""Controllable ITelemetryPacketSource used by the stream service tests."""

from src.dsp_core import ServiceResult, StatusCode
from src.visualizer import ITelemetryPacketSource, PipelineTelemetryPacket


class FakeTelemetrySource(ITelemetryPacketSource):
    """Returns a packet whose timestamp advances on every read when fresh is True."""

    def __init__(
        self, fresh: bool, start_stamp: int = 0, payload_bytes: int = 0, misses: int = 0
    ) -> None:
        """Create the fake source with an initial timestamp (0 means no packet yet)."""
        try:
            self.m_fresh: bool = fresh
            self.m_stamp: int = start_stamp
            self.m_payload_bytes: int = payload_bytes
            self.m_misses: int = misses
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Packet(
        timestamp_ns: int, payload_bytes: int = 0, misses: int = 0
    ) -> PipelineTelemetryPacket:
        """Build a minimal telemetry packet with the given timestamp."""
        try:
            metrics: dict[str, dict[str, object]] = (
                {"pad": {"blob": "x" * payload_bytes}} if payload_bytes else {}
            )
            return PipelineTelemetryPacket(
                m_timestamp_ns=timestamp_ns,
                m_total_dsp_us=100.0,
                m_deadline_us=5000.0,
                m_headroom_pct=98.0,
                m_input_peak_dbfs=-20.0,
                m_input_rms_dbfs=-30.0,
                m_output_peak_dbfs=-12.0,
                m_output_rms_dbfs=-22.0,
                m_node_metrics=metrics,
                m_overrun_count=0,
                m_underrun_count=0,
                m_audition_label="master",
                m_deadline_miss_count=misses,
                m_max_dsp_us=6400.0 if misses else 0.0,
            )
        except Exception as exc:
            raise RuntimeError("FakeTelemetrySource.c_Packet failed") from exc
        finally:
            pass

    def m_get_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return the newest fake packet or a WARNING when none exists."""
        try:
            if self.m_fresh:
                self.m_stamp += 1
            if self.m_stamp == 0:
                return ServiceResult.s_Err("none", code=StatusCode.NO_DATA)
            packet = FakeTelemetrySource.c_Packet(
                self.m_stamp, self.m_payload_bytes, self.m_misses
            )
            return ServiceResult.s_Ok(packet)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.ERROR)
        finally:
            pass
