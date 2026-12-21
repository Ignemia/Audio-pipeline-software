"""Model files: round trip, and every defect is an error result (FP1-I-10)."""

import copy
import json
from pathlib import Path
from typing import Any

import numpy as np

from src.dsp_nodes.formant_vad import FormantDetector, FormantVadConstants, SpeechNetworkWeights
from tests.support.formant_model_factory import FormantModelFactory


class TestSpeechNetworkWeights:
    """Nothing in a model file may raise or run unchecked."""

    def test_round_trip(self) -> None:
        """Saving and loading gives the same arrays."""
        try:
            original = FormantModelFactory.s_LevelNetwork()
            text = json.dumps(original.m_to_dict())
            loaded = SpeechNetworkWeights.s_FromDict(json.loads(text)).m_get_data()
            assert loaded is not None
            for name in ("m_mean", "m_std", "m_layers", "m_weights", "m_bias", "m_leak"):
                assert np.array_equal(getattr(original, name), getattr(loaded, name)), name
            assert loaded.m_output_count == original.m_output_count
        except Exception:
            raise
        finally:
            pass

    def test_rejects_bad_networks(self) -> None:
        """Each single defect gives an error with a reason."""
        try:
            good: dict[str, Any] = FormantModelFactory.s_LevelNetwork().m_to_dict()
            too_many = FormantVadConstants.MAX_NODES + 1
            changes: dict[str, dict[str, Any]] = {
                "nan weight": {"links": [[0, 0, float("nan")]]},
                "link outside": {"links": [[0, 99, 1.0]]},
                "negative link": {"links": [[-1, 0, 1.0]]},
                "short std": {"std": [1.0]},
                "zero std": {"std": [0.0] * 12},
                "leak zero": {"leak": [0.0] * 7},
                "leak above one": {"leak": [1.5] * 7},
                "short bias": {"bias": [0.0]},
                "unsorted layers": {"layers": [1, 0, 1, 1, 1, 1, 1]},
                "too deep": {"layers": [9] * 7},
                "too many nodes": {"layers": [0] * too_many},
                "no outputs": {"outputs": 0},
                "text": {"mean": "abc"},
            }
            for name, change in changes.items():
                broken = {**copy.deepcopy(good), **change}
                result = SpeechNetworkWeights.s_FromDict(broken)
                assert result.m_is_err() and result.m_get_message(), name
            for name in good:
                missing = {key: value for key, value in good.items() if key != name}
                assert SpeechNetworkWeights.s_FromDict(missing).m_is_err(), name
            assert SpeechNetworkWeights.s_FromDict([1, 2]).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_rejects_bad_model_files(self, tmp_path: Path) -> None:
        """Missing, oversized, damaged, LFS-pointer and wrong-schema files are explained."""
        try:
            document = FormantModelFactory.s_Document()
            main = document[FormantVadConstants.KEY_NETWORKS]
            assert isinstance(main, dict)
            contents = {
                "not json": "{",
                "list": "[]",
                "schema": json.dumps({**document, FormantVadConstants.KEY_SCHEMA: 99}),
                "no main": json.dumps({**document, FormantVadConstants.KEY_NETWORKS: {}}),
                "large": " " * (FormantVadConstants.MAX_FILE_BYTES + 1),
                "pointer": "version https://git-lfs.github.com/spec/v1\noid sha256:0\nsize 1\n",
            }
            for name, text in contents.items():
                path = tmp_path / f"{name}.json"
                path.write_text(text, encoding="utf-8")
                detector = FormantDetector()
                result = detector.m_load(str(path))
                assert result.m_is_err() and not detector.m_is_ready(), name
                if name == "pointer":
                    assert "git lfs pull" in result.m_get_message()
            assert FormantDetector().m_load(str(tmp_path / "none.json")).m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_failed_load_keeps_the_running_network(self, tmp_path: Path) -> None:
        """A bad file does not take away a working model."""
        try:
            detector = FormantDetector()
            path = FormantModelFactory.s_Write(tmp_path / "good.json")
            assert detector.m_load(path).m_is_ok()
            assert detector.m_load(str(tmp_path / "missing.json")).m_is_err()
            assert detector.m_is_ready()
        except Exception:
            raise
        finally:
            pass
