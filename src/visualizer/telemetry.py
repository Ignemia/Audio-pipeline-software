"""Per-node nanosecond telemetry collector, dBFS meter ballistics, and drop-oldest SPSC queue."""

from collections import deque
import math
import time
import numpy as np

from src.audio.ring_buffer import RingBufferMetrics
from src.dsp.base import AudioNode, DspBaseConstants, ServiceResult, StatusCode


class TelemetryConstants:
    """Encapsulated ballistics, queue capacity, and timing conversion constants."""

    EPSILON: float = 1e-7
    FLOOR_DBFS: float = -120.0
    DECAY_RATE_DB_PER_SEC: float = 60.0
    QUEUE_MAX_PACKETS: int = 32
    EMIT_INTERVAL_MS: float = 16.6
    DB_MULTIPLIER: float = 20.0
    NS_PER_US: float = 1000.0
    NS_PER_MS: float = 1_000_000.0
    US_PER_SEC: float = 1_000_000.0
    PERCENT_MAX: float = 100.0
    PERCENT_MIN: float = 0.0
    ZERO_FLOAT: float = 0.0
    DEFAULT_AUDITION_LABEL: str = "Master Output"
    MSG_NO_PACKET: str = "No telemetry packets available yet"


class PipelineTelemetryKeys:
    """Canonical dictionary keys for pipeline telemetry JSON serialization."""

    TIMESTAMP_NS: str = "timestamp_ns"
    TOTAL_DSP_US: str = "total_dsp_us"
    DEADLINE_US: str = "deadline_us"
    HEADROOM_PCT: str = "headroom_pct"
    INPUT_PEAK_DBFS: str = "input_peak_dbfs"
    INPUT_RMS_DBFS: str = "input_rms_dbfs"
    OUTPUT_PEAK_DBFS: str = "output_peak_dbfs"
    OUTPUT_RMS_DBFS: str = "output_rms_dbfs"
    NODE_METRICS: str = "node_metrics"
    OVERRUN_COUNT: str = "overrun_count"
    UNDERRUN_COUNT: str = "underrun_count"
    AUDITION_LABEL: str = "audition_label"
    DROPPED_PACKETS: str = "dropped_packets"


class PipelineTelemetryPacket:
    """Immutable snapshot of one pipeline telemetry frame for browser consumption."""

    def __init__(
        self,
        timestamp_ns: int,
        total_dsp_us: float,
        deadline_us: float,
        headroom_pct: float,
        input_peak_dbfs: float,
        input_rms_dbfs: float,
        output_peak_dbfs: float,
        output_rms_dbfs: float,
        node_metrics: dict[str, dict[str, object]],
        overrun_count: int,
        underrun_count: int,
        audition_label: str,
        dropped_packets: int = 0,
    ) -> None:
        self._timestamp_ns: int = timestamp_ns
        self._total_dsp_us: float = total_dsp_us
        self._deadline_us: float = deadline_us
        self._headroom_pct: float = headroom_pct
        self._input_peak_dbfs: float = input_peak_dbfs
        self._input_rms_dbfs: float = input_rms_dbfs
        self._output_peak_dbfs: float = output_peak_dbfs
        self._output_rms_dbfs: float = output_rms_dbfs
        self._node_metrics: dict[str, dict[str, object]] = node_metrics
        self._overrun_count: int = overrun_count
        self._underrun_count: int = underrun_count
        self._audition_label: str = audition_label
        self._dropped_packets: int = dropped_packets

    def get_timestamp_ns(self) -> int:
        """Return monotonic capture timestamp in nanoseconds."""
        return self._timestamp_ns

    def get_total_dsp_us(self) -> float:
        """Return total DSP processing time in microseconds."""
        return self._total_dsp_us

    def get_deadline_us(self) -> float:
        """Return audio buffer real-time deadline in microseconds."""
        return self._deadline_us

    def get_headroom_pct(self) -> float:
        """Return remaining buffer headroom percentage in [0.0, 100.0]."""
        return self._headroom_pct

    def get_input_peak_dbfs(self) -> float:
        """Return smoothed input peak level in dBFS."""
        return self._input_peak_dbfs

    def get_input_rms_dbfs(self) -> float:
        """Return smoothed input RMS level in dBFS."""
        return self._input_rms_dbfs

    def get_output_peak_dbfs(self) -> float:
        """Return smoothed output peak level in dBFS."""
        return self._output_peak_dbfs

    def get_output_rms_dbfs(self) -> float:
        """Return smoothed output RMS level in dBFS."""
        return self._output_rms_dbfs

    def to_dict(self) -> dict[str, object]:
        """Serialize packet to a JSON-safe dictionary."""
        return {
            PipelineTelemetryKeys.TIMESTAMP_NS: self._timestamp_ns,
            PipelineTelemetryKeys.TOTAL_DSP_US: round(self._total_dsp_us, 2),
            PipelineTelemetryKeys.DEADLINE_US: round(self._deadline_us, 2),
            PipelineTelemetryKeys.HEADROOM_PCT: round(self._headroom_pct, 2),
            PipelineTelemetryKeys.INPUT_PEAK_DBFS: round(self._input_peak_dbfs, 2),
            PipelineTelemetryKeys.INPUT_RMS_DBFS: round(self._input_rms_dbfs, 2),
            PipelineTelemetryKeys.OUTPUT_PEAK_DBFS: round(self._output_peak_dbfs, 2),
            PipelineTelemetryKeys.OUTPUT_RMS_DBFS: round(self._output_rms_dbfs, 2),
            PipelineTelemetryKeys.NODE_METRICS: dict(self._node_metrics),
            PipelineTelemetryKeys.OVERRUN_COUNT: self._overrun_count,
            PipelineTelemetryKeys.UNDERRUN_COUNT: self._underrun_count,
            PipelineTelemetryKeys.AUDITION_LABEL: self._audition_label,
            PipelineTelemetryKeys.DROPPED_PACKETS: self._dropped_packets,
        }


