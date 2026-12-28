"""Speech labels from LibriSpeech word alignments (TextGrid), independent of any detector."""

import re

import numpy as np

from tools.app_log import AppLog
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K


class WordAlignmentReader:
    """Reads the word tier of a TextGrid and turns it into one label per 20 ms hop."""

    SILENCE_MARKS: frozenset[str] = frozenset({"", "sil", "sp", "<eps>", "spn"})
    INTERVAL_PATTERN: re.Pattern[str] = re.compile(
        r'xmin = ([\d.]+)\s+xmax = ([\d.]+)\s+text = "([^"]*)"'
    )
    PHONE_TIER_MARK: str = 'name = "phones"'

    def m_read(self, text_grid: str) -> list[tuple[float, float]]:
        """Return the (start, end) seconds of every spoken word; silence marks are skipped."""
        try:
            word_tier = text_grid.split(self.PHONE_TIER_MARK)[0]
            spans = []
            for start, end, word in self.INTERVAL_PATTERN.findall(word_tier):
                if word.strip().lower() not in self.SILENCE_MARKS:
                    spans.append((float(start), float(end)))
            return spans
        except Exception as exc:
            return AppLog.s_Handled(exc, [])
        finally:
            pass

    def m_label_frames(self, words: list[tuple[float, float]], frames: int) -> np.ndarray:
        """Label a hop as speech when its middle lies in a word; short gaps are filled."""
        try:
            labels = np.zeros(max(0, frames), dtype=bool)
            middles = (np.arange(labels.shape[0]) + 0.5) * K.HOP_SAMPLES / K.SAMPLE_RATE
            for start, end in words:
                labels |= (middles >= start) & (middles < end)
            return self.m_fill_gaps(labels)
        except Exception as exc:
            return AppLog.s_Handled(exc, np.zeros(max(0, frames), dtype=bool))
        finally:
            pass

    def m_fill_gaps(self, labels: np.ndarray) -> np.ndarray:
        """Fill silences shorter than 200 ms that have speech on both sides."""
        try:
            filled = labels.copy()
            padded = np.concatenate([[True], filled, [True]]).astype(np.int8)
            edges = np.flatnonzero(np.diff(padded))
            for start, stop in zip(edges[::2], edges[1::2], strict=False):
                inside = start > 0 and stop < filled.shape[0]
                if inside and stop - start < K.GAP_FILL_HOPS:
                    filled[start:stop] = True
            return filled
        except Exception as exc:
            return AppLog.s_Handled(exc, labels)
        finally:
            pass
