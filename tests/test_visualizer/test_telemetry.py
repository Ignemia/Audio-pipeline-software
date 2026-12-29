"""Unit tests for TelemetryCollectorService and its packets."""

import time
from unittest.mock import Mock, patch

import numpy as np

from src.audio import RingBufferMetrics
from src.dsp_core import DspEventCode, DspLog, TelemetryKeys
from src.dsp_nodes.passthrough import PassthroughAudioNode
from src.visualizer import (
    PipelineTelemetryKeys,
    TelemetryCollectorService,
    TelemetryConstants,
)


class TestTelemetryCollector:
    """Verifies TelemetryCollectorService snapshot emission."""

    def test_collector_counts_deadline_misses_and_reports_worst_block(self) -> None:
        """Blocks slower than their deadline are counted; max_dsp_us carries the worst block."""
        try:
            collector = TelemetryCollectorService(
                sample_rate=48000, buffer_size=128, emit_interval_ms=0.0
            )
            buf = np.zeros(128, dtype=np.float32)
            for dsp_ns in (500_000, 3_000_000, 4_000_000, 1_000_000):
                assert collector.m_collect_cycle(buf, buf, dsp_ns, ())
            snap = collector.m_get_snapshot_dict()
            assert snap[PipelineTelemetryKeys.DEADLINE_MISS_COUNT] == 2
            assert abs(float(snap[PipelineTelemetryKeys.MAX_DSP_US]) - 4000.0) < 0.1  # type: ignore[arg-type]
            assert collector.m_reset()
            assert collector.m_get_snapshot_dict()[PipelineTelemetryKeys.DEADLINE_MISS_COUNT] == 0
        except Exception:
            raise
        finally:
            pass

    def test_collector_computes_headroom_and_node_metrics(self) -> None:
        """Verify collector computes headroom percentage and captures node metrics."""
        try:
            collector = TelemetryCollectorService(
                sample_rate=48000, buffer_size=128, emit_interval_ms=0.0
            )
            node = PassthroughAudioNode(node_id="gate", name="Noise Gate")
            buf = np.full(128, 0.5, dtype=np.float32)
            node.m_process(buf)

            emitted = collector.m_collect_cycle(
                input_buffer=buf,
                output_buffer=buf,
                total_dsp_ns=500_000,
                executed_nodes=(node,),
                audition_label="Solo (gate)",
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

    def test_ring_metrics_are_read_only_when_a_packet_goes_out(self) -> None:
        """Building the ring metrics costs work on the DSP worker: not once per block."""
        try:
            collector = TelemetryCollectorService(emit_interval_ms=60_000.0)
            reads: list[int] = []

            def read_ring_metrics() -> dict[str, RingBufferMetrics]:
                """Count the reads and report one ring with three overruns."""
                reads.append(1)
                return {"ring": RingBufferMetrics(1024, 0, 3, 0)}

            buf = np.zeros(128, dtype=np.float32)
            emitted = [
                collector.m_collect_cycle(buf, buf, 1000, (), read_ring_metrics)
                for _ in range(3)
            ]

            assert emitted == [True, False, False]
            assert len(reads) == 1
        except Exception:
            raise
        finally:
            pass

    def test_packets_are_limited_to_one_per_emit_interval(self) -> None:
        """At most about 60 packets per second: a call inside the interval publishes nothing."""
        try:
            interval_ns = int(TelemetryConstants.EMIT_INTERVAL_MS * 1_000_000)
            assert 1_000_000_000 / interval_ns < 61.0
            start = 5_000_000_000
            collector = TelemetryCollectorService()
            buf = np.zeros(128, dtype=np.float32)
            clock = Mock(side_effect=[start, start + interval_ns - 1, start + interval_ns])
            with patch.object(time, "perf_counter_ns", clock):
                emitted = [collector.m_collect_cycle(buf, buf, 1000, ()) for _ in range(3)]
            assert emitted == [True, False, True]
            latest = collector.m_get_latest().m_get_data()
            assert latest is not None
            assert latest.m_get_timestamp_ns() == start + interval_ns
        except Exception:
            raise
        finally:
            pass

    def test_packet_carries_levels_node_values_and_ring_sums(self) -> None:
        """Input and output levels, every node's values and the xrun sums of all rings."""
        try:
            collector = TelemetryCollectorService(sample_rate=48000, buffer_size=128)
            loud = np.full(128, 0.5, dtype=np.float32)
            quiet = np.full(128, 0.25, dtype=np.float32)
            gate = PassthroughAudioNode(node_id="gate", name="Noise Gate")
            solo = PassthroughAudioNode(node_id="solo", name="Audition Copy")
            gate.m_get_telemetry().m_update_levels(-18.0, -21.0)
            solo.m_get_telemetry().m_update_levels(-30.0, -33.0)

            def read_ring_metrics() -> dict[str, RingBufferMetrics]:
                """Report two rings with different xrun counts."""
                return {
                    "input": RingBufferMetrics(1024, 0, 3, 1),
                    "output": RingBufferMetrics(1024, 0, 2, 6),
                }

            assert collector.m_collect_cycle(
                loud, quiet, 1000, (gate,), read_ring_metrics, audition_nodes=(solo,)
            )
            snap = collector.m_get_snapshot_dict()
            levels = [
                snap[PipelineTelemetryKeys.INPUT_PEAK_DBFS],
                snap[PipelineTelemetryKeys.INPUT_RMS_DBFS],
                snap[PipelineTelemetryKeys.OUTPUT_PEAK_DBFS],
                snap[PipelineTelemetryKeys.OUTPUT_RMS_DBFS],
            ]
            np.testing.assert_allclose(levels, [-6.02, -6.02, -12.04, -12.04], atol=0.01)
            nodes = snap[PipelineTelemetryKeys.NODE_METRICS]
            values = {
                node_id: (node[TelemetryKeys.PEAK_DBFS], node[TelemetryKeys.RMS_DBFS])
                for node_id, node in nodes.items()
            }
            assert values == {"gate": (-18.0, -21.0), "solo": (-30.0, -33.0)}
            assert snap[PipelineTelemetryKeys.OVERRUN_COUNT] == 5
            assert snap[PipelineTelemetryKeys.UNDERRUN_COUNT] == 7
        except Exception:
            raise
        finally:
            pass

    def test_a_short_peak_between_two_packets_is_reported_once(self) -> None:
        """The packet tells the loudest moment since the one before, not its last block."""
        try:
            interval_ns = int(TelemetryConstants.EMIT_INTERVAL_MS * 1_000_000)
            start = 5_000_000_000
            collector = TelemetryCollectorService()
            node = PassthroughAudioNode(node_id="gate", name="Noise Gate")
            buf = np.zeros(128, dtype=np.float32)
            blocks = [(-40.0, -50.0), (-1.0, -9.0), (-40.0, -50.0), (-42.0, -52.0)]
            clock = Mock(
                side_effect=[start, start + 1, start + interval_ns, start + 2 * interval_ns]
            )
            shown = []
            with patch.object(time, "perf_counter_ns", clock):
                for peak, rms in blocks:
                    node.m_get_telemetry().m_update_levels(peak, rms)
                    if collector.m_collect_cycle(buf, buf, 1000, (node,)):
                        snap = collector.m_get_snapshot_dict()
                        values = snap[PipelineTelemetryKeys.NODE_METRICS]["gate"]
                        levels = (values[TelemetryKeys.PEAK_DBFS], values[TelemetryKeys.RMS_DBFS])
                        shown.append(levels)
            assert shown == [(-40.0, -50.0), (-1.0, -9.0), (-42.0, -52.0)]
        except Exception:
            raise
        finally:
            pass

    def test_failed_cycle_is_reported_not_just_skipped(self) -> None:
        """A broken cycle pushes its exception; a packet that is not due pushes nothing."""
        try:
            ring = DspLog.s_GetEventRing()
            collector = TelemetryCollectorService(emit_interval_ms=60_000.0)
            buf = np.zeros(128, dtype=np.float32)
            ring.m_drain(ring.DEFAULT_CAPACITY)
            assert collector.m_collect_cycle(buf, buf, 1000, ())
            assert not collector.m_collect_cycle(buf, buf, 1000, ())
            assert ring.m_drain(ring.DEFAULT_CAPACITY) == []
            assert collector.m_reset()

            def read_ring_metrics() -> dict[str, RingBufferMetrics]:
                """Fail like a broken ring."""
                raise RuntimeError("rings")

            assert not collector.m_collect_cycle(buf, buf, 1000, (), read_ring_metrics)
            assert [event[0] for event in ring.m_drain(ring.DEFAULT_CAPACITY)] == [
                DspEventCode.NODE_EXCEPTION
            ]
        except Exception:
            raise
        finally:
            pass