class MeterBallisticsCalculator:
    """Computes instantaneous Peak/RMS dBFS and applies instant-attack / linear-dB decay smoothing."""

    def __init__(self, decay_db_per_sec: float = TelemetryConstants.DECAY_RATE_DB_PER_SEC) -> None:
        self._decay_db_per_sec: float = max(0.0, decay_db_per_sec)
        self._smoothed_peak_db: float = TelemetryConstants.FLOOR_DBFS
        self._smoothed_rms_db: float = TelemetryConstants.FLOOR_DBFS

    @classmethod
    def compute_instant_dbfs(cls, samples: np.ndarray) -> tuple[float, float]:
        """Compute instantaneous (peak_dbfs, rms_dbfs) safely clamped above FLOOR_DBFS."""
        if samples.size == 0:
            return (TelemetryConstants.FLOOR_DBFS, TelemetryConstants.FLOOR_DBFS)

        abs_samples = np.abs(samples)
        peak_lin = float(np.max(abs_samples))
        rms_lin = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))

        peak_db = max(
            TelemetryConstants.FLOOR_DBFS,
            TelemetryConstants.DB_MULTIPLIER * math.log10(peak_lin + TelemetryConstants.EPSILON),
        )
        rms_db = max(
            TelemetryConstants.FLOOR_DBFS,
            TelemetryConstants.DB_MULTIPLIER * math.log10(rms_lin + TelemetryConstants.EPSILON),
        )
        return (peak_db, rms_db)

    def update(self, samples: np.ndarray, dt_sec: float) -> tuple[float, float]:
        """Update ballistic peak/RMS levels over dt_sec and return (smoothed_peak, smoothed_rms)."""
        inst_peak, inst_rms = self.compute_instant_dbfs(samples)
        decay_drop = self._decay_db_per_sec * max(TelemetryConstants.ZERO_FLOAT, dt_sec)

        self._smoothed_peak_db = max(
            TelemetryConstants.FLOOR_DBFS,
            max(inst_peak, self._smoothed_peak_db - decay_drop),
        )
        self._smoothed_rms_db = max(
            TelemetryConstants.FLOOR_DBFS,
            max(inst_rms, self._smoothed_rms_db - decay_drop),
        )
        return (self._smoothed_peak_db, self._smoothed_rms_db)

    def get_smoothed_peak_dbfs(self) -> float:
        """Return current smoothed peak dBFS."""
        return self._smoothed_peak_db

    def get_smoothed_rms_dbfs(self) -> float:
        """Return current smoothed RMS dBFS."""
        return self._smoothed_rms_db

    def reset(self) -> bool:
        """Reset smoothed levels to digital silence floor."""
        self._smoothed_peak_db = TelemetryConstants.FLOOR_DBFS
        self._smoothed_rms_db = TelemetryConstants.FLOOR_DBFS
        return True


class TelemetrySpscQueue:
    """Bounded non-blocking drop-oldest queue isolating DSP worker from HTTP telemetry consumers."""

    def __init__(self, max_packets: int = TelemetryConstants.QUEUE_MAX_PACKETS) -> None:
        self._max_packets: int = max(1, max_packets)
        self._deque: deque[PipelineTelemetryPacket] = deque(maxlen=self._max_packets)
        self._dropped_count: int = 0

    def push_drop_oldest(self, packet: PipelineTelemetryPacket) -> bool:
        """Enqueue packet without blocking; drops oldest entry when full."""
        if len(self._deque) >= self._max_packets:
            self._dropped_count += 1
        self._deque.append(packet)
        return True

    def pop_oldest(self) -> PipelineTelemetryPacket | None:
        """Pop and return oldest packet, or None when empty."""
        try:
            return self._deque.popleft()
        except IndexError:
            return None

    def peek_latest(self) -> PipelineTelemetryPacket | None:
        """Return most recent packet without removing it, or None when empty."""
        try:
            return self._deque[-1]
        except IndexError:
            return None

    def get_dropped_count(self) -> int:
        """Return total packets overwritten due to consumer lag."""
        return self._dropped_count

    def get_size(self) -> int:
        """Return current queued packet count."""
        return len(self._deque)

    def clear(self) -> bool:
        """Empty queue and reset dropped counter."""
        self._deque.clear()
        self._dropped_count = 0
        return True


