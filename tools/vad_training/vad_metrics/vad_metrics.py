"""Frame-level metrics of speech scores against speech labels."""

import numpy as np

from src.dsp_math import DspUnitConverter
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadMetrics:
    """F1, false alarms at a fixed false rejection, onset latency and clipped onsets."""

    THRESHOLD: float = 0.5
    TARGET_FRR: float = 0.02
    CLIP_FRAMES: int = 2
    FRAME_MS: float = DspUnitConverter.s_SamplesToMs(
        VadTrainingConstants.HOP_SAMPLES, VadTrainingConstants.SAMPLE_RATE
    )

    @staticmethod
    def s_Compute(scores: np.ndarray, labels: np.ndarray) -> dict[str, float]:
        """Return the metrics of scores [N, T] against labels [N, T]; {} without any item."""
        try:
            if scores.size == 0:
                return {}
            predictions = scores >= VadMetrics.THRESHOLD
            truth = labels >= 0.5
            true_positives = float(np.sum(predictions & truth))
            false_positives = float(np.sum(predictions & ~truth))
            false_negatives = float(np.sum(~predictions & truth))
            speech = scores[truth]
            silence = scores[~truth]
            threshold = float(np.quantile(speech, VadMetrics.TARGET_FRR)) if speech.size else 1.0
            latencies: list[float] = []
            clipped = 0
            for score_row, truth_row in zip(scores, truth, strict=True):
                was_speech = np.concatenate(([False], truth_row[:-1]))
                starts = np.flatnonzero(truth_row & ~was_speech)
                for start in starts:
                    hits = np.flatnonzero(score_row[start:] >= VadMetrics.THRESHOLD)
                    delay = int(hits[0]) if hits.size else VadTrainingConstants.SEGMENT_FRAMES
                    latencies.append(delay * VadMetrics.FRAME_MS)
                    clipped += int(delay > VadMetrics.CLIP_FRAMES)
            errors = false_positives + false_negatives
            f1_score = 2.0 * true_positives / max(2.0 * true_positives + errors, 1.0)
            return {
                VadTrainingConstants.REPORT_F1_KEY: f1_score,
                "far_at_target_frr": float(np.mean(silence >= threshold)) if silence.size else 0.0,
                "onset_latency_ms": float(np.mean(latencies)) if latencies else 0.0,
                "clipped_onset_rate": clipped / len(latencies) if latencies else 0.0,
            }
        except Exception:
            return {}
        finally:
            pass
