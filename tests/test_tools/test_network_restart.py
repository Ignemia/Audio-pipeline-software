"""One network starts over from nothing while all others stay."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.network_restart import NetworkRestart
from tools.vad_training.program_progress import ProgramProgress
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.step_goals import StepGoals
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat


class TestNetworkRestart:
    """Folders are only written down; nothing trains."""

    @staticmethod
    def c_Files(root: Path) -> Path:
        """Two programs with networks; returns the newer one's folder."""
        try:
            for name in ("round1/speech", "round1/joined", "round2/speech/stage1-1",
                         "round2/whisper", "round2/joined", "round2/small"):
                (root / name).mkdir(parents=True)
                (root / name / "file").write_text(name, encoding="utf-8")
            (root / LegacyModels.ARCHIVE).mkdir()
            for name in ("speech.pkl", "speech.json", "whisper.pkl"):
                (root / LegacyModels.ARCHIVE / name).write_text(name, encoding="utf-8")
            return root / "round2"
        except Exception:
            raise
        finally:
            pass

    def test_only_what_has_it_inside_goes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All rounds of the network, its archive, and what was made from it; nothing is lost."""
        try:
            now, restart = self.c_Files(tmp_path), NetworkRestart(tmp_path)
            assert restart.s_Made(now, "speech") == ["joined", "small"]
            assert restart.s_Made(now, "joined") == ["small"] and not restart.s_Made(now, "small")
            assert restart.m_is_possible("speech") and not restart.m_is_possible("noise")
            seed, kept = (StepFolder.s_Of(now, one, 1).m_seed() for one in ("speech", "whisper"))
            assert restart.m_finish(now) and (now / "speech").is_dir(), "nobody asked"
            restart.m_ask("speech")
            real = Path.rename
            monkeypatch.setattr(LegacyModels, "WAIT_SECONDS", 0.0)

            def Rename(path: Path, target: Path) -> Path:
                """Refuse one folder."""
                if path == now / "speech":
                    raise PermissionError("it is read")
                return real(path, target)

            with monkeypatch.context() as patch:
                patch.setattr(Path, "rename", Rename)
                assert not restart.m_finish(now) and restart.m_asked(), "it is tried again"
                assert (now / "joined/file").is_file() and not StepFolder.s_Anew(now)
            assert restart.m_finish(now) and not restart.m_asked()
            left = {path.relative_to(tmp_path).as_posix() for path in tmp_path.glob("round*/*")
                    if path.is_dir()}
            assert left == {"round1/joined", "round2/whisper"}
            assert [path.name for path in (tmp_path / "archive").iterdir()] == ["whisper.pkl"]
            for name in ("round1/speech", "round2/speech/stage1-1", "round2/small"):
                files = list((tmp_path / "legacy").glob(f"*/{name}/file"))
                assert [file.read_text(encoding="utf-8") for file in files] == [name]
            assert StepFolder.s_Anew(now) == {"speech": 1, "joined": 1, "small": 1}
            assert StepFolder.s_Of(now, "speech", 1).m_seed() != seed, "not the same dice again"
            assert StepFolder.s_Of(now, "whisper", 1).m_seed() == kept
        except Exception:
            raise
        finally:
            pass

    def test_only_its_training_is_ended(self, tmp_path: Path) -> None:
        """The process first ends that one; it may try again as often as a new one."""
        try:
            now, restart, ended = self.c_Files(tmp_path), NetworkRestart(tmp_path), []

            class Run:
                """A process that remembers its end."""

                def __init__(self, name: str) -> None:
                    """Remember the name."""
                    self.m_name = name

                def kill(self) -> None:
                    """End."""
                    ended.append(self.m_name)

            speech, whisper = (str(now / name / "stage1-1") for name in ("speech", "whisper"))
            active: dict[str, Any] = {speech: Run("speech"), whisper: Run("whisper")}
            tries = {speech: 2, whisper: 1}
            assert not restart.m_make_way(now, active, tries) and not ended
            restart.m_ask("speech")
            assert restart.m_make_way(now, active, tries) and ended == ["speech"]
            assert (now / "speech").is_dir(), "not before it has ended"
            del active[speech]
            assert not restart.m_make_way(now, active, tries) and ended == ["speech"]
            assert tries == {whisper: 1} and not (now / "speech").exists()
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Reach(folder: Path, sound: str, stage: int, right: float = 80.0) -> StepFolder:
        """Complete a round of a sound that is right in so many percent."""
        try:
            home = StepFolder.s_Of(folder, sound, stage)
            home.m_order(ProgramStep(M.NEAT, 1.0))
            home.m_finish(right=right / 100.0, better=True)
            facts = {"opening_error": 1.0 - right / 100.0, "open_speech": right / 100.0,
                     "open_others": 0.1, "open_noise": 0.2}
            for path in (home.m_path, folder / sound):
                EvolutionRunFolder(path).m_write_status(facts=facts, state="finished")
            return home
        except Exception:
            raise
        finally:
            pass

    def test_catches_up_from_the_first_stage(self, tmp_path: Path) -> None:
        """It trains its earlier stage again; the others stay in theirs, the whole one waits."""
        try:
            goal = ProgramStep(M.NEAT, 1.0, StepGoals(m_right=75.0))
            late = ProgramStep(M.HYBRID, 1.0, StepGoals(m_right=90.0))
            made = TrainingProgram("two").m_add({"speech": goal, "whisper": goal})
            made.m_add({"speech": late, "whisper": late, "joined": ProgramStep(M.JOIN)})
            root = tmp_path / "round1"
            StepFolder.s_Store(root / StepFolder.PROGRAM, made.m_to_dict())

            def Due() -> set[tuple[str, int, int]]:
                """Return (network, stage, round) of all that may train."""
                return {(home.m_column, home.m_stage, home.m_turn)
                        for home, _, _ in ProgramProgress(root, made).m_due()}

            for sound in ("speech", "whisper"):
                self.c_Reach(root, sound, 1)
                self.c_Reach(root, sound, 2)
            assert Due() == {("speech", 2, 2), ("whisper", 2, 2)}
            restart = NetworkRestart(tmp_path)
            restart.m_ask("speech")
            assert restart.m_finish(root)
            assert Due() == {("speech", 1, 1), ("whisper", 2, 2)}
            progress = ProgramProgress(root, made)
            assert progress.m_stage == 2 and progress.m_state(1, "speech") == ""
            assert progress.m_state(1, "whisper") and progress.m_own("speech") == 1
            self.c_Reach(root, "speech", 1, 60.0)
            assert Due() == {("speech", 1, 2), ("whisper", 2, 2)}, "its goal is not reached"
            self.c_Reach(root, "speech", 1)
            assert Due() == {("speech", 2, 1), ("whisper", 2, 2)}
            for sound in ("speech", "whisper"):
                self.c_Reach(root, sound, 2, 95.0)
            assert Due() == {("joined", 2, 1)}
        except Exception:
            raise
        finally:
            pass

    def test_a_finished_program_goes_on(self, tmp_path: Path) -> None:
        """Only the network that starts over, and what is made from it, train again."""
        try:
            goal = ProgramStep(M.NEAT, 1.0, StepGoals(m_right=75.0))
            made = TrainingProgram("one").m_add(
                {"speech": goal, "whisper": goal, "joined": ProgramStep(M.JOIN)})
            made.m_add({"whisper": goal})
            root = tmp_path / "round1"
            StepFolder.s_Store(root / StepFolder.PROGRAM, made.m_to_dict())
            for sound in ("speech", "whisper"):
                self.c_Reach(root, sound, 1)
            self.c_Reach(root, "whisper", 2)
            home = StepFolder.s_Of(root, "joined", 1)
            home.m_order(ProgramStep(M.JOIN))
            home.m_finish(rating=0.5)
            assert ProgramProgress(root, made).m_is_complete()
            restart = NetworkRestart(tmp_path)
            restart.m_ask("speech")
            assert restart.m_finish(root) and not ProgramProgress(root, made).m_is_complete()
            for column in ("speech", "joined"):
                due = ProgramProgress(root, made).m_due()
                assert [(one.m_column, one.m_stage) for one, _, _ in due] == [(column, 1)]
                self.c_Reach(root, column, 1)
            assert ProgramProgress(root, made).m_is_complete()
        except Exception:
            raise
        finally:
            pass

    def test_begins_with_nothing_old(self, tmp_path: Path) -> None:
        """NEAT gets no network, also when the normal rounds may help the others."""
        try:
            special, store = Rounds.c_Round(tmp_path)
            folder = special.m_plan(Rounds.c_Program())
            step = MethodHandover(StepFolder.s_Of(folder, "speech", 1))
            assert not step.m_is_alone()
            history = ModelHistory(special, store)
            self.c_Reach(folder, "speech", 1)
            assert history.m_entries("speech")[0]["values"]["right"] is not None
            special.m_restart.m_ask("speech")
            assert special.m_restart.m_finish(folder) and step.m_is_alone()
            assert step.m_start(ProgramStep(M.NEAT), store) == (None, "random networks")
            assert not MethodHandover(StepFolder.s_Of(folder, "noise", 1)).m_is_alone()
            StepFolder.s_Of(folder, "speech", 1).m_order(ProgramStep(M.NEAT))
            assert history.m_entries("speech")[0]["done"] is None, "not the one put away"
        except Exception:
            raise
        finally:
            pass

    def test_button(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """It asks once more; while training goes on the process does it, else the window."""
        try:
            pytest.importorskip("customtkinter")
            pytest.importorskip("neat")
            pytest.importorskip("torch")
            runs = Studio.c_Runs(tmp_path)
            root = runs / SpecialistRound.FOLDER

            def Visit(_: Any, page: Any) -> None:
                """Start Speech over, then Whisper while a program is active."""
                button, special = Studio.c_Part(page, "restart"), SpecialistRound(
                    EvolutionRunStore(runs), tmp_path)
                assert page.m_open("noise") and page.m_open("speech")
                assert button.m_button.cget("text") == "Start Speech over"
                assert not button.m_press() and (root / "round1/speech").is_dir()
                assert button.m_button.cget("text") == "Really start Speech over?"
                assert page.m_open("whisper") and page.m_open("speech")
                assert not button.m_press(), "looking at another one forgets the first press"
                assert button.m_press() and not (root / "round1/speech").exists()
                assert "Go on" in button.m_text.cget("text")
                assert not button.m_button.winfo_manager(), "nothing is left to put away"
                assert special.m_known() >= {"whisper", "singing"}
                Queue_Beat(root / TrainingRunQueue.STATE_FILE)
                assert page.m_open("whisper") and not button.m_press() and button.m_press()
                assert (root / "round1/whisper").is_dir() and special.m_restart.m_asked()
                assert button.m_text.cget("text") == button.WAITS.format("Whisper")
                (root / TrainingRunQueue.STATE_FILE).unlink()
                assert page.m_refresh() and not (root / "round1/whisper").exists()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass
