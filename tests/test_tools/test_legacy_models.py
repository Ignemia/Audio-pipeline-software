"""Starting over: the old networks are put away, all or none, and nothing uses them."""

from pathlib import Path
from typing import Any

import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.evolution_run_store import EvolutionRunStore
from tools.vad_training.fresh_start import FreshStart
from tools.vad_training.legacy_models import LegacyModels
from tools.vad_training.method_handover import MethodHandover
from tools.vad_training.model_history import ModelHistory
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings
from tools.vad_training.training_program import TrainingProgram
from tools.vad_training.training_run_queue import TrainingRunQueue
from tools.vad_training.training_run_queue.utils import Queue_Beat
from tools.vad_training.winner_archive import WinnerArchive


class TestLegacyModels:
    """Made-up runs; no training process may start."""

    SPAWN: str = "tools.vad_training.specialist_round.specialist_round.Queue_Spawn"

    def test_all_or_nothing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Every file is still there, settings stay, and one that cannot move keeps the rest."""
        try:
            (tmp_path / "traits").mkdir()
            (tmp_path / "traits/speech.json").write_text("{}", encoding="utf-8")
            for name in ("round1", "round12", "archive", "programs"):
                (tmp_path / name / "speech").mkdir(parents=True)
                (tmp_path / name / "file").write_text(name, encoding="utf-8")
            (tmp_path / "round.json").write_text("{}", encoding="utf-8")
            legacy, real = LegacyModels(tmp_path), Path.rename
            monkeypatch.setattr(LegacyModels, "WAIT_SECONDS", 0.0)

            def Rename(path: Path, target: Path) -> Path:
                """Refuse one folder."""
                if path == tmp_path / "round12":
                    raise PermissionError("it is read")
                return real(path, target)

            with monkeypatch.context() as patch:
                patch.setattr(Path, "rename", Rename)
                with pytest.raises(ValueError, match="could not be put away"):
                    legacy.m_put_away()
            assert (tmp_path / "round1" / "file").is_file() and len(legacy.m_shown()) == 4
            assert tmp_path / "traits/speech.json" in legacy.m_of("speech")
            assert tmp_path / "traits/speech.json" not in legacy.m_of("noise")
            assert legacy.m_put_away() == 4 and not legacy.m_shown() and not legacy.m_put_away()
            assert len(list((tmp_path / "legacy").glob("*/traits/speech.json"))) == 1
            for name in ("round1", "round12", "archive"):
                files = list((tmp_path / "legacy").glob(f"*/{name}/file"))
                assert [file.read_text(encoding="utf-8") for file in files] == [name]
            assert (tmp_path / "round.json").is_file() and (tmp_path / "programs/file").is_file()
        except Exception:
            raise
        finally:
            pass

    def test_nothing_starts_from_them(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A refused reset moves nothing; afterwards NEAT finds no network, old or normal."""
        try:
            begun: list[Any] = []
            monkeypatch.setattr(self.SPAWN, lambda *part: begun.append(part))
            special, store = Rounds.c_Round(tmp_path)
            special.m_plan(Rounds.c_Program())
            speech = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
            Rounds.c_Best(special.m_root / "round1", "speech", speech)
            leader = tmp_path / EvolutionRunFolder.FRONT_RUNNER
            leader.write_bytes((special.m_root / "round1/speech" / leader.name).read_bytes())
            monkeypatch.setattr(
                "tools.vad_training.method_handover.method_handover.ChampionSeeder.m_find",
                lambda *_: {"file": str(leader), "name": "normal"})
            history = ModelHistory(special, store)
            assert special.m_known() == {"speech"} and history.m_front("speech") is not None
            state = special.m_root / TrainingRunQueue.STATE_FILE
            Queue_Beat(state)
            fresh = FreshStart(special)
            assert fresh.m_reset() and not fresh.m_is_possible()
            assert special.m_known() == {"speech"}, "it trains: nothing was moved"
            state.unlink()
            assert fresh.m_is_possible() and fresh.m_reset() == ""
            assert not special.m_is_active() and not begun, "nothing trains by itself"
            assert not fresh.m_is_possible(), "there is nothing left to put away"
            changed = Rounds.c_Program()
            changed.m_rows[0]["speech"] = ProgramStep(M.NEAT, 7.0)
            assert special.m_change(changed) == "", "all can be set before the start"
            assert special.m_start(1, changed) == "" and len(begun) == 1
            folder = special.m_folder()
            assert folder is not None and folder.name == "round2", "numbers go on"
            assert not special.m_known() and history.m_front("speech") is None
            assert list(history.m_programs()) == [2]
            assert WinnerArchive(special.m_root, "speech").m_collect() == 0
            handover = MethodHandover(StepFolder.s_Of(folder, "speech", 1))
            assert handover.m_start(ProgramStep(M.NEAT), store)[0] is None
            assert handover.m_start(ProgramStep(M.HYBRID), store)[0] is not None, "it needs one"
        except Exception:
            raise
        finally:
            pass

    def test_neat_really_begins_alone(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A whole NEAT step for Noise without any network to begin from."""
        try:
            special = Rounds.c_Quick(tmp_path, monkeypatch)
            StudioSettings(special.m_root).m_set(StudioSettings.NORMAL, False)
            program = TrainingProgram("alone").m_add({"noise": ProgramStep(M.NEAT, 0.2)})
            home = StepFolder.s_Of(special.m_plan(program), "noise", 1)
            home.m_order(program.m_rows[0]["noise"])
            assert SpecialistRound.s_Work(home.m_path, tmp_path) == 0
            assert home.m_done() and MethodHandover.s_Find(home.m_round, "noise") is not None
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_button_asks_once_more(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """One press does nothing, the second one resets; nothing trains until Start is pressed."""
        try:
            runs, started = Studio.c_Runs(tmp_path), []
            monkeypatch.setattr(self.SPAWN, lambda *part: started.append(part))
            monkeypatch.setattr(SpecialistStudio, "SURE_MS", 60)

            def Visit(app: Any, _: Any) -> None:
                """Hesitate once, then press twice."""
                assert app.m_over.grid_info() and not app.m_start_over()
                assert app.m_over.cget("text") == SpecialistStudio.SURE
                app.m_window.after(120, lambda: None)
                for _ in range(200):
                    app.m_window.update()
                    if app.m_over.cget("text") == SpecialistStudio.OVER:
                        break
                    app.m_window.after(10)
                assert app.m_over.cget("text") == SpecialistStudio.OVER
                monkeypatch.setattr(SpecialistStudio, "SURE_MS", 60_000)
                assert not app.m_start_over()
                assert (runs / "specialists/round1").is_dir()
                assert app.m_start_over() and not started and not app.m_over.grid_info()
                assert app.m_go.cget("text") == SpecialistStudio.START
                assert app.m_press() and len(started) == 1
                app.m_show_tab(SpecialistStudio.MODELS)

            assert Studio().m_visit(runs, monkeypatch, Visit)
            root = runs / "specialists"
            assert (root / "legacy/1/round1").is_dir() and not (root / "round1").exists()
            special = SpecialistRound(EvolutionRunStore(runs), tmp_path)
            assert special.m_folder() == (root / "round2").resolve()
        except Exception:
            raise
        finally:
            pass
