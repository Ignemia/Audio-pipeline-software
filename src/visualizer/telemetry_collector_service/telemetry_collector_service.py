"""Aggregates per-node timings, dBFS ballistics, and deadline headroom per EMIT_INTERVAL_MS."""

import time
from collections.abc import Callable
from typing import Any

import numpy as np

from src.dsp_core import AudioNode, DspBaseConstants, DspLog, ServiceResult, StatusCode
from src.dsp_graph.audition_constants import AuditionConstants
from src.dsp_math import RingBufferMetrics
from src.visualizer.i_telemetry_packet_source import ITelemetryPacketSource
from src.visualizer.meter_ballistics_calculator import MeterBallisticsCalculator
from src.visualizer.pipeline_telemetry_packet import PipelineTelemetryPacket
from src.visualizer.telemetry_constants import TelemetryConstants


class TelemetryCollectorService(ITelemetryPacketSource):
    """Aggregates per-node timings, dBFS ballistics, and deadline headroom per EMIT_INTERVAL_MS."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        emit_interval_ms: float = TelemetryConstants.EMIT_INTERVAL_MS,
    ) -> None:
        """Initialize ballistics meters, the latest-packet slot, and the throttle timer."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_buffer_size: int = buffer_size
            self.__m_emit_interval_ns: int = int(emit_interval_ms * DspBaseConstants.NS_PER_MS)
            self.__m_last_emit_ns: int = 0
            self.__m_in_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
            self.__m_out_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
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

    def m_collect_cycle(
        self,
        input_buffer: np.ndarray,
        output_buffer: np.ndarray,
        total_dsp_ns: int,
        executed_nodes: tuple[AudioNode, ...] | list[AudioNode],
        read_ring_metrics: Callable[[], dict[str, RingBufferMetrics]] | None = None,
        audition_label: str = AuditionConstants.LABEL_MASTER,
        audition_nodes: tuple[AudioNode, ...] | list[AudioNode] = (),
    ) -> bool:
        """Update meters and load on every block; publish a packet every EMIT_INTERVAL_MS.

        False: no packet is due yet, or the cycle failed (reported as a real-time event).
        """
        try:
            block_len = (
                int(input_buffer.shape[0]) if input_buffer.size > 0 else self.__m_buffer_size
            )
            dt_sec = float(block_len) / float(self.m_sample_rate)
            input_levels = self.__m_in_meter.m_update(input_buffer, dt_sec)
            output_levels = self.__m_out_meter.m_update(output_buffer, dt_sec)

            now_ns = time.perf_counter_ns()
            block_us = float(max(0, total_dsp_ns)) / DspBaseConstants.NS_PER_US
            deadline_us = self.__m_deadline_us(block_len)
            self.__m_update_load(block_us, deadline_us, now_ns)
            if not self.__m_is_due(now_ns):
                return False

            self.__m_last_emit_ns = now_ns
            # one reference swap: readers need no lock
            self.__m_latest_packet = self.__m_build_packet(
                now_ns,
                block_us,
                deadline_us,
                input_levels,
                output_levels,
                (*executed_nodes, *audition_nodes),
                read_ring_metrics,
                audition_label,
            )
            return True
        except Exception as exc:
            DspLog.s_RtException(TelemetryConstants.LOG_SLOT, exc)
            return False
        finally:
            pass

    def __m_deadline_us(self, block_len: int) -> float:
        """Time one block of block_len samples may take, in microseconds."""
        try:
            return (float(block_len) / float(self.m_sample_rate)) * DspBaseConstants.US_PER_SEC
        except Exception as exc:
            raise RuntimeError("Failed computing the block deadline") from exc
        finally:
            pass

    def __m_update_load(self, block_us: float, deadline_us: float, now_ns: int) -> bool:
        """Count a missed deadline and keep the slowest block of the last two windows."""
        try:
            if block_us > deadline_us:
                self.__m_deadline_misses += 1
            if now_ns - self.__m_window_start_ns >= TelemetryConstants.MAX_WINDOW_NS:
                long_gap = now_ns - self.__m_window_start_ns >= 2 * TelemetryConstants.MAX_WINDOW_NS
                self.__m_prev_window_max_us = 0.0 if long_gap else self.__m_window_max_us
                self.__m_window_max_us = 0.0
                self.__m_window_start_ns = now_ns
            if block_us > self.__m_window_max_us:
                self.__m_window_max_us = block_us
            return True
        except Exception as exc:
            raise RuntimeError("Failed updating the load figures") from exc
        finally:
            pass

    def __m_is_due(self, now_ns: int) -> bool:
        """True for the first block and once per emit interval."""
        try:
            return (
                self.__m_last_emit_ns == 0
                or (now_ns - self.__m_last_emit_ns) >= self.__m_emit_interval_ns
            )
        except Exception as exc:
            raise RuntimeError("Failed checking the emit interval") from exc
        finally:
            pass

    def __m_build_packet(
        self,
        now_ns: int,
        block_us: float,
        deadline_us: float,
        input_levels: tuple[float, float],
        output_levels: tuple[float, float],
        nodes: tuple[AudioNode, ...],
        read_ring_metrics: Callable[[], dict[str, RingBufferMetrics]] | None,
        audition_label: str,
    ) -> PipelineTelemetryPacket:
        """Put one packet together; the levels are (peak, rms) pairs in dBFS."""
        try:
            raw_headroom = (
                TelemetryConstants.PERCENT_MAX * (1.0 - (block_us / deadline_us))
                if deadline_us > 0.0
                else 0.0
            )
            overruns = 0
            underruns = 0
            if read_ring_metrics is not None:
                for metric in read_ring_metrics().values():
                    overruns += metric.m_get_overrun_count()
                    underruns += metric.m_get_underrun_count()

            node_map: dict[str, dict[str, object]] = {}
            for node in nodes:
                node_map[node.m_get_node_id()] = node.m_get_telemetry().m_take_packet()

            return PipelineTelemetryPacket(
                timestamp_ns=now_ns,
                total_dsp_us=block_us,
                deadline_us=deadline_us,
                headroom_pct=max(0.0, min(TelemetryConstants.PERCENT_MAX, raw_headroom)),
                input_peak_dbfs=input_levels[0],
                input_rms_dbfs=input_levels[1],
                output_peak_dbfs=output_levels[0],
                output_rms_dbfs=output_levels[1],
                node_metrics=node_map,
                overrun_count=overruns,
                underrun_count=underruns,
                audition_label=audition_label,
                deadline_miss_count=self.__m_deadline_misses,
                max_dsp_us=max(self.__m_window_max_us, self.__m_prev_window_max_us),
            )
        except Exception as exc:
            raise RuntimeError("Failed building the telemetry packet") from exc
        finally:
            pass

    def m_get_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return newest available telemetry packet without blocking."""
        try:
            pkt = self.__m_latest_packet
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
            pkt = self.__m_latest_packet
            if pkt is not None:
                return pkt.m_to_dict()

            deadline_us = self.__m_deadline_us(self.__m_buffer_size)
            return PipelineTelemetryPacket(
                timestamp_ns=time.perf_counter_ns(),
                total_dsp_us=0.0,
                deadline_us=deadline_us,
                headroom_pct=TelemetryConstants.PERCENT_MAX,
                input_peak_dbfs=DspBaseConstants.SILENCE_DBFS,
                input_rms_dbfs=DspBaseConstants.SILENCE_DBFS,
                output_peak_dbfs=DspBaseConstants.SILENCE_DBFS,
                output_rms_dbfs=DspBaseConstants.SILENCE_DBFS,
                node_metrics={},
                overrun_count=0,
                underrun_count=0,
                audition_label=AuditionConstants.LABEL_MASTER,
            ).m_to_dict()
        except Exception:
            return {}
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset meters, throttle timer, and the latest packet."""
        try:
            self.__m_in_meter.m_reset()
            self.__m_out_meter.m_reset()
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
