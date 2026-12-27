"""Changing the evaluation while networks train: who stops, what is judged again, who goes on."""

import pickle
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_round import module
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evaluation_change import EvaluationChange
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.kept_winners import KeptWinners
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.point_scheme import PointScheme
from tools.vad_training.process_end import ProcessEnd
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.stage_rule import StageRule
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat


class TestEvaluationChange:
    """The round with made-up processes, the networks with real but very short trainings."""

    GOALS: StepGoals = StepGoals(m_own=90.0, m_noise=90.0)
    OWN: PointScheme = PointScheme({"own": 4900.0, "others": 0.0, "noise": 100.0, "right": 0.0})
    NOISE: PointScheme = PointScheme({"own": 100.0, "others": 0.0, "noise": 4900.0, "right": 0.0})

    def __m_program(self, method: M = M.NEAT) -> TrainingProgram:
        """Return one stage for two sounds, one of them with a GRU."""
        try:
            return TrainingProgram("mine").m_add({
                "speech": ProgramStep(method, 1.0, m_goals=self.GOALS, m_most=2),
                "whisper": ProgramStep(M.GRU, 1.0, m_goals=self.GOALS, m_most=1),
            })
        except Exception:
            raise
        finally:
            pass

    def test_only_who_is_concerned_stops(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A change for GRUs stops the GRU, which then goes on in the same round."""
        try:
            special, _ = Rounds.c_Round(tmp_path)
            special.m_plan(self.__m_program())
            settings, change = StudioSettings(special.m_root), EvaluationChange(special.m_root)
            begun: list[str] = []
            stopped: list[str] = []

            def Spawn(command: list[str], *_: Any) -> Any:
                """A process that trains until it is told to stop, at most for some looks."""
                home, looks = StepFolder(Path(command[command.index("--run") + 1])), [0]
                link = EvolutionRunFolder(home.m_path)
                begun.append(f"{home.m_column}{home.m_turn}")
                gru = home.m_column == "whisper"
                StageRule.s_Of(home, "gru" if gru else "stage").m_save(home.m_path)
                link.m_write_status(state="running")

                def Poll() -> int | None:
                    """Change the evaluation in the middle of it."""
                    looks[0] += 1
                    if [name for name, _ in link.m_take_commands() if name == link.STOP]:
                        stopped.append(home.m_column)
                        link.m_write_status(state="stopped")
                        return 0
                    if gru and looks[0] == 2 and not stopped:
                        StudioSettings(special.m_root).m_set_scheme("gru", self.NOISE)
                        assert change.m_is_old(home) and not change.m_apply(None, True)
                    if looks[0] < 8:
                        return None
                    link.m_write_status(state="finished")
                    home.m_finish(right=0.8)
                    return 0
                return SimpleNamespace(poll=Poll)

            monkeypatch.setattr(module, "Queue_Spawn", Spawn)
            monkeypatch.setattr(module, "Queue_Has_Room", lambda *_: True)
            monkeypatch.setattr(module, "Queue_Keep_Awake", bool)
            monkeypatch.setattr(module.TrainingRunQueue, "CHECK_SECONDS", 0.0)
            assert settings.m_set_scheme("stage", self.OWN) and special.m_run(2) == 0
            assert stopped == ["whisper"], "the others go on"
            assert sorted(begun) == ["speech1", "speech2", "whisper1", "whisper1"]
            assert not change.m_asked() and special.m_is_complete()
        except Exception:
            raise
        finally:
            pass

    def test_best_network_is_chosen_again(self, tmp_path: Path) -> None:
        """Of two complete rounds the other one is the best when noise counts instead."""
        try:
            special, _ = Rounds.c_Round(tmp_path)
            folder = special.m_plan(self.__m_program())
            speech = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
            passed = {1: (0.85, 0.6), 2: (0.6, 0.15)}  # own sound and noise let through
            for turn, (own, noise) in passed.items():
                home = StepFolder.s_Of(folder, "speech", 1, turn)
                made = Rounds.c_Best(folder / "speech", home.m_path.name, speech).parent
                EvolutionRunFolder(made).m_write_status(facts={
                    "open_speech": own, "open_others": None, "open_noise": noise,
                    "opening_error": 0.3, "neurons": 9, "links": 20})
                (made / "best_model.json").write_text("{}", encoding="utf-8")
                home.m_order(ProgramStep(M.NEAT))
                home.m_finish()
            settings, change = StudioSettings(special.m_root), EvaluationChange(special.m_root)
            best = EvolutionRunFolder(folder / "speech")
            for scheme, turn in ((self.OWN, 1), (self.NOISE, 2), (self.OWN, 1)):
                settings.m_set_scheme("stage", scheme)
                assert change.m_apply(folder, False) == 1, turn
                assert best.m_read_status()["step"] == f"stage1-{turn}"
            assert change.m_judge(folder) == 0 and change.m_judge(None) == 0
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("method", [M.NEAT, M.HYBRID])
    def test_a_stopped_training_judges_what_it_kept(
        self, method: M, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A real one goes on with its population; its best network is found among the winners."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            root = special.m_root
            monkeypatch.setattr(type(self), "GOALS", StepGoals(  # or it may end by itself
                m_own=100.0, m_others=100.0, m_noise=100.0))
            StudioSettings(root).m_set_scheme("stage", self.OWN)
            home = StepFolder.s_Of(special.m_plan(self.__m_program(method)), "speech", 1)
            home.m_order(ProgramStep(method, 0.4))
            told: list[int] = []
            real = KeptWinners.m_judge

            def Judge(kept: KeptWinners, rule: Any) -> int:
                """Remember how many were judged."""
                told.append(real(kept, rule))
                return told[-1]

            monkeypatch.setattr(KeptWinners, "m_judge", Judge)
            link, save = EvolutionRunFolder(home.m_path), EvolutionRunFolder.m_save_winner

            def Save(folder: EvolutionRunFolder, generation: int, genome: Any) -> bool:
                """Stop after the third generation."""
                if generation == 2:
                    folder.m_send_command(folder.STOP, "")
                return save(folder, generation, genome)

            with monkeypatch.context() as patch:
                patch.setattr(EvolutionRunFolder, "m_save_winner", Save)
                assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            assert home.m_done() is None and not told, "a new one has nothing to judge"
            done = int(link.m_read_status()["generation"])
            StudioSettings(root).m_set_scheme("stage", self.NOISE)
            assert EvaluationChange(root).m_is_old(home)
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            assert told and told[0] >= 3 and not EvaluationChange(root).m_is_old(home)
            assert home.m_done() is not None
            assert int(link.m_read_status()["generation"]) > done, "it went on"
            if method == M.HYBRID:
                state = pickle.loads((home.m_path / "population.pkl").read_bytes())
                assert state["lowest"] <= state["best"][0] < 1.0
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_confirmed_in_the_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """While it trains a change is a draft; Apply asks for it, Discard forgets it."""
        try:
            runs = Studio.c_Runs(tmp_path)
            root = runs / "specialists"
            state, change = root / TrainingRunQueue.STATE_FILE, EvaluationChange(root)

            told: list[Path] = []
            monkeypatch.setattr(ProcessEnd, "s_Tell",
                                staticmethod(lambda path, *_: told.append(path) is None))

            def Visit(app: Any, page: Any) -> None:
                """Change, discard, change, confirm; then with nothing training."""
                panel = page.m_rating
                assert app.m_refresh() and not app.m_bar.grid_info()
                Queue_Beat(state)
                assert panel.m_numbers.m_set("own", "70") and not panel.m_draft, "only shown"
                assert panel.m_pick("In its stage")
                before = StudioSettings(root).m_scheme("stage")
                assert panel.m_split.m_slide("own", 3000.0) and panel.m_split.m_release()
                assert app.m_refresh() and app.m_bar.grid_info() and app.m_discard.grid_info()
                assert StudioSettings(root).m_scheme("stage") == before and not change.m_asked()
                assert panel.m_split.m_values["own"] == 3000.0, "the draft is shown"
                assert app.m_forget() and not app.m_discard.grid_info()
                assert panel.m_split.m_values["own"] == before.m_split["own"]
                assert panel.m_split.m_slide("own", 2000.0) and panel.m_split.m_release()
                state.unlink()
                assert not app.m_press(), "first confirm"
                Queue_Beat(state)
                assert app.m_apply() and change.m_asked() and not panel.m_draft
                assert told and all(path.is_relative_to(root) for path in told), "at once"
                assert not any(StepFolder(path).m_done() for path in told), "only who trains"
                assert app.m_bar.grid_info() and not app.m_apply_button.grid_info()
                assert StudioSettings(root).m_scheme("stage").m_split["own"] == 2000.0
                assert change.m_finish(None) == 0 and not change.m_asked()
                state.unlink()
                assert panel.m_split.m_slide("own", 2500.0) and panel.m_split.m_release()
                assert not panel.m_draft and not change.m_asked(), "at once when nothing trains"
                assert StudioSettings(root).m_scheme("stage").m_split["own"] == 2500.0

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.GENERAL)
        except Exception:
            raise
        finally:
            pass
