"""FormantFeatureStore features equal the app's detector (FP1-T-03)."""

from pathlib import Path

import numpy as np

from src.dsp_nodes.formant_vad import FormantDetector
from tests.support.formant_model_factory import FormantModelFactory
from tests.support.formant_training_fixtures import FormantTrainingFixtures
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_feature_store.utils import Formant_Scene_Features
from tools.vad_training.formant_scene_mixer import FormantSceneMixer


class TestFormantFeatureStore:
    """Cached features are the app's features."""

    def test_features_equal_runtime_analyzer(self, tmp_path: Path) -> None:
        """Running the app's detector at 16 kHz gives the same 12 values hop by hop."""
        try:
            rng = np.random.default_rng(1)
            audio = (0.05 * rng.standard_normal(16000 * 2)).astype(np.float32)
            audio[16000:20000] *= 5.0
            assert np.abs(audio).max() <= 1.0, "the app clips anything louder than full scale"
            expected = Formant_Scene_Features(audio)
            detector = FormantDetector()
            assert detector.m_configure(16000)
            assert detector.m_load(FormantModelFactory.s_Write(tmp_path / "m.json")).m_is_ok()
            rows = []
            for start in range(0, audio.shape[0], 500):
                part = audio[start : start + 500]
                for hop in range(detector.m_run(part, part.shape[0])):
                    rows.append(detector.m_get_features(hop).copy())
            assert np.allclose(np.array(rows), expected, atol=1e-6)
        except Exception:
            raise
        finally:
            pass

    def test_build_and_load(self, tmp_path: Path) -> None:
        """A split is cached with features, labels and bands of matching sizes."""
        try:
            clips = FormantTrainingFixtures.s_Clips()
            mixer = FormantSceneMixer(
                FormantTrainingFixtures.s_Entries(),
                "train",
                FormantTrainingFixtures.s_Words(),
                FormantTrainingFixtures.s_Bands(),
                [],
                clips.__getitem__,
            )
            store = FormantFeatureStore(tmp_path, workers=1)
            assert store.m_get("train").m_is_err()
            assert store.m_build("train", 6, mixer).m_is_ok()
            data = store.m_get("train").m_get_data()
            assert data is not None
            features, labels, bands = data
            assert features.shape == (6, 500, 16) and labels.shape == (6, 500)
            assert bands.shape == (6, 5, 2)
            assert store.m_build("train", 0, mixer).m_is_err()
        except Exception:
            raise
        finally:
            pass
