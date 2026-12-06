"""Unit tests for TelemetrySpscQueue and TelemetryCollectorService."""

import numpy as np

from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import (
    PipelineTelemetryKeys,
    PipelineTelemetryPacket,
    TelemetryCollectorService,
    TelemetrySpscQueue,
)


class TestTelemetryQueueAndCollector:
    """Verifies drop-oldest queue semantics and TelemetryCollectorService snapshot emission."""

    def test_drop_oldest_queue_counts_overwrites(self) -> None:
        """Verify TelemetrySpscQueue drops oldest packets once full and counts drops."""
        try:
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
                q.m_push_drop_oldest(pkt)

            assert q.m_get_size() == 4
            assert q.m_get_dropped_count() == 3
            oldest = q.m_pop_oldest()
            assert oldest is not None
            assert oldest.m_get_timestamp_ns() == 3
            latest = q.m_peek_latest()
            assert latest is not None
            assert latest.m_get_timestamp_ns() == 6
        except Exception:
            raise
        finally:
            pass

    def test_collector_computes_headroom_and_node_metrics(self) -> None:
        """Verify collector computes headroom percentage and captures node metrics."""
        try:
            collector = TelemetryCollectorService(sample_rate=48000, buffer_size=128)
            node = PassthroughAudioNode(node_id="gate", name="Noise Gate")
            buf = np.full(128, 0.5, dtype=np.float32)
            node.m_process(buf)

            emitted = collector.m_collect_cycle(
                input_buffer=buf,
                output_buffer=buf,
                total_dsp_ns=500_000,
                executed_nodes=(node,),
                audition_label="Solo (gate)",
                force_emit=True,
            )
            assert emitted is True
            snap = collector.m_get_snapshot_dict()
            assert (
                abs(float(snap[PipelineTelemetryKeys.TOTAL_DSP_US]) - 500.0) < 0.1  # type: ignore[arg-type]
            )
            assert (
                abs(float(snap[PipelineTelemetryKeys.HEADROOM_PCT]) - 81.25) < 0.1  # type: ignore[arg-type]
            )
            assert snap[PipelineTelemetryKeys.AUDITION_LABEL] == "Solo (gate)"
            assert "gate" in snap[PipelineTelemetryKeys.NODE_METRICS]
        except Exception:
            raise
        finally:
            pass
