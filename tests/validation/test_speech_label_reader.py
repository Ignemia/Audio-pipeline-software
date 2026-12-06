"""Label-file parsing and corpus discovery for gate validation."""

import json
from pathlib import Path

from tests.support.speech_label_reader import SpeechLabelReader


class TestSpeechLabelReader:
    """JSON and Audacity formats, sorting, and wav/label pairing."""

    def test_json_and_audacity_formats_agree(self, tmp_path: Path) -> None:
        """Both label formats yield the same sorted segments."""
        try:
            js = tmp_path / "a.labels.json"
            js.write_text(
                json.dumps(
                    {
                        "speech_segments": [
                            {"start_s": 2.0, "end_s": 3.0},
                            {"start_s": 0.5, "end_s": 1.0},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            tx = tmp_path / "b.labels.txt"
            tx.write_text("2.0\t3.0\tspeech\n0.5\t1.0\tspeech\n\n", encoding="utf-8")
            a = SpeechLabelReader.s_Read(js)
            b = SpeechLabelReader.s_Read(tx)
            assert [(s.m_start_s, s.m_end_s) for s in a] == [(0.5, 1.0), (2.0, 3.0)]
            assert [(s.m_start_s, s.m_end_s) for s in b] == [(s.m_start_s, s.m_end_s) for s in a]
        except Exception:
            raise
        finally:
            pass

    def test_discover_corpus_pairs_wavs_with_labels(self, tmp_path: Path) -> None:
        """Only wavs with a sibling label file are returned; a missing root is empty."""
        try:
            (tmp_path / "x.wav").write_bytes(b"")
            (tmp_path / "x.labels.json").write_text('{"speech_segments": []}', encoding="utf-8")
            (tmp_path / "y.wav").write_bytes(b"")
            pairs = SpeechLabelReader.s_DiscoverCorpus(tmp_path)
            assert [p[0].name for p in pairs] == ["x.wav"]
            assert SpeechLabelReader.s_DiscoverCorpus(tmp_path / "absent") == []
        except Exception:
            raise
        finally:
            pass
