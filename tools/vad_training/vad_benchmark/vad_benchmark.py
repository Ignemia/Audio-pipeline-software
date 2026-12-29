"""Frame-level benchmark of VAD runners on the same audio, overall, per SNR and per vocal style."""

from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.speech_gate import (
    HeuristicVadRunner,
    ResonantCnnRunner,
    SileroVadRunner,
    VadOutputColumn,
)
from tools.vad_training.enums import VocalStyle
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_training_constants import VadTrainingConstants
from tools.vad_training.webrtc_vad_runner import WebrtcVadRunner


class VadBenchmark:
    """Scores the CNN against Silero, WebRTC VAD and the heuristic on the dataset labels.

    The speech labels come from Silero on the clean clip, so Silero's own score is optimistic;
    use human labels for a final claim.
    """

    THRESHOLD: float = 0.5
    TARGET_FRR: float = 0.02
    CLIP_FRAMES: int = 2
    FRAME_MS: float = DspUnitConverter.s_SamplesToMs(
        VadTrainingConstants.HOP_SAMPLES, VadTrainingConstants.SAMPLE_RATE
    )
    MODEL_KEY: str = "resonant_cnn"
    REFERENCE_KEY: str = "silero"
    ACCEPT_F1_DELTA: float = 0.02

    def m_run(self, model: Path, test_set: VadDataset) -> ServiceResult[dict[str, float]]:
        """Score every available runner; ERROR when the requested model cannot be loaded.

        SNR rows appear only when speech was really mixed with noise at that SNR (KD-053). Every
        pass reports its scored and skipped items; too many skipped ones are an ERROR.
        """
        try:
            cnn = ResonantCnnRunner()
            loaded = cnn.m_load(str(model))
            if loaded.m_is_err():
                return ServiceResult.s_Err(loaded.m_get_message(), StatusCode.ERROR)
            runners: dict[str, Any] = {self.MODEL_KEY: cnn, "heuristic": HeuristicVadRunner()}
            silero, webrtc = SileroVadRunner(), WebrtcVadRunner()
            if silero.m_load("").m_is_ok():
                runners[self.REFERENCE_KEY] = silero
            if webrtc.m_load().m_is_ok():
                runners["webrtc"] = webrtc
            report: dict[str, float] = {}
            message = "benchmark done"
            for snr in (None, *VadTrainingConstants.BENCHMARK_SNR_DB):
                items, last_error = self.m_collect_items(test_set, snr)
                skipped = test_set.m_size() - len(items)
                speech_frames = float(sum(item[1].sum() for item in items))
                suffix = "" if snr is None else f"snr_{snr:g}db."
                if snr is not None and speech_frames == 0.0:
                    message = "done without SNR rows: no usable noise clip in the test set"
                    continue
                if not items:
                    return ServiceResult.s_Err(
                        f"no readable test item: {last_error}", StatusCode.ERROR
                    )
                if skipped > VadTrainingConstants.MAX_SKIPPED_FRACTION * test_set.m_size():
                    unusable = f"{skipped} of {test_set.m_size()} {suffix}items were not usable"
                    return ServiceResult.s_Err(f"{unusable}: {last_error}", StatusCode.ERROR)
                if snr is None:
                    if speech_frames == 0.0:
                        return ServiceResult.s_Err("test set has no speech label", StatusCode.ERROR)
                    report["speech_frames"] = speech_frames
                report[f"{suffix}items"] = float(len(items))
                report[f"{suffix}skipped"] = float(skipped)
                for name, runner in runners.items():
                    self.__m_report(report, f"{name}.{suffix}", runner, items, snr is None)
            return ServiceResult.s_Ok(report, message)
        except Exception as exc:
            return ServiceResult.s_Err(f"Benchmark failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    def __m_report(
        self,
        report: dict[str, float],
        prefix: str,
        runner: Any,
        items: list[tuple[np.ndarray, np.ndarray, VocalStyle]],
        with_styles: bool,
    ) -> bool:
        """Add one runner's metrics, and its F1 per vocal style on the mixed-SNR pass."""
        try:
            scores = self.m_score(runner, items)
            labels = np.stack([item[1] for item in items])
            for key, value in self.m_compute_metrics(scores, labels).items():
                report[prefix + key] = value
            if with_styles:
                styles = [item[2] for item in items]
                for style in {s for s in styles if s != VocalStyle.UNSPECIFIED}:
                    rows = np.array([s == style for s in styles])
                    part = self.m_compute_metrics(scores[rows], labels[rows])
                    f1_key = VadTrainingConstants.REPORT_F1_KEY
                    style_key = f"{VadTrainingConstants.REPORT_STYLE_PREFIX}{style.value}.{f1_key}"
                    report[prefix + style_key] = part[f1_key]
            return True
        except Exception as exc:
            raise RuntimeError(f"Scoring failed: {exc}") from exc
        finally:
            pass

    def m_collect_items(
        self, test_set: VadDataset, snr_db: float | None
    ) -> tuple[list[tuple[np.ndarray, np.ndarray, VocalStyle]], str]:
        """Render (audio, speech labels, style) once per pass so every runner hears the same.

        Items that cannot be used are left out; the text is the error of the last of them.
        """
        try:
            test_set.m_set_snr(snr_db)
            items: list[tuple[np.ndarray, np.ndarray, VocalStyle]] = []
            last_error = ""
            for i in range(test_set.m_size()):
                rendered = test_set.m_get_audio_item(i)
                data = rendered.m_get_data()
                if data is None:
                    last_error = rendered.m_get_message()
                    continue
                speech = data[1][:, VadOutputColumn.SPEECH]
                items.append((data[0], speech, test_set.m_get_entry(i).m_style))
            return items, last_error
        except Exception as exc:
            raise RuntimeError(f"Rendering the test items failed: {exc}") from exc
        finally:
            test_set.m_set_snr(None)

    def m_score(
        self, runner: Any, items: list[tuple[np.ndarray, np.ndarray, VocalStyle]]
    ) -> np.ndarray:
        """Speech scores [N, T]; frame t uses the last hop finished by its end (causal)."""
        try:
            hop = int(runner.m_get_hop_samples())
            frame_ends = np.arange(VadTrainingConstants.SEGMENT_FRAMES) + 1
            ends = frame_ends * VadTrainingConstants.HOP_SAMPLES // hop
            out = np.zeros(len(VadOutputColumn), dtype=np.float32)
            rows = []
            for audio, _, _ in items:
                runner.m_reset()
                per_hop = np.zeros(audio.shape[0] // hop + 1, dtype=np.float32)
                for h in range(per_hop.shape[0] - 1):
                    runner.m_infer_into(audio[h * hop : (h + 1) * hop], out)
                    speech = out[VadOutputColumn.SPEECH]
                    per_hop[h + 1] = 0.0 if np.isnan(speech) else speech
                rows.append(per_hop[ends])
            return np.stack(rows)
        except Exception as exc:
            raise RuntimeError(f"Runner failed: {exc}") from exc
        finally:
            pass

    def m_check_acceptance(self, report: dict[str, float]) -> ServiceResult[bool]:
        """Gate T-13002-09: F1 within 2 points of Silero, better on whisper and yell."""
        try:
            model, reference = f"{self.MODEL_KEY}.", f"{self.REFERENCE_KEY}."
            f1_key = VadTrainingConstants.REPORT_F1_KEY
            gap = report[reference + f1_key] - report[model + f1_key]
            if gap > self.ACCEPT_F1_DELTA:
                return ServiceResult.s_Err(f"F1 is {gap:.3f} below Silero", StatusCode.ERROR, False)
            for style in (VocalStyle.WHISPER, VocalStyle.YELL):
                key = f"{VadTrainingConstants.REPORT_STYLE_PREFIX}{style.value}.{f1_key}"
                if report[model + key] <= report[reference + key]:
                    failed = f"not better than Silero on {style.value}"
                    return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
            return ServiceResult.s_Ok(True, "acceptance gate met")
        except KeyError as exc:
            missing = f"acceptance needs {exc} (Silero model, whisper and yell clips)"
            return ServiceResult.s_Err(missing, StatusCode.ERROR, False)
        except Exception as exc:
            return ServiceResult.s_Err(f"Acceptance failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_compute_metrics(self, scores: np.ndarray, labels: np.ndarray) -> dict[str, float]:
        """F1, false-alarm rate at TARGET_FRR, onset latency and clipped-onset rate."""
        try:
            if scores.size == 0:
                return {}
            predictions = scores >= self.THRESHOLD
            truth = labels >= 0.5
            true_positives = float(np.sum(predictions & truth))
            false_positives = float(np.sum(predictions & ~truth))
            false_negatives = float(np.sum(~predictions & truth))
            speech = scores[truth]
            silence = scores[~truth]
            threshold = float(np.quantile(speech, self.TARGET_FRR)) if speech.size else 1.0
            latencies: list[float] = []
            clipped = 0
            for score_row, truth_row in zip(scores, truth, strict=True):
                starts = np.flatnonzero(truth_row & ~np.concatenate(([False], truth_row[:-1])))
                for start in starts:
                    hits = np.flatnonzero(score_row[start:] >= self.THRESHOLD)
                    delay = int(hits[0]) if hits.size else VadTrainingConstants.SEGMENT_FRAMES
                    latencies.append(delay * self.FRAME_MS)
                    clipped += int(delay > self.CLIP_FRAMES)
            return {
                VadTrainingConstants.REPORT_F1_KEY: 2.0 * true_positives / max(
                    2.0 * true_positives + false_positives + false_negatives, 1.0
                ),
                "far_at_target_frr": float(np.mean(silence >= threshold)) if silence.size else 0.0,
                "onset_latency_ms": float(np.mean(latencies)) if latencies else 0.0,
                "clipped_onset_rate": clipped / len(latencies) if latencies else 0.0,
            }
        except Exception:
            return {}
        finally:
            pass
