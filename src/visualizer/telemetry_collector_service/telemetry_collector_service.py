"""Aggregates per-node timings, dBFS ballistics, and deadline headroom per EMIT_INTERVAL_MS."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import numpy as np

from src.dsp_core import AudioNode, DspBaseConstants, ServiceResult, StatusCode
from src.dsp_graph.audition_constants import AuditionConstants
from src.visualizer.i_telemetry_packet_source import ITelemetryPacketSource
from src.visualizer.meter_ballistics_calculator import MeterBallisticsCalculator
from src.visualizer.pipeline_telemetry_packet import PipelineTelemetryPacket
from src.visualizer.telemetry_constants import TelemetryConstants
from src.visualizer.telemetry_spsc_queue import TelemetrySpscQueue

if TYPE_CHECKING:
    from src.audio import RingBufferMetrics


class TelemetryCollectorService(ITelemetryPacketSource):
    """Aggregates per-node timings, dBFS ballistics, and deadline headroom per EMIT_INTERVAL_MS."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        emit_interval_ms: float = TelemetryConstants.EMIT_INTERVAL_MS,
        queue_capacity: int = TelemetryConstants.QUEUE_MAX_PACKETS,
    ) -> None:
        """Initialize ballistics meters, drop-oldest SPSC queue, and throttle timer."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_buffer_size: int = buffer_size
            self.__m_emit_interval_ns: int = int(emit_interval_ms * TelemetryConstants.NS_PER_MS)
            self.__m_last_emit_ns: int = 0
            self.__m_in_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
            self.__m_out_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
            self.__m_queue: TelemetrySpscQueue = TelemetrySpscQueue(max_packets=queue_capacity)
            self.__m_latest_packet: PipelineTelemetryPacket | None = None
            self.__m_deadline_misses: int = 0
            self.__m_window_start_ns: int = 0
            self.__m_window_max_us: float = 0.0
            self.__m_prev_window_max_us: float = 0.0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing TelemetryCollectorService: {exc}") from exc
        finally:
            pass

    def m_update_stream_timing(self, sample_rate: int, buffer_size: int) -> bool:
        """Update sample rate and buffer size used for dt_sec and deadline calculations."""
        try:
            self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self.__m_buffer_size = max(1, buffer_size)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_queue(self) -> TelemetrySpscQueue:
        """Return underlying drop-oldest telemetry queue."""
        try:
            return self.__m_queue
        except Exception as exc:
            raise RuntimeError(f"Failed accessing telemetry queue: {exc}") from exc
        finally:
            pass

    def m_collect_cycle(
        self,
        input_buffer: np.ndarray,
        output_buffer: np.ndarray,
        total_dsp_ns: int,
        executed_nodes: tuple[AudioNode, ...] | list[AudioNode],
        ring_metrics: dict[str, RingBufferMetrics] | None = None,
        audition_label: str = AuditionConstants.LABEL_MASTER,
        force_emit: bool = False,
        audition_nodes: tuple[AudioNode, ...] | list[AudioNode] = (),
    ) -> bool:
        """Update meter ballistics on every block and publish a packet every EMIT_INTERVAL_MS."""
        try:
            block_len = (
                int(input_buffer.shape[0]) if input_buffer.size > 0 else self.__m_buffer_size
            )
            dt_sec = float(block_len) / float(self.m_sample_rate)

            in_peak, in_rms = self.__m_in_meter.m_update(input_buffer, dt_sec)
            out_peak, out_rms = self.__m_out_meter.m_update(output_buffer, dt_sec)

            now_ns = time.perf_counter_ns()
            block_us = float(max(0, total_dsp_ns)) / TelemetryConstants.NS_PER_US
            if block_us > dt_sec * TelemetryConstants.US_PER_SEC:
                self.__m_deadline_misses += 1
            if now_ns - self.__m_window_start_ns >= TelemetryConstants.MAX_WINDOW_NS:
                long_gap = now_ns - self.__m_window_start_ns >= 2 * TelemetryConstants.MAX_WINDOW_NS
                self.__m_prev_window_max_us = 0.0 if long_gap else self.__m_window_max_us
                self.__m_window_max_us = 0.0
                self.__m_window_start_ns = now_ns
            if block_us > self.__m_window_max_us:
                self.__m_window_max_us = block_us
            if (
                not force_emit
                and self.__m_last_emit_ns != 0
                and (now_ns - self.__m_last_emit_ns) < self.__m_emit_interval_ns
            ):
                return False

            self.__m_last_emit_ns = now_ns
            total_dsp_us = float(max(0, total_dsp_ns)) / TelemetryConstants.NS_PER_US
            deadline_us = (
                float(block_len) / float(self.m_sample_rate)
            ) * TelemetryConstants.US_PER_SEC
            raw_headroom = (
                TelemetryConstants.PERCENT_MAX * (1.0 - (total_dsp_us / deadline_us))
                if deadline_us > TelemetryConstants.ZERO_FLOAT
                else TelemetryConstants.PERCENT_MIN
            )
            headroom_pct = max(
                TelemetryConstants.PERCENT_MIN,
                min(TelemetryConstants.PERCENT_MAX, raw_headroom),
            )

            overruns = 0
            underruns = 0
            if ring_metrics is not None:
                for metric in ring_metrics.values():
                    overruns += metric.m_get_overrun_count()
                    underruns += metric.m_get_underrun_count()

            node_map: dict[str, dict[str, object]] = {}
            for node in executed_nodes:
                node_map[node.m_get_node_id()] = node.m_get_telemetry().m_to_dict()
            for node in audition_nodes:
                node_map[node.m_get_node_id()] = node.m_get_telemetry().m_to_dict()

            packet = PipelineTelemetryPacket(
                timestamp_ns=now_ns,
                total_dsp_us=total_dsp_us,
                deadline_us=deadline_us,
                headroom_pct=headroom_pct,
                input_peak_dbfs=in_peak,
                input_rms_dbfs=in_rms,
                output_peak_dbfs=out_peak,
                output_rms_dbfs=out_rms,
                node_metrics=node_map,
                overrun_count=overruns,
                underrun_count=underruns,
                audition_label=audition_label,
                dropped_packets=self.__m_queue.m_get_dropped_count(),
                deadline_miss_count=self.__m_deadline_misses,
                max_dsp_us=max(self.__m_window_max_us, self.__m_prev_window_max_us),
            )
            self.__m_latest_packet = packet
            return self.__m_queue.m_push_drop_oldest(packet)
        except Exception:
            return False
        finally:
            pass

    def m_pop_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return newest available telemetry packet without blocking."""
        try:
            pkt = self.__m_queue.m_peek_latest() or self.__m_latest_packet
            if pkt is None:
                return ServiceResult.s_Err(
                    TelemetryConstants.MSG_NO_PACKET, code=StatusCode.WARNING
                )
            return ServiceResult.s_Ok(pkt)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed reading telemetry packet: {exc}", code=StatusCode.ERROR
            )
        finally:
            pass

    def m_get_snapshot_dict(self) -> dict[str, Any]:
        """Return JSON-ready snapshot dictionary (returns silence defaults if idle)."""
        try:
            pkt = self.__m_queue.m_peek_latest() or self.__m_latest_packet
            if pkt is not None:
                return pkt.m_to_dict()

            deadline_us = (
                float(self.__m_buffer_size) / float(self.m_sample_rate)
            ) * TelemetryConstants.US_PER_SEC
            return PipelineTelemetryPacket(
                timestamp_ns=time.perf_counter_ns(),
                total_dsp_us=TelemetryConstants.ZERO_FLOAT,
                deadline_us=deadline_us,
                headroom_pct=TelemetryConstants.PERCENT_MAX,
                input_peak_dbfs=TelemetryConstants.FLOOR_DBFS,
                input_rms_dbfs=TelemetryConstants.FLOOR_DBFS,
                output_peak_dbfs=TelemetryConstants.FLOOR_DBFS,
                output_rms_dbfs=TelemetryConstants.FLOOR_DBFS,
                node_metrics={},
                overrun_count=0,
                underrun_count=0,
                audition_label=AuditionConstants.LABEL_MASTER,
                dropped_packets=0,
            ).m_to_dict()
        except Exception:
            return {}
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset meters, throttle timer, and telemetry queue."""
        try:
            self.__m_in_meter.m_reset()
            self.__m_out_meter.m_reset()
            self.__m_queue.m_clear()
            self.__m_last_emit_ns = 0
            self.__m_latest_packet = None
            self.__m_deadline_misses = 0
            self.__m_window_start_ns = 0
            self.__m_window_max_us = 0.0
            self.__m_prev_window_max_us = 0.0
            return True
        except Exception:
            return False
        finally:
            pass
