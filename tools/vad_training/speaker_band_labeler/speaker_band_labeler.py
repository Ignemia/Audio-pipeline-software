"""Turns all clean recordings of one speaker into the five bands the network should output."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.lpc_formant_tracker import LpcFormantTracker


class SpeakerBandLabeler:
    """Band per formant: 10th to 90th percentile of its frequencies plus a margin, in limits."""

    MIN_VALUES: int = 20

    def __init__(self, tracker: LpcFormantTracker | None = None) -> None:
        """Bind the formant tracker."""
        try:
            self.__m_tracker: LpcFormantTracker = (
                tracker if tracker is not None else LpcFormantTracker()
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize SpeakerBandLabeler") from exc
        finally:
            pass

    def m_tracks(self, clips: list[tuple[np.ndarray, np.ndarray]]) -> list[np.ndarray]:
        """Track every (audio, hop labels) clip and keep the hops that hold speech.

        The speaker's median pitch over all clips picks the search ranges.
        """
        try:
            pitches = [self.__m_tracker.m_pitch(audio) for audio, _ in clips]
            found = np.concatenate(pitches) if pitches else np.zeros(0)
            high = not found.shape[0] or float(np.median(found)) > K.VOICE_SPLIT_HZ
            tracks = []
            for audio, labels in clips:
                track = self.__m_tracker.m_track(audio, high)
                count = min(track.shape[0], labels.shape[0])
                tracks.append(track[:count][labels[:count]])
            return tracks
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_label(self, tracks: list[np.ndarray]) -> ServiceResult[np.ndarray]:
        """Return (5, 2) base and range in Hz; NaN for a formant with too few values."""
        try:
            stacked = np.concatenate(tracks) if tracks else np.zeros((0, N.FORMANT_COUNT))
            bands = np.full((N.FORMANT_COUNT, 2), np.nan)
            for formant in range(N.FORMANT_COUNT):
                values = stacked[:, formant]
                values = values[np.isfinite(values)]
                if values.shape[0] < self.MIN_VALUES:
                    continue
                low = float(np.percentile(values, K.LABEL_LOW_PERCENTILE)) - K.LABEL_MARGIN_HZ
                high = float(np.percentile(values, K.LABEL_HIGH_PERCENTILE)) + K.LABEL_MARGIN_HZ
                bands[formant] = self.c_Clamp(formant, low, high)
            if not np.isfinite(bands).any():
                return ServiceResult.s_Err("Too few formant values", StatusCode.ERROR)
            return ServiceResult.s_Ok(bands, "speaker bands")
        except Exception as exc:
            AppLog.s_Failed(exc)
            return ServiceResult.s_Err(f"Band labelling failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def c_Clamp(formant: int, low: float, high: float) -> tuple[float, float]:
        """Return (base, range) inside the limits the network can express."""
        try:
            base_low, base_high = N.BASE_LIMITS_HZ[formant]
            range_low, range_high = N.RANGE_LIMITS_HZ[formant]
            base = min(base_high, max(base_low, low))
            width = min(range_high, max(range_low, high - base))
            return base, min(width, N.MAX_EDGE_HZ - base)
        except Exception as exc:
            raise ValueError(f"cannot clamp formant {formant}: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_AverageBands(speakers: list[np.ndarray]) -> np.ndarray:
        """Return the mean bands of many speakers: a fixed-band baseline."""
        try:
            return np.nanmean(np.stack(speakers), axis=0)
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros((N.FORMANT_COUNT, 2)))
        finally:
            pass

    @staticmethod
    def s_ToTargets(bands: np.ndarray) -> np.ndarray:
        """Map (5, 2) bands to the network output space (-1, 1): base 1, range 1, base 2, ..."""
        try:
            targets = np.zeros(2 * N.FORMANT_COUNT)
            for formant in range(N.FORMANT_COUNT):
                for part, limits in enumerate((N.BASE_LIMITS_HZ, N.RANGE_LIMITS_HZ)):
                    low, high = limits[formant]
                    position = np.log(bands[formant, part] / low) / np.log(high / low)
                    targets[2 * formant + part] = np.clip(2.0 * position - 1.0, -1.0, 1.0)
            return targets
        except Exception as exc:
            return AppLog.s_Handled(exc, np.full(2 * N.FORMANT_COUNT, np.nan))
        finally:
            pass
