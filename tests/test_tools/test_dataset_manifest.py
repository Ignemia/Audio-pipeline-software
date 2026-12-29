"""Licence rules of the training manifest (T-13002-01): only CC0 / CC-BY may ship."""

from pathlib import Path

import pytest

from src.common import AtomicFileWriter
from tools.vad_training.dataset_manifest import DatasetManifest
from tools.vad_training.enums import ManifestRole
from tools.vad_training.manifest_entry import ManifestEntry


class TestDatasetManifest:
    """NC sources never ship, FSD50K is filtered per clip, attribution lists shippable data."""

    def test_only_cc0_cc_by_entries_are_shippable(self) -> None:
        """EARS (CC BY-NC) and LibriVAD (CC BY-NC-SA) stay evaluation-only."""
        try:
            m = DatasetManifest()
            m.m_add(ManifestEntry("a.wav", "LibriSpeech", "CC-BY-4.0", ManifestRole.SPEECH))
            m.m_add(ManifestEntry("b.wav", "Common", "CC0-1.0", ManifestRole.SPEECH))
            m.m_add(ManifestEntry("c.wav", "EARS", "CC-BY-NC-4.0", ManifestRole.SPEECH))
            m.m_add(ManifestEntry("d.wav", "LibriVAD", "CC-BY-NC-SA-4.0", ManifestRole.SPEECH))
            shippable = {e.m_source for e in m.m_iter_shippable()}
            assert shippable == {"LibriSpeech", "Common"}
            assert len(m.m_iter_all()) == 4
        except Exception:
            raise
        finally:
            pass

    def test_fsd50k_clip_filtering(self) -> None:
        """CC0 + CC-BY clips only; voice classes are dropped, singing is kept as SINGING."""
        try:
            m = DatasetManifest()
            assert m.m_add_fsd50k_clip("k.wav", "CC-BY-4.0", ["Keyboard_typing"])
            assert not m.m_add_fsd50k_clip("nc.wav", "CC-BY-NC-4.0", ["Keyboard_typing"])
            assert not m.m_add_fsd50k_clip("sp.wav", "CC0-1.0", ["Speech", "Door"])
            assert not m.m_add_fsd50k_clip("wh.wav", "CC0-1.0", ["Whispering"])
            assert m.m_add_fsd50k_clip("si.wav", "CC0-1.0", ["Male_singing"])
            roles = {e.m_path: e.m_role for e in m.m_iter_all()}
            assert roles == {"k.wav": ManifestRole.NOISE, "si.wav": ManifestRole.SINGING}
        except Exception:
            raise
        finally:
            pass

    def test_json_round_trip_and_attribution(self, tmp_path: Path) -> None:
        """Save/load keeps every entry; ATTRIBUTION.md lists only shippable sources."""
        try:
            m = DatasetManifest()
            m.m_add(ManifestEntry("a.wav", "LibriSpeech", "CC-BY-4.0", ManifestRole.SPEECH, "s1"))
            m.m_add(ManifestEntry("c.wav", "EARS", "CC-BY-NC-4.0", ManifestRole.SPEECH, "s2"))
            path = tmp_path / "manifest.json"
            assert m.m_save(path)
            loaded = DatasetManifest()
            assert loaded.m_load(path).m_is_ok() and len(loaded.m_iter_all()) == 2
            out = tmp_path / "ATTRIBUTION.md"
            assert loaded.m_write_attribution(out)
            text = out.read_text(encoding="utf-8")
            assert "LibriSpeech" in text and "EARS" not in text
        except Exception:
            raise
        finally:
            pass

    def test_bad_manifest_is_an_error_result(self, tmp_path: Path) -> None:
        """Malformed files return ERROR and keep the previous entries."""
        try:
            m = DatasetManifest()
            m.m_add(ManifestEntry("a.wav", "S", "CC0-1.0", ManifestRole.NOISE))
            bad = tmp_path / "bad.json"
            bad.write_text('{"entries": [{"path": "x"}]}', encoding="utf-8")
            assert m.m_load(bad).m_is_err()
            assert len(m.m_iter_all()) == 1
            assert m.m_load(tmp_path / "missing.json").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_a_write_that_does_not_finish_keeps_the_old_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Manifest and attribution are replaced as a whole or not at all."""
        try:

            def refuse(_source: Path, _target: Path) -> bool:
                """Stand for a write that is stopped before the new file is in place."""
                raise OSError("stopped")

            manifest_file, credits_file = tmp_path / "m.json", tmp_path / "ATTRIBUTION.md"
            manifest_file.write_text("old", encoding="utf-8")
            credits_file.write_text("old", encoding="utf-8")
            monkeypatch.setattr(AtomicFileWriter, "s_Replace", refuse)
            manifest = DatasetManifest()
            assert not manifest.m_save(manifest_file)
            assert not manifest.m_write_attribution(credits_file)
            assert manifest_file.read_text(encoding="utf-8") == "old"
            assert credits_file.read_text(encoding="utf-8") == "old"
            assert sorted(e.name for e in tmp_path.iterdir()) == ["ATTRIBUTION.md", "m.json"]
        except Exception:
            raise
        finally:
            pass

    def test_every_author_is_credited_once(self, tmp_path: Path) -> None:
        """KD-041: CC-BY clips of one source keep each distinct credit."""
        try:
            m = DatasetManifest()
            for path, credit in (("a", "by Alice"), ("b", "by Bob"), ("c", "by Alice")):
                assert m.m_add_fsd50k_clip(path, "CC-BY-4.0", ["Door"], credit)
            out = tmp_path / "ATTRIBUTION.md"
            assert m.m_write_attribution(out)
            text = out.read_text(encoding="utf-8")
            assert "FSD50K: 3 clips" in text
            assert text.count("by Alice") == 1 and text.count("by Bob") == 1
        except Exception:
            raise
        finally:
            pass
