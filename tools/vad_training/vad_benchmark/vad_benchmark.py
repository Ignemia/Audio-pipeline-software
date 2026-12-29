"""Frame-level benchmark of VAD runners on the same audio, overall, per SNR and per vocal style."""

from collections.abc import Mapping

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate import IVadHopScorer, VadOutputColumn
from tools.vad_training.clip_scorer import ClipScorer
from tools.vad_training.enums import VocalStyle
from tools.vad_training.labelled_clip import LabelledClip
from tools.vad_training.vad_dataset import VadDataset
from tools.vad_training.vad_metrics import VadMetrics
from tools.vad_training.vad_training_constants import VadTrainingConstants


class VadBenchmark:
    """Scores the runners it is given on the dataset labels.

    The speech labels come from Silero on the clean clip, so Silero's own score is optimistic;
    use human labels for a final claim.
    """

    def __init__(self, runners: Mapping[str, IVadHopScorer]) -> None:
        """Keep the runners to score, by the name each has in the report."""
        try:
            self.__m_runners: dict[str, IVadHopScorer] = dict(runners)
        except Exception as exc:
            raise RuntimeError("Failed to initialize VadBenchmark") from exc
        finally:
            pass

    def m_run(self, test_set: VadDataset) -> ServiceResult[dict[str, float]]:
        """Score every runner on the same audio.

        SNR rows appear only when speech was really mixed with noise at that SNR (KD-053). Every
        pass reports its scored and skipped items; too many skipped ones are an ERROR.
        """
        try:
            report: dict[str, float] = {}
            message = "benchmark done"
            for snr in (None, *VadTrainingConstants.BENCHMARK_SNR_DB):
                items, last_error = self.m_collect_items(test_set, snr)
                skipped = test_set.m_size() - len(items)
                speech = VadOutputColumn.SPEECH
                speech_frames = float(sum(item.m_labels[:, speech].sum() for item in items))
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
                for name, runner in self.__m_runners.items():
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
        runner: IVadHopScorer,
        items: list[LabelledClip],
        with_styles: bool,
    ) -> bool:
        """Add one runner's metrics, and its F1 per vocal style on the mixed-SNR pass."""
        try:
            scores = self.m_score(runner, items)
            labels = np.stack([item.m_labels[:, VadOutputColumn.SPEECH] for item in items])
            for key, value in VadMetrics.s_Compute(scores, labels).items():
                report[prefix + key] = value
            if with_styles:
                styles = [item.m_style for item in items]
                for style in {s for s in styles if s != VocalStyle.UNSPECIFIED}:
                    rows = np.array([s == style for s in styles])
                    part = VadMetrics.s_Compute(scores[rows], labels[rows])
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
    ) -> tuple[list[LabelledClip], str]:
        """Render the clips once per pass so every runner hears the same.

        Items that cannot be used are left out; the text is the error of the last of them.
        """
        try:
            items: list[LabelledClip] = []
            last_error = ""
            for i in range(test_set.m_size()):
                rendered = test_set.m_get_audio_item(i, snr_db)
                clip = rendered.m_get_data()
                if clip is None:
                    last_error = rendered.m_get_message()
                    continue
                items.append(clip)
            return items, last_error
        except Exception as exc:
            raise RuntimeError(f"Rendering the test items failed: {exc}") from exc
        finally:
            pass

    def m_score(self, runner: IVadHopScorer, items: list[LabelledClip]) -> np.ndarray:
        """Speech scores [N, T]; frame t uses the last hop finished by its end (causal)."""
        try:
            hop = runner.m_get_hop_samples()
            frame_ends = np.arange(VadTrainingConstants.SEGMENT_FRAMES) + 1
            ends = frame_ends * VadTrainingConstants.HOP_SAMPLES // hop
            rows = []
            for clip in items:
                speech = ClipScorer.s_SpeechPerHop(runner, clip.m_audio)
                answered = np.where(np.isnan(speech), 0.0, speech)
                per_hop = np.concatenate((np.zeros(1), answered)).astype(np.float32)
                rows.append(per_hop[ends])
            return np.stack(rows)
        except Exception as exc:
            raise RuntimeError(f"Runner failed: {exc}") from exc
        finally:
            pass
