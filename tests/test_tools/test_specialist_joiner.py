"""Four specialists in one network: parts work as alone, and a voice always beats noise."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as App
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.training_rating import TrainingRating

pytest.importorskip("neat")


class TestSpecialistJoiner:
    """The joined network is calculated by the app's own code."""

    SETTING: dict[str, float] = {
        "sharp_speech": 4.0, "sharp_whisper": 8.0, "sharp_singing": 3.0, "keep_closed": 0.5,
    }

    @staticmethod
    def c_Parts(folder: Path) -> dict[VoiceKind, Any]:
        """Four networks with gates and memory, each with one answer."""
        try:
            genomes = Networks.c_Genomes(folder, 12, 0.8)[-4:]
            return {kind: SpecialistFounder.s_Make(genome, VoiceKind.NONE)
                    for kind, genome in zip(VoiceKind, genomes, strict=True)}
        except Exception:
            raise
        finally:
            pass

    def test_parts_answer_as_alone(self, tmp_path: Path) -> None:
        """The whole equals the four alone and the formula of the readout, hop by hop."""
        try:
            parts, bands = self.c_Parts(tmp_path), np.linspace(-0.9, 0.9, 10)
            sound = np.random.default_rng(5).normal(0.0, 1.0, (80, K.BAND_COUNT))
            whole = SpecialistJoiner.s_Join(parts, self.SETTING, bands)
            alone = np.stack([App.c_App(parts[kind], sound)[:, 0] for kind in VoiceKind], axis=-1)
            found = App.c_App(whole, sound)
            assert np.abs(found[:, :4] - SpecialistReadout.s_Answers(alone, self.SETTING)).max() < (
                1e-6
            )
            assert np.allclose(found[:, N.BAND_FIRST :], bands)
            sizes = [Population_Size(part) for part in parts.values()]
            size = Population_Size(whole)
            assert size["neurons"] == sum(s["neurons"] for s in sizes) + len(parts) + (
                SpecialistReadout.NEW_NEURONS
            )
            assert size["links"] == sum(s["links"] for s in sizes) + SpecialistReadout.NEW_LINKS
        except Exception:
            raise
        finally:
            pass

    def test_a_detected_voice_always_opens(self) -> None:
        """Whatever noise says; and noise alone can neither open nor override a voice."""
        try:
            dice = np.random.default_rng(7)
            answers = dice.uniform(-1.0, 1.0, (200_000, 4))
            answers[:50_000] = np.sign(answers[:50_000]) * 0.999  # everybody is sure
            answers[50_000:90_000, 0] = 0.999
            detected = (answers[:, 1:] > 1e-6).any(axis=1)
            away = (answers[:, 1:] < -0.7).all(axis=1)
            assert detected.any() and away.any()
            for hold in SpecialistReadout.KEEP_CLOSED:
                for sharp in SpecialistReadout.SHARPNESS:
                    names = [SpecialistReadout.s_Name(kind) for kind in SpecialistReadout.VOICES]
                    setting = {**dict.fromkeys(names, sharp), "keep_closed": hold}
                    found = SpecialistReadout.s_Answers(answers, setting)
                    assert (found[detected, 0] > 0.0).all()
                    assert (found[away, 0] < 0.0).all()
                    assert np.array_equal(found[:, 1:] > 0.0, answers[:, 1:] > 0.0)
            unsure = np.array([[0.99, -0.02, -0.99, -0.99], [-0.99, -0.02, -0.99, -0.99]])
            gate = SpecialistReadout.s_Answers(unsure, self.SETTING)[:, 0]
            assert gate[0] < 0.0 < gate[1], "for an unsure voice noise decides"
        except Exception:
            raise
        finally:
            pass

    def test_fit_prefers_what_helps(self) -> None:
        """With good answers the fitted setting names and opens nearly everything right."""
        try:
            dice = np.random.default_rng(9)
            labels = np.repeat(dice.integers(0, 4, (12, 2)), 150, axis=1)
            answers = np.stack([np.where(labels == int(kind), 0.4, -0.4) for kind in VoiceKind], -1)
            answers = np.clip(answers + dice.normal(0.0, 0.2, answers.shape), -0.99, 0.99)
            rule = TrainingRating()
            setting = SpecialistReadout.s_Fit(answers, labels, np.full((12, 10), np.nan), rule)
            assert set(setting) == set(self.SETTING)
            found = SpecialistReadout.s_Answers(answers, setting)
            assert ((found[..., 0] > 0.0) == (labels > 0)).mean() > 0.93
        except Exception:
            raise
        finally:
            pass

    def test_missing_and_too_large(self, tmp_path: Path) -> None:
        """A missing specialist and a network the app cannot run are refused with the reason."""
        try:
            parts = self.c_Parts(tmp_path)
            some = {kind: part for kind, part in parts.items() if kind != VoiceKind.SINGING}
            with pytest.raises(ValueError, match="no network yet for singing"):
                SpecialistJoiner.s_Join(some, self.SETTING, np.zeros(10))
            first = next(iter(parts[VoiceKind.SPEECH].layer_plan))
            parts[VoiceKind.SPEECH].layer_plan[first] = N.MAX_LAYERS
            with pytest.raises(ValueError, match="the app takes"):
                SpecialistJoiner.s_Join(parts, self.SETTING, np.zeros(10))
        except Exception:
            raise
        finally:
            pass