class TelemetryCollectorService:
    """Aggregates per-node timings, dBFS ballistics, and deadline headroom at ~60 FPS."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        buffer_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
        emit_interval_ms: float = TelemetryConstants.EMIT_INTERVAL_MS,
        queue_capacity: int = TelemetryConstants.QUEUE_MAX_PACKETS,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._buffer_size: int = buffer_size
        self._emit_interval_ns: int = int(emit_interval_ms * TelemetryConstants.NS_PER_MS)
        self._last_emit_ns: int = 0
        self._in_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
        self._out_meter: MeterBallisticsCalculator = MeterBallisticsCalculator()
        self._queue: TelemetrySpscQueue = TelemetrySpscQueue(max_packets=queue_capacity)
        self._latest_packet: PipelineTelemetryPacket | None = None

    def update_stream_timing(self, sample_rate: int, buffer_size: int) -> bool:
        """Update sample rate and buffer size used for dt_sec and deadline calculations."""
        self._sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        self._buffer_size = max(1, buffer_size)
        return True

    def get_queue(self) -> TelemetrySpscQueue:
        """Return underlying drop-oldest telemetry queue."""
        return self._queue

    def collect_cycle(
        self,
        input_buffer: np.ndarray,
        output_buffer: np.ndarray,
        total_dsp_ns: int,
        executed_nodes: tuple[AudioNode, ...] | list[AudioNode],
        ring_metrics: dict[str, RingBufferMetrics] | None = None,
        audition_label: str = TelemetryConstants.DEFAULT_AUDITION_LABEL,
        force_emit: bool = False,
        audition_nodes: tuple[AudioNode, ...] | list[AudioNode] = (),
    ) -> bool:
        """Update meter ballistics on every block and publish throttled packet at ~60 FPS."""
        block_len = int(input_buffer.shape[0]) if input_buffer.size > 0 else self._buffer_size
        dt_sec = float(block_len) / float(self._sample_rate)

        in_peak, in_rms = self._in_meter.update(input_buffer, dt_sec)
        out_peak, out_rms = self._out_meter.update(output_buffer, dt_sec)

        now_ns = time.perf_counter_ns()
        if not force_emit and self._last_emit_ns != 0 and (now_ns - self._last_emit_ns) < self._emit_interval_ns:
            return False

        self._last_emit_ns = now_ns
        total_dsp_us = float(max(0, total_dsp_ns)) / TelemetryConstants.NS_PER_US
        deadline_us = (float(block_len) / float(self._sample_rate)) * TelemetryConstants.US_PER_SEC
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
                overruns += metric.get_overrun_count()
                underruns += metric.get_underrun_count()

        node_map: dict[str, dict[str, object]] = {}
        for node in executed_nodes:
            node_map[node.get_node_id()] = node.get_telemetry().to_dict()
        # Overlay active Solo/Multi shadow node telemetry so popup meters track the auditioned signal
        for node in audition_nodes:
            node_map[node.get_node_id()] = node.get_telemetry().to_dict()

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
            dropped_packets=self._queue.get_dropped_count(),
        )
        self._latest_packet = packet
        return self._queue.push_drop_oldest(packet)

    def pop_latest(self) -> ServiceResult[PipelineTelemetryPacket]:
        """Return newest available telemetry packet without blocking."""
        pkt = self._queue.peek_latest() or self._latest_packet
        if pkt is None:
            return ServiceResult.err(TelemetryConstants.MSG_NO_PACKET, code=StatusCode.WARNING)
        return ServiceResult.ok(pkt)

    def get_snapshot_dict(self) -> dict[str, object]:
        """Return JSON-ready snapshot dictionary (returns silence defaults if idle)."""
        pkt = self._queue.peek_latest() or self._latest_packet
        if pkt is not None:
            return pkt.to_dict()

        deadline_us = (float(self._buffer_size) / float(self._sample_rate)) * TelemetryConstants.US_PER_SEC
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
            audition_label=TelemetryConstants.DEFAULT_AUDITION_LABEL,
            dropped_packets=0,
        ).to_dict()

    def reset(self) -> bool:
        """Reset meters, throttle timer, and telemetry queue."""
        self._in_meter.reset()
        self._out_meter.reset()
        self._queue.clear()
        self._last_emit_ns = 0
        self._latest_packet = None
        return True


__all__ = [
    "TelemetryConstants",
    "PipelineTelemetryKeys",
    "PipelineTelemetryPacket",
    "MeterBallisticsCalculator",
    "TelemetrySpscQueue",
    "TelemetryCollectorService",
]
