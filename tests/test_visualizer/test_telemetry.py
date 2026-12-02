"""Unit tests for MeterBallisticsCalculator, TelemetrySpscQueue, and TelemetryCollectorService."""

import math
import numpy as np

from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer.telemetry import (
    MeterBallisticsCalculator,
    PipelineTelemetryKeys,
    PipelineTelemetryPacket,
    TelemetryCollectorService,
    TelemetryConstants,
    TelemetrySpscQueue,
)


class TestMeterBallisticsCalculator:
    """Verifies dBFS level calculations, silence floor stability, and 60 dB/s decay slope."""

    def test_full_scale_and_half_scale_sine_levels(self) -> None:
        n = 4800
        t = np.arange(n, dtype=np.float64) / 48000.0
        sine_fs = np.sin(2.0 * math.pi * 1000.0 * t).astype(np.float32)

        peak_db, rms_db = MeterBallisticsCalculator.compute_instant_dbfs(sine_fs)
        assert abs(peak_db - 0.0) < 0.05
        assert abs(rms_db - (-3.01)) < 0.05

        half_peak, half_rms = MeterBallisticsCalculator.compute_instant_dbfs(sine_fs * 0.5)
        assert abs(half_peak - (-6.02)) < 0.05
        assert abs(half_rms - (-9.03)) < 0.05

    def test_silence_floor_produces_no_nan(self) -> None:
        silence = np.zeros(128, dtype=np.float32)
        peak_db, rms_db = MeterBallisticsCalculator.compute_instant_dbfs(silence)
        assert math.isfinite(peak_db)
        assert math.isfinite(rms_db)
        assert peak_db == TelemetryConstants.FLOOR_DBFS
        assert rms_db == TelemetryConstants.FLOOR_DBFS

    def test_decay_ballistics_60_db_per_second(self) -> None:
        meter = MeterBallisticsCalculator(decay_db_per_sec=60.0)
        loud = np.ones(128, dtype=np.float32)
        p0, _ = meter.update(loud, dt_sec=0.01)
        assert abs(p0 - 0.0) < 0.05

        # Feed 0.5 seconds of silence -> decays by exactly 30 dB
        silence = np.zeros(128, dtype=np.float32)
        p1, _ = meter.update(silence, dt_sec=0.5)
        assert abs(p1 - (-30.0)) < 0.05

        assert meter.reset() is True
        assert meter.get_smoothed_peak_dbfs() == TelemetryConstants.FLOOR_DBFS


class TestTelemetryQueueAndCollector:
    """Verifies drop-oldest queue semantics and TelemetryCollectorService snapshot emission."""

    def test_drop_oldest_queue_counts_overwrites(self) -> None:
        q = TelemetrySpscQueue(max_packets=4)
        for idx in range(7):
            pkt = PipelineTelemetryPacket(
                timestamp_ns=idx,
                total_dsp_us=100.0,
                deadline_us=2666.67,
                headroom_pct=96.25,
                input_peak_dbfs=-10.0,
                input_rms_dbfs=-13.0,
                output_peak_dbfs=-10.0,
                output_rms_dbfs=-13.0,
                node_metrics={},
                overrun_count=0,
                underrun_count=0,
                audition_label="Master Output",
            )
            q.push_drop_oldest(pkt)

        assert q.get_size() == 4
        assert q.get_dropped_count() == 3
        oldest = q.pop_oldest()
        assert oldest is not None
        assert oldest.get_timestamp_ns() == 3
        latest = q.peek_latest()
        assert latest is not None
        assert latest.get_timestamp_ns() == 6

    def test_collector_computes_headroom_and_node_metrics(self) -> None:
        collector = TelemetryCollectorService(sample_rate=48000, buffer_size=128)
        node = PassthroughAudioNode(node_id="gate", name="Noise Gate")
        buf = np.full(128, 0.5, dtype=np.float32)
        node.process(buf)

        # 128 @ 48 kHz -> deadline = 2666.67 us; 500_000 ns = 500 us -> ~81.25% headroom
        emitted = collector.collect_cycle(
            input_buffer=buf,
            output_buffer=buf,
            total_dsp_ns=500_000,
            executed_nodes=(node,),
            audition_label="Solo (gate)",
            force_emit=True,
        )
        assert emitted is True
        snap = collector.get_snapshot_dict()
        assert abs(float(snap[PipelineTelemetryKeys.TOTAL_DSP_US]) - 500.0) < 0.1  # type: ignore[arg-type]
        assert abs(float(snap[PipelineTelemetryKeys.HEADROOM_PCT]) - 81.25) < 0.1  # type: ignore[arg-type]
        assert snap[PipelineTelemetryKeys.AUDITION_LABEL] == "Solo (gate)"
        assert "gate" in snap[PipelineTelemetryKeys.NODE_METRICS]  # type: ignore[operator]
