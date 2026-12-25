"""Specialists: their labels, their rule, their start networks and their exam."""

from pathlib import Path

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as App
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.layer_depth_builder import LayerDepthBuilder
from tools.vad_training.specialist_exam import SpecialistExam
from tools.vad_training.specialist_feature_store import SpecialistFeatureStore
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.specialist_rule import SpecialistRule
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.teacher_rating.utils import Teacher_Losses
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure

pytest.importorskip("neat")


class TestSpecialistQuestions:
    """Every specialist answers one question about the scenes everybody trains on."""

    def test_only_the_own_sound_counts(self, tmp_path: Path) -> None:
        """Features stay, the own sound is 1 and every other one keeps its own refusal."""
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
                others = labels != int(kind)
                assert np.array_equal(data[1][others], -labels[others])
                assert data[1].dtype == labels.dtype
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
            labels[:, 60:100] = -2
            nothing = np.full((1, 10), np.nan)
            outputs = np.zeros((1, 200, N.OUTPUT_COUNT))
            outputs[:, :, 0] = labels - 0.5
            assert rule.m_quality(Rating_Measure(outputs, labels, nothing, rule)) == 1.0
            for answers, right in ((labels * 0 + 1.0, 0.6), (labels * 0 - 1.0, 0.4),
                                   (np.where(labels == 0, 1.0, labels), 0.9),
                                   (np.where(labels == -2, 1.0, labels - 0.5), 0.7)):
                outputs[:, :, 0] = answers  # always yes, always no, noise let through, a mix-up
                facts = Rating_Measure(outputs, labels, nothing, rule)
                assert rule.m_quality(facts) == pytest.approx(right)
                assert TrainingRating.s_Opening(facts) == pytest.approx(right)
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

    def test_first_moments_of_another_voice_are_not_asked(self) -> None:
        """200 ms are ten hops; a short pause does not begin a voice anew, noise always counts."""
        try:
            line = [0] * 5 + [2] * 20 + [0] * 5 + [2] * 5 + [0] * 20 + [2] * 15 + [1] * 10
            labels = np.array([line], dtype=np.int8)
            made = SpecialistFeatureStore.s_Labels(labels, VoiceKind.SPEECH, 200.0)[0]
            left = SpecialistFeatureStore.NOT_ASKED
            assert (made[:5] == 0).all() and (made[5:15] == left).all()
            assert (made[15:25] == -2).all() and (made[30:35] == -2).all()
            assert (made[55:65] == left).all() and (made[65:70] == -2).all()
            assert (made[70:] == SpecialistFeatureStore.MINE).all(), "the own sound always counts"
            noise = SpecialistFeatureStore.s_Labels(labels, VoiceKind.NONE, 200.0)[0]
            assert not (noise == left).any()
        except Exception:
            raise
        finally:
            pass

    def test_training_error_has_the_same_shares(self) -> None:
        """Rare and frequent sounds count by the rule, for NEAT, HYBRID and GRU alike."""
        try:
            torch = pytest.importorskip("torch")
            rule, teacher = SpecialistRule.s_Make(TrainingRating()), TeacherRating()
            teacher.m_from_dict(rule.m_to_dict())
            kinds = torch.zeros((1, 200), dtype=torch.int8)
            kinds[:, 60:70], kinds[:, 70:72], kinds[:, 72:80] = 1, -2, -3
            targets = torch.full((1, 10), float("nan"))

            def Error(**wrong: float) -> float:
                """Return the error when these sounds are answered wrongly."""
                answers = torch.where(kinds == 1, 1.0, -1.0)
                for name, code in (("own", 1), ("whisper", -2), ("singing", -3), ("noise", 0)):
                    if name in wrong:
                        answers[kinds == code] *= -1.0
                outputs = torch.zeros((1, 1, 200, N.OUTPUT_COUNT))
                outputs[0, :, :, 0] = answers
                first = float(Formant_Losses(torch, rule, outputs, kinds, targets, False)[0])
                again = float(Teacher_Losses(torch, teacher, outputs, kinds, False)[0])
                assert first == pytest.approx(again, rel=1e-4)
                return first

            least, whole = Error(), Error(own=1, whisper=1, singing=1, noise=1)
            for names, share in ((("own",), 0.6), (("whisper",), 0.15), (("singing",), 0.15),
                                 (("noise",), 0.1)):
                part = (Error(**dict.fromkeys(names, 1.0)) - least) / (whole - least)
                assert part == pytest.approx(share, abs=1e-3), names
        except Exception:
            raise
        finally:
            pass

    def test_exam_counts_like_the_rule(self) -> None:
        """Always no is right in 40 %; a mix-up shows under its name, and later is asked alone."""
        try:
            rule = SpecialistRule.s_Make(TrainingRating())
            labels = np.repeat(np.array([[0, 2, 0, 1, 0, 3]], dtype=np.int8), 150, axis=1)
            outputs = np.full((*labels.shape, N.OUTPUT_COUNT), -1.0)
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER, rule)
            assert facts["right"] == pytest.approx(0.4) and facts["own"] == 0.0
            outputs[labels == 2] = 1.0
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER, rule)
            assert facts["right"] == pytest.approx(1.0) and facts["reached"]
            outputs[0, 750:775] = 1.0  # the first half second of singing
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER, rule)
            assert facts["later"] == pytest.approx(1.0) and facts["right"] < 0.99
            outputs[labels == 3] = 1.0
            facts = SpecialistExam.s_Measure(outputs, labels, VoiceKind.WHISPER, rule)
            assert facts["refused"] == {"none": 1.0, "speech": 1.0, "singing": 0.0}
            assert facts["right"] == pytest.approx(0.85) and not facts["reached"]
            nothing = SpecialistExam.s_Measure(outputs, labels * 0, VoiceKind.WHISPER, rule)
            assert nothing["right"] is None and not nothing["reached"]
        except Exception:
            raise
        finally:
            pass
