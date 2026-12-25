"""Specialists: their labels, their rule, their start networks and their exam."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as App
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure

pytest.importorskip("neat")


class TestSpecialistQuestions:
    """Every specialist answers one question about the scenes everybody trains on."""

    def test_only_the_own_sound_counts(self, tmp_path: Path) -> None:
        """Features stay, the own sound is 1 and all others 0; a missing split is an error."""
        try:
            labels = np.tile(np.arange(4, dtype=np.int8), (2, 5))
            features = np.ones((2, 20, K.BAND_COUNT), dtype=np.float32)
            np.savez(tmp_path / "features_dev.npz", features=features, labels=labels,
                     bands=np.zeros((2, 10)))
            for kind in VoiceKind:
                store = SpecialistFeatureStore(tmp_path, kind)
                data = store.m_get("dev").m_get_data()
                assert data is not None and np.array_equal(data[0], features)
                assert np.array_equal(data[1] == 1, labels == int(kind))
                assert set(np.unique(data[1])) == {0, 1} and data[1].dtype == labels.dtype
                assert store.m_get("train").m_is_err()
        except Exception:
            raise
        finally:
            pass

    def test_rule_asks_one_question_and_shares_the_size(self) -> None:
        """Four networks at the limit and what joins them stay within the user's limit."""
        try:
            user = TrainingRating()
            user.m_from_dict({"neurons_acceptable_max": 128, "neurons_goldilocks_max": 48,
                              "links_acceptable_max": 2048, "links_goldilocks_max": 512})
            rule = SpecialistRule.s_Make(user)
            assert rule.m_neurons_acceptable_max == 30 and rule.m_neurons_goldilocks_max == 10
            assert 4 * rule.m_links_acceptable_max + 10 <= 2048
            assert rule.m_size_cut(0, 0) == 0.0 < rule.m_size_cut(31, 0)
            labels = np.zeros((1, 200), dtype=np.int8)
            labels[:, 100:] = 1
            outputs = np.zeros((1, 200, N.OUTPUT_COUNT))
            outputs[:, :, 0] = labels - 0.5
            facts = Rating_Measure(outputs, labels, np.full((1, 10), np.nan))
            assert rule.m_quality(facts) == pytest.approx(1.0)
            outputs[:, :, 0] *= -1.0
            assert rule.m_quality(Rating_Measure(outputs, labels, np.full((1, 10), np.nan))) < 0.1
            assert user.m_kinds_power > 0.0, "the user's rule is left alone"
        except Exception:
            raise
        finally:
            pass

    def test_founder_answers_like_its_source(self, tmp_path: Path) -> None:
        """Noise is the gate turned round; a voice needs the gate and its own name."""
        try:
            sound = np.random.default_rng(3).normal(0.0, 1.0, (50, K.BAND_COUNT))
            for best in Networks.c_Genomes(tmp_path, 12, 0.8)[-3:]:
                for ends in [ends for ends in best.connections if 0 <= ends[0] < N.OUTPUT_COUNT
                             and ends[0] != N.OPEN]:
                    del best.connections[ends]  # what is remembered of other outputs is lost
                whole = App.c_App(best, sound)
                for kind in VoiceKind:
                    made = SpecialistFounder.s_Make(best, kind)
                    found = App.c_App(made, sound)
                    wanted = -whole[:, 0]
                    if kind != VoiceKind.NONE:
                        wanted = np.tanh(2.0 * (whole[:, 0] + whole[:, int(kind)]) - 1.0)
                    assert np.abs(whole[:, 0]).max() > 0.01
                    assert np.allclose(found[:, 0], wanted), kind.name
                    assert not found[:, 1:].any()
                    assert LayerDepthBuilder.s_Driven(made) == [N.OPEN]
        except Exception:
            raise
        finally:
            pass

    def test_exam_counts_both_sides(self) -> None:
        """Always no is right in half; confusing one other sound shows up under its name."""
        try:
            labels = np.repeat(np.array([[0, 2, 0, 1, 0, 3]], dtype=np.int8), 150, axis=1)
            outputs = np.full((*labels.shape, N.OUTPUT_COUNT), -1.0)
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER)
            assert facts["right"] == 0.5 and facts["own"] == 0.0 and not facts["reached"]
            outputs[labels == 2] = 1.0
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER)
            assert facts["right"] == 1.0 and facts["reached"]
            outputs[labels == 3] = 1.0
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER)
            assert facts["refused"] == {"none": 1.0, "speech": 1.0, "singing": 0.0}
            assert facts["right"] == pytest.approx(5 / 6) and not facts["reached"]
            nothing = SpecialistExam.s_Measure(outputs, labels * 0, VoiceKind.WHISPER)
            assert nothing["right"] is None and not nothing["reached"]
        except Exception:
            raise
        finally:
            pass
