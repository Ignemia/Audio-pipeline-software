"""WordAlignmentReader: labels follow word times (FP1-T-01)."""

import numpy as np

from tools.vad_training.word_alignment_reader import WordAlignmentReader

GRID = """
item [1]:
    name = "words"
    intervals [1]:
        xmin = 0.00
        xmax = 0.20
        text = ""
    intervals [2]:
        xmin = 0.20
        xmax = 0.60
        text = "HELLO"
    intervals [3]:
        xmin = 0.60
        xmax = 0.70
        text = "sp"
    intervals [4]:
        xmin = 0.70
        xmax = 1.00
        text = "WORLD"
    name = "phones"
    intervals [1]:
        xmin = 0.00
        xmax = 3.00
        text = "AH"
"""


class TestWordAlignmentReader:
    """Words become 20 ms labels."""

    def test_labels_follow_words(self) -> None:
        """Silence marks and phones are ignored; short gaps are filled, long ones stay."""
        try:
            reader = WordAlignmentReader()
            words = reader.m_read(GRID)
            assert words == [(0.2, 0.6), (0.7, 1.0)]
            labels = reader.m_label_frames(words, 60)
            assert not labels[:10].any() and labels[10:50].all() and not labels[50:].any()
            far = reader.m_label_frames([(0.0, 0.2), (0.8, 1.0)], 60)
            assert not far[10:40].any()
            assert reader.m_read("not a grid") == []
            assert not reader.m_label_frames([], 5).any()
        except Exception:
            raise
        finally:
            pass

    def test_gap_filling_needs_speech_on_both_sides(self) -> None:
        """A short silence at the start or end is not filled."""
        try:
            raw = np.array([False, False, True, False, False, True, False, False])
            filled = WordAlignmentReader().m_fill_gaps(raw)
            assert filled.tolist() == [False, False, True, True, True, True, False, False]
        except Exception:
            raise
        finally:
            pass
