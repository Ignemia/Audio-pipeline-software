"""VadBenchmark metrics on synthetic score/label arrays (no model needed)."""

import numpy as np

from tools.vad_training.vad_benchmark import VadBenchmark


class TestVadBenchmark:
    """F1, FAR at 2 % FRR, onset latency and clipped-onset rate."""

    def test_perfect_detector_scores_one(self) -> None:
        """Scores equal to the labels give F1 = 1, no false alarms and zero onset latency."""
        try:
            labels = np.zeros((2, 100))
            labels[:, 20:60] = 1.0
            metrics = VadBenchmark().m_compute_metrics(labels.copy(), labels)
            assert metrics["f1"] == 1.0 and metrics["far_at_2pct_frr"] == 0.0
            assert metrics["onset_latency_ms"] == 0.0 and metrics["clipped_onset_rate"] == 0.0
        except Exception:
            raise
        finally:
            pass

    def test_late_detector_reports_latency_and_clipping(self) -> None:
        """A detector firing 5 frames (100 ms) late clips every onset."""
        try:
            labels = np.zeros((1, 100))
            labels[0, 20:60] = 1.0
            scores = np.zeros((1, 100))
            scores[0, 25:60] = 0.9
            metrics = VadBenchmark().m_compute_metrics(scores, labels)
            assert metrics["onset_latency_ms"] == 100.0
            assert metrics["clipped_onset_rate"] == 1.0
            assert 0.8 < metrics["f1"] < 1.0
        except Exception:
            raise
        finally:
            pass

    def test_empty_input_returns_no_metrics(self) -> None:
        """No scored items -> empty report instead of an exception."""
        try:
            empty = np.zeros((0, 100))
            assert VadBenchmark().m_compute_metrics(empty, empty) == {}
        except Exception:
            raise
        finally:
            pass
