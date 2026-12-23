"""A GRU is judged by what it lets through; too much noise ends a version, not the run."""

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.regression_watch import RegressionWatch
from tools.vad_training.teacher_rating import TeacherRating
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_rating.utils import Rating_Measure
from tools.vad_training.training_settings import TrainingSettings

torch = pytest.importorskip("torch")


class TestTeacherRating:
    """The score, the training error, and the way back from a version that is too loud."""

    @staticmethod
    def c_Facts(
        speech: float, whisper: float | None, noise: float, singing: float | None = None,
        kinds: float | None = None,
    ) -> dict[str, Any]:
        """The measurements of a GRU with average bands."""
        try:
            return {**TrainingRating.AVERAGE_VOICE, "open_speech": speech, "kinds": [kinds] * 3,
                    "open_whisper": whisper, "open_singing": singing, "open_noise": noise}
        except Exception:
            raise
        finally:
            pass

    def test_score(self) -> None:
        """Every voice and its kind count, noise hardly does until there is too much of it."""
        try:
            rule = TeacherRating()
            good = rule.m_rate(self.c_Facts(0.95, 0.9, 0.2))
            assert rule.m_rate(self.c_Facts(0.95, 0.5, 0.2)) < 0.85 * good
            assert rule.m_rate(self.c_Facts(0.95, 0.9, 0.39)) > 0.93 * good
            assert rule.m_rate(self.c_Facts(1.0, 1.0, 0.5)) < 0.5 * good
            assert rule.m_rate(self.c_Facts(1.0, 1.0, 1.0)) < 0.05
            assert rule.m_rate(self.c_Facts(0.95, None, 0.2)) > good, "no whispers to test"
            for singing, kinds in ((0.5, None), (None, 0.6)):
                assert rule.m_rate(self.c_Facts(0.95, 0.9, 0.2, singing, kinds)) < 0.9 * good
            assert rule.m_rate({"speech": 0.9}) == 0.0, "measured before these numbers existed"
            assert not rule.m_is_loud(self.c_Facts(1.0, 1.0, 0.39))
            assert rule.m_is_loud(self.c_Facts(1.0, 1.0, 0.4))
            assert rule.m_problems(self.c_Facts(1.0, 1.0, 0.0)) == [rule.HELPER], "never a result"
        except Exception:
            raise
        finally:
            pass

    def test_only_a_gru_gets_this_rule(self, tmp_path: Path) -> None:
        """The values of the Rating tab apply to both forms of the rule."""
        try:
            saved = TrainingRating()
            saved.m_from_dict({"speech_power": 7})
            saved.m_save(tmp_path)
            for spec, helps in (({"kind": "gru"}, True), ({"method": "gru"}, True),
                                ({"kind": "neat"}, False), ({}, False)):
                rule = TeacherRating.s_LoadFor(tmp_path, spec)
                assert isinstance(rule, TeacherRating) is helps and rule.m_speech_power == 7.0
        except Exception:
            raise
        finally:
            pass

    def test_error_does_not_ask_for_whispers_and_noise_apart(self) -> None:
        """Opening on a whisper pays even when noise sounds the same; opening on all does not."""
        try:
            from tools.vad_training.formant_gradient_trainer.utils import Formant_Losses
            from tools.vad_training.teacher_rating.utils import Teacher_Losses, Teacher_Open_Noise

            truth = torch.zeros((6, 150), dtype=torch.int8)
            truth[:2, 60:120], truth[2, 60:120] = 1, 2
            targets = torch.zeros((6, 10))
            targets[2] = float("nan")  # a whisper has no resonances
            answers = torch.full((3, 6, 150, N.OUTPUT_COUNT), 0.0)
            answers[..., 0] = -0.8
            answers[:, :2, 60:120, 0] = 0.8
            answers[1:, 2, 60:120, 0] = 0.8  # hears the whisper
            answers[1, 3, :, 0] = 0.8  # and one quiet scene that sounds like it
            answers[2, :, :, 0] = 0.8  # always open
            shares = Teacher_Open_Noise(answers, truth).tolist()
            assert shares[0] == 0.0 and 0.05 < shares[1] < 0.4 and shares[2] == 1.0
            for hard in (True, False):
                deaf, hears, open_ = Teacher_Losses(
                    torch, TeacherRating(), answers, truth, hard
                ).tolist()
                assert hears < deaf < open_
                named = answers.clone()
                named[..., 1:3] = torch.stack([truth == 1, truth == 2], dim=-1).float() - 0.5
                right = Teacher_Losses(torch, TeacherRating(), named, truth, hard).tolist()
                assert right[1] < hears, "the right kind counts too"
            usual = Formant_Losses(torch, TrainingRating(), answers, truth, targets, True).tolist()
            assert min(usual) != usual[2]
            measured = Rating_Measure(
                answers[1].double().numpy(), truth.numpy(), targets.numpy()
            )
            assert measured["open_speech"] == measured["open_whisper"] == 1.0
            assert measured["open_noise"] == pytest.approx(shares[1], abs=1e-3)
        except Exception:
            raise
        finally:
            pass

    def test_loud_versions_go_back_soon_and_change_more(self) -> None:
        """A normal setback waits for its own number of checks."""
        try:
            watch, strengths = RegressionWatch(1.0, 100, 1), []
            for _ in range(20):
                watch.m_keep(1.0, "good")
                seen = [watch.m_see(1.1, True) for _ in range(watch.LOUD_CHECKS + 1)]
                assert seen == [False] * watch.LOUD_CHECKS + [True]
                strengths.append(watch.m_back()[1])
            assert min(strengths) >= watch.LOUD_WEAKEST and max(strengths) <= watch.STRONGEST
            assert not any(watch.m_see(1.1, loud) for loud in [True, False] * 20), "not lasting"
        except Exception:
            raise
        finally:
            pass

    def test_a_loud_version_is_never_the_best(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The stored GRU is a quiet one even when a loud one had the smaller error."""
        try:
            from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
            from tools.vad_training.teacher_judge import teacher_judge

            real, calls = teacher_judge.Teacher_Open_Noise, []

            def Shares(answers: Any, truth: Any) -> Any:
                """Every version after the second check counts as loud."""
                calls.append(1)
                return real(answers, truth) * 0.0 + (0.9 if len(calls) > 2 else 0.1)

            monkeypatch.setattr(teacher_judge, "Teacher_Open_Noise", Shares)
            plan = TrainingSettings("gru")
            plan.m_change({"steps": 200, "generations": 1, "check_every": 20, "units": 6,
                           "layers": 1, "seeds": 0, "learning_rate": 0.02})
            plan.m_save(tmp_path / "gru")
            trainer = FormantGradientTrainer(Problem.c_Cache(tmp_path), tmp_path / "gru")
            assert trainer.m_train(FormantModelKind.GRU, 0).m_is_ok()
            history = trainer.m_get_history()
            quiet = min(record["dev_loss"] for record in history[:2])
            assert history[-1]["best_dev_loss"] == pytest.approx(quiet)
            assert min(record["dev_loss"] for record in history) < quiet
            facts = EvolutionRunFolder(tmp_path / "gru").m_read_status()["facts"]
            assert np.isfinite(facts["open_noise"])
        except Exception:
            raise
        finally:
            pass
