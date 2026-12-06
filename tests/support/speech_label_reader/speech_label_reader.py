"""Read speech-segment labels (JSON or Audacity label tracks) for gate validation."""

import json
from pathlib import Path

from tests.support.labeled_speech_segment import LabeledSpeechSegment


class SpeechLabelReader:
    """Label formats: <name>.labels.json {"speech_segments":[{"start_s":..,"end_s":..}]}
    or <name>.labels.txt (Audacity export: start<TAB>end<TAB>label, label ignored)."""

    JSON_SUFFIX: str = ".labels.json"
    TXT_SUFFIX: str = ".labels.txt"

    @staticmethod
    def s_ReadJson(path: Path) -> list[LabeledSpeechSegment]:
        """Parse a JSON label file into sorted segments."""
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            segs = [
                LabeledSpeechSegment(float(s["start_s"]), float(s["end_s"]))
                for s in doc["speech_segments"]
            ]
            return sorted(segs, key=lambda s: s.m_start_s)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_ReadAudacity(path: Path) -> list[LabeledSpeechSegment]:
        """Parse an Audacity label track (tab separated) into sorted segments."""
        try:
            segs: list[LabeledSpeechSegment] = []
            for line in path.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split("\t")
                if len(parts) < 2:
                    continue
                segs.append(LabeledSpeechSegment(float(parts[0]), float(parts[1])))
            return sorted(segs, key=lambda s: s.m_start_s)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Read(path: Path) -> list[LabeledSpeechSegment]:
        """Dispatch on file suffix."""
        try:
            if path.name.endswith(SpeechLabelReader.JSON_SUFFIX):
                return SpeechLabelReader.s_ReadJson(path)
            return SpeechLabelReader.s_ReadAudacity(path)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DiscoverCorpus(root: Path) -> list[tuple[Path, Path]]:
        """Return (wav, label file) pairs found under root (empty when root is absent)."""
        try:
            pairs: list[tuple[Path, Path]] = []
            if not root.is_dir():
                return pairs
            for wav in sorted(root.rglob("*.wav")):
                for suffix in (SpeechLabelReader.JSON_SUFFIX, SpeechLabelReader.TXT_SUFFIX):
                    label = wav.with_name(wav.stem + suffix)
                    if label.is_file():
                        pairs.append((wav, label))
                        break
            return pairs
        except Exception:
            raise
        finally:
            pass
