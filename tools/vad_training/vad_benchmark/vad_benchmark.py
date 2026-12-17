"""Frame-level benchmark of VAD runners on the same audio: F1, FAR at 2 % FRR, onset latency."""

from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    ResonantCnnRunner,
    SileroVadRunner,
)
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_training_constants import VadTrainingConstants as K


class VadBenchmark:
    """Scores any VadModelRunner against the dataset labels (speech head = column 0)."""

    THRESHOLD: float = 0.5
    TARGET_FRR: float = 0.02
    CLIP_FRAMES: int = 2
    FRAME_MS: float = 1000.0 * K.HOP_SAMPLES / K.SAMPLE_RATE

    def m_run(self, model: Path, test_set: VadDataset) -> ServiceResult[dict[str, float]]:
        """Score the ONNX model plus the Silero and heuristic baselines on the test split."""
        try:
            report: dict[str, float] = {"items": float(test_set.m_size())}
            cnn = ResonantCnnRunner()
            runners: dict[str, Any] = {}
            if cnn.m_load(str(model)).m_is_ok():
                runners["resonant_cnn"] = cnn
            silero = SileroVadRunner()
            if silero.m_load("").m_is_ok():
                runners["silero"] = silero
            runners["heuristic"] = HeuristicVadRunner()
            for name, runner in runners.items():
                scores, labels = self.m_collect_scores(runner, test_set)
                for key, value in self.m_compute_metrics(scores, labels).items():
                    report[f"{name}.{key}"] = value
            return ServiceResult.s_Ok(report, "benchmark done")
        except Exception as exc:
            return ServiceResult.s_Err(f"Benchmark failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def m_collect_scores(self, runner: Any, test_set: VadDataset) -> tuple[np.ndarray, np.ndarray]:
        """Run the runner over every test item; return speech scores and labels [N, T]."""
        try:
            scores, labels = [], []
            out = np.zeros(2, dtype=np.float32)
            hop = int(runner.m_get_hop_samples())
            for i in range(test_set.m_size()):
                res = test_set.m_get_audio_item(i)
                item = res.m_get_data()
                if res.m_is_err() or item is None:
                    continue
                runner.m_reset()
                audio, lab = item
                per_hop = np.zeros(audio.shape[0] // hop, dtype=np.float32)
                for h in range(per_hop.shape[0]):
                    runner.m_infer_into(audio[h * hop : (h + 1) * hop], out)
                    per_hop[h] = 0.0 if np.isnan(out[0]) else out[0]
                centers = ((np.arange(K.SEGMENT_FRAMES) + 0.5) * K.HOP_SAMPLES // hop).astype(int)
                scores.append(per_hop[np.clip(centers, 0, per_hop.shape[0] - 1)])
                labels.append(lab[:, 0])
            if not scores:
                return np.zeros((0, K.SEGMENT_FRAMES)), np.zeros((0, K.SEGMENT_FRAMES))
            return np.stack(scores), np.stack(labels)
        except Exception:
            return np.zeros((0, K.SEGMENT_FRAMES)), np.zeros((0, K.SEGMENT_FRAMES))
        finally:
            pass

    def m_compute_metrics(self, scores: np.ndarray, labels: np.ndarray) -> dict[str, float]:
        """F1, false-alarm rate at 2 % false rejection, onset latency and clipped-onset rate."""
        try:
            if scores.size == 0:
                return {}
            pred = scores >= self.THRESHOLD
            truth = labels >= 0.5
            tp = float(np.sum(pred & truth))
            fp = float(np.sum(pred & ~truth))
            fn = float(np.sum(~pred & truth))
            f1 = 2.0 * tp / max(2.0 * tp + fp + fn, 1.0)
            speech = scores[truth]
            silence = scores[~truth]
            thr = float(np.quantile(speech, self.TARGET_FRR)) if speech.size else 1.0
            far = float(np.mean(silence >= thr)) if silence.size else 0.0
            latencies, clipped, onsets = [], 0, 0
            for s_row, t_row in zip(scores, truth, strict=True):
                starts = np.flatnonzero(t_row & ~np.concatenate(([False], t_row[:-1])))
                for start in starts:
                    onsets += 1
                    hits = np.flatnonzero(s_row[start:] >= self.THRESHOLD)
                    delay = int(hits[0]) if hits.size else K.SEGMENT_FRAMES
                    latencies.append(delay * self.FRAME_MS)
                    clipped += int(delay > self.CLIP_FRAMES)
            return {
                "f1": f1,
                "far_at_2pct_frr": far,
                "onset_latency_ms": float(np.mean(latencies)) if latencies else 0.0,
                "clipped_onset_rate": clipped / onsets if onsets else 0.0,
            }
        except Exception:
            return {}
        finally:
            pass
