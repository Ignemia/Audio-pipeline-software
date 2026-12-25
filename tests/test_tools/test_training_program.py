"""Training programs: saving, order, repeats, what cannot be played, and how long it takes."""

from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.program_library import ProgramLibrary
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_plan import SoundPlan
from tools.vad_training.training_program import TrainingProgram


class TestTrainingProgram:
    """Only the table; nothing is trained."""

    def test_order_and_repeats(self) -> None:
        """A row counts as often as it repeats; sounds go by their place, the whole comes last."""
        try:
            made = TrainingProgram("mine").m_add({
                "small": ProgramStep(), "joined": ProgramStep(M.JOIN),
                "speech": ProgramStep(m_place=3), "noise": ProgramStep(m_place=1),
                "whisper": ProgramStep(m_place=3), "singing": ProgramStep(m_place=2),
            }, repeat=2)
            made.m_add({"speech": ProgramStep(M.GRU)})
            names = [[column for column, _ in steps] for steps in made.m_rounds()]
            whole = ["noise", "singing", "speech", "whisper", "joined", "small"]
            assert names == [whole, whole, ["speech"]] and made.m_places() == [0, 0, 1]
        except Exception:
            raise
        finally:
            pass

    def test_saved_and_read_again(self, tmp_path: Path) -> None:
        """Nothing gets lost, similar names do not mix, and damaged files are left out."""
        try:
            library = ProgramLibrary(tmp_path)
            standard = library.m_names()
            assert standard[0] == ProgramLibrary.STANDARD and len(standard) == 3
            made = TrainingProgram("a/b").m_add({"speech": ProgramStep(M.NEAT, 7.5, 92.5, True, 4)})
            made.m_sounds["singing"], made.m_sure = SoundPlan(200.0, 300.0, 0.7, 0.2), 0.9
            assert library.m_save(made).is_file()
            library.m_save(TrainingProgram("a b").m_add({"noise": ProgramStep()}))
            again = library.m_load("a/b")
            assert again.m_to_dict() == made.m_to_dict() and again.m_rows == made.m_rows
            assert again.m_sounds == made.m_sounds
            (tmp_path / "programs" / "zzz.json").write_text("[", encoding="utf-8")
            assert set(library.m_names()) == {*standard, "a/b", "a b"}
            with pytest.raises(ValueError, match="there is no program"):
                library.m_load("nobody")
            with pytest.raises(ValueError, match="A name needs"):
                library.m_save(TrainingProgram("  "))
        except Exception:
            raise
        finally:
            pass

    def test_standard_programs(self) -> None:
        """All three can be played from nothing; the standard one is what was asked for."""
        try:
            for name in (ProgramLibrary.STANDARD, ProgramLibrary.HYBRID_ONLY, ProgramLibrary.SHORT):
                assert ProgramLibrary.s_Standard(name).m_problem() == ""
            made = ProgramLibrary.s_Standard(ProgramLibrary.STANDARD)
            methods = [steps[0][1].m_method for steps in made.m_rounds()]
            assert methods == [M.NEAT, M.HYBRID, M.HYBRID, M.GRU]
            assert made.m_minutes(4) == 4 * 20 + 60 and made.m_minutes(1) == 16 * 20 + 60
            assert made.m_minutes(3) == 4 * 40 + 60 and made.m_minutes(3, first=3) == 100
            sounds = made.m_sounds
            assert (sounds["speech"].m_own, sounds["speech"].m_others) == (0.6, 0.3)
            assert (sounds["noise"].m_own, sounds["noise"].m_others) == (0.5, 0.5)
        except Exception:
            raise
        finally:
            pass

    def test_what_cannot_be_played(self) -> None:
        """Empty, joining without a network, shrinking without joining, too long, bad values."""
        try:
            assert "empty" in TrainingProgram().m_problem()
            joined = {"joined": ProgramStep(M.JOIN)}
            made = TrainingProgram().m_add({"speech": ProgramStep(), **joined})
            assert "whisper, singing, noise" in made.m_problem()
            assert made.m_problem({"whisper", "singing", "noise"}) == ""
            assert "joined network" in TrainingProgram().m_add({"small": ProgramStep()}).m_problem()
            assert "too many" in TrainingProgram().m_add({"noise": ProgramStep()}, 51).m_problem()
            for column, step in (("small", ProgramStep(M.GRU)), ("speech", ProgramStep(M.JOIN)),
                                 ("music", ProgramStep())):
                with pytest.raises(ValueError):
                    TrainingProgram().m_add({column: step})
            for wrong in ({"minutes": 0.5}, {"until": 101.0}, {"place": 7}):
                raw: dict[str, Any] = {**ProgramStep().m_to_dict(), **wrong}
                with pytest.raises(ValueError, match="must be from"):
                    ProgramStep.s_FromDict(raw)
            for values in ((5.0,), (2500.0,), (0.0, -1.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.8, 0.3)):
                with pytest.raises(ValueError):
                    SoundPlan(*values)
        except Exception:
            raise
        finally:
            pass
