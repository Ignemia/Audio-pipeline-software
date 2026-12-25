"""Four specialists in one network: parts work as alone, and a voice always beats noise."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from src.dsp_nodes.formant_vad import FormantVadConstants as N
from src.dsp_nodes.formant_vad import LookbackNetwork
from tests.test_tools.test_hybrid_trainer import TestHybridTrainer as App
from tests.test_tools.test_population_evaluator import TestPopulationEvaluator as Networks
from tools.vad_training.formant_training_constants import FormantTrainingConstants as K
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import (
    Population_Genome_Weights,
    Population_Size,
)
from tools.vad_training.specialist_founder import SpecialistFounder
from tools.vad_training.specialist_joiner import SpecialistJoiner
from tools.vad_training.specialist_readout import SpecialistReadout
from tools.vad_training.training_rating import TrainingRating

pytest.importorskip("neat")


class TestSpecialistJoiner:
    """The joined network is calculated by the app's own code."""

    SETTING: dict[str, float] = {
        "sharp_speech": 4.0, "sharp_whisper": 8.0, "sharp_singing": 3.0, "sure": 0.8,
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

    def test_a_sure_voice_always_opens(self) -> None:
        """Whatever noise says; and noise alone can neither open nor override a sure voice."""
        try:
            dice = np.random.default_rng(7)
            answers = dice.uniform(-1.0, 1.0, (200_000, 4))
            answers[:50_000] = np.sign(answers[:50_000]) * 0.999  # everybody is sure
            answers[50_000:90_000, 0] = 0.999
            away = (answers[:, 1:] < -0.7).all(axis=1)
            names = [SpecialistReadout.s_Name(kind) for kind in SpecialistReadout.VOICES]
            for sure in (0.5, 0.8, 0.95):
                heard = (answers[:, 1:] > SpecialistReadout.s_Level(sure)).any(axis=1)
                assert heard.any() and away.any()
                for sharp in SpecialistReadout.SHARPNESS:
                    setting = {**dict.fromkeys(names, sharp), "sure": sure}
                    found = SpecialistReadout.s_Answers(answers, setting)
                    assert (found[heard, 0] > 0.0).all()
                    assert (found[away, 0] < 0.0).all()
                    assert np.array_equal(found[:, 1:] > 0.0, answers[:, 1:] > 0.0)
        except Exception:
            raise
        finally:
            pass

    def test_the_users_example(self) -> None:
        """Speech 60 %, singing 40 %, whisper 70 %: open, but closed when noise is at 90 %."""
        try:
            def Gate(**certain: float) -> float:
                """Return the gate for certainties of noise, speech, whisper and singing."""
                order = [certain[name] for name in ("noise", "speech", "whisper", "singing")]
                answers = np.log(np.array(order) / (1.0 - np.array(order))) / N.LOGIT_GAIN
                return float(SpecialistReadout.s_Answers(answers[None], self.SETTING)[0, 0])

            unsure = {"speech": 0.6, "whisper": 0.7, "singing": 0.4}
            assert Gate(noise=0.1, **unsure) > 0.0 > Gate(noise=0.9, **unsure)
            assert Gate(noise=0.99, **{**unsure, "whisper": 0.85}) > 0.0
        except Exception:
            raise
        finally:
            pass

    def test_different_lookbacks_side_by_side(self, tmp_path: Path) -> None:
        """Each part hears its own times in the joined network, as it did alone."""
        try:
            parts, bands = self.c_Parts(tmp_path), np.zeros(10)
            times: dict[VoiceKind, tuple[float, ...]] = {
                     VoiceKind.NONE: (), VoiceKind.SPEECH: (400.0,), VoiceKind.WHISPER: (100.0,),
                     VoiceKind.SINGING: (400.0,)}
            sound = np.random.default_rng(5).normal(0.0, 1.0, (60, K.BAND_COUNT))
            alone = []
            for kind in VoiceKind:
                if times[kind]:  # some links hear the past instead of the present
                    links = parts[kind].connections
                    for place, ends in enumerate([ends for ends in links if ends[0] < 0]):
                        link = links.pop(ends)
                        link.key = (ends[0] - 16 * (1 + place % 2), ends[1])
                        links[link.key] = link
                alone.append(self.c_App(parts[kind], sound, times[kind])[:, 0])
            every = SpecialistJoiner.s_Lookback(times)
            assert every == (100.0, 400.0)
            whole = SpecialistJoiner.s_Join(parts, self.SETTING, bands, times)
            found = self.c_App(whole, sound, every)
            wanted = SpecialistReadout.s_Answers(np.stack(alone, axis=-1), self.SETTING)
            assert np.abs(found[:, :4] - wanted).max() < 1e-6
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_App(genome: Any, sound: np.ndarray, times: tuple[float, ...]) -> np.ndarray:
        """Return what the app computes from the 16 bands, lookback included."""
        try:
            NetworkShape.s_Use(times)
            inputs, out = NetworkShape.s_Inputs(), np.zeros(N.OUTPUT_COUNT)
            weights = Population_Genome_Weights(
                genome, np.zeros(inputs), np.ones(inputs), N.OUTPUT_COUNT
            )
            assert weights.m_lookback_ms == times
            network, rows = LookbackNetwork(weights), []
            for hop in sound:
                assert network.m_step_into(hop, out)
                rows.append(out.copy())
            return np.array(rows)
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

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
