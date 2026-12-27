"""Points, right answers and size of every network that is drawn, whichever one it is."""

import pickle
import shutil
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from src.dsp_core import VoiceKind
from tests.test_tools.test_specialist_joiner import TestSpecialistJoiner as Joined
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.batch_log import BatchLog
from tools.vad_training.candidate_log import CandidateLog
from tools.vad_training.enums import TrainingMethod as M
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.measured_networks import MeasuredNetworks
from tools.vad_training.network_meter import NetworkMeter
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.population_evaluator.utils import Population_Size
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.sound_trainer import SoundTrainer
from tools.vad_training.specialist_round import SpecialistRound
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.training_program import TrainingProgram

pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestNetworkStats:
    """Trainings of seconds, so there are real networks and real scenes."""

    PATIENCE: float = 60.0  # seconds; on a busy computer the other process begins slowly

    @staticmethod
    def c_Train(folder: Path, patch: pytest.MonkeyPatch, method: M) -> Path:
        """Let one sound train; returns the training's folder."""
        try:
            special = Rounds.c_Quick(folder, patch)
            program = TrainingProgram("one")
            program.m_add({"singing": ProgramStep(method, 0.1)})
            home = StepFolder.s_Of(special.m_plan(program), "singing", 1)
            home.m_order(program.m_rows[0]["singing"])
            assert SpecialistRound.s_Work(home.m_path, folder) == 0
            # Another process reads it, and there steps of seconds are not allowed.
            order = home.m_round / StepFolder.PROGRAM
            order.write_text(order.read_text("utf-8").replace('"minutes": 0.1', '"minutes": 10'),
                             encoding="utf-8")
            return home.m_path
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Task(data: Path, folder: Path, **more: Any) -> dict[str, Any]:
        """Return a task for the network of a training."""
        try:
            return {"data": str(data), "folder": str(folder), "column": "singing", **more}
        except Exception:
            raise
        finally:
            pass

    def test_measures_as_the_training_does(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The best network gets its stored numbers; a sound alone stores its own as speech."""
        try:
            folder = self.c_Train(tmp_path, monkeypatch, M.NEAT)
            link = EvolutionRunFolder(folder)
            known, best = link.m_read_status()["facts"], link.m_read_genome()
            found = NetworkMeter.s_Measure(
                self.c_Task(tmp_path, folder, network=pickle.dumps(best)))
            assert found["rating"] is None, "only whole networks have one"
            for name in ("neurons", "links"):
                assert found["facts"][name] == known[name]
            for name in ("open_singing", "open_noise", "open_others", "open_speech"):
                if known.get(name) is None:
                    assert found["facts"][name] is None
                else:
                    assert found["facts"][name] == pytest.approx(known[name], abs=2e-3)
            (folder / "best_model.json").unlink()  # as in the first generation
            with pytest.raises(ValueError, match="first generation is not complete"):
                NetworkMeter.s_Measure(self.c_Task(tmp_path, folder, network=pickle.dumps(best)))
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_every_gru_and_the_window(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A GRU training keeps the values of all, so a click on any brings its points."""
        try:
            folder = self.c_Train(tmp_path, monkeypatch, M.GRU)
            grus = CandidateLog(folder).m_read()
            assert len(grus) >= 2 and all(one[CandidateLog.HOME] for one in grus)
            facts = [NetworkMeter.s_Measure(self.c_Task(
                tmp_path, folder, gru=one[CandidateLog.HOME]))["facts"] for one in grus]
            assert all(one["open_speech"] is not None for one in facts)

            def Visit(app: Any, page: Any) -> None:
                """Look at the best one, at one of the others, and at the small copy."""
                drawing = Studio.c_Part(page, "drawing")
                stats, title = drawing.m_stats, drawing.m_title

                def Text(name: str) -> str:
                    """Return what a cell says."""
                    return stats.m_cells[name][1].cget("text")

                def Wait() -> bool:
                    """Let the other process measure."""
                    ends = time.monotonic() + self.PATIENCE
                    while Text("whole") == stats.WAITS and time.monotonic() < ends:
                        app.m_window.update()
                        time.sleep(0.02)
                    return "/" in Text("whole") and "%" in Text("right")

                assert page.m_open("singing", str(folder)) and "/" in Text("whole")
                assert int(Text("neurons").replace(",", "")) > 0, "a GRU has a size too"
                assert page.m_turn(page.POPULATION)
                assert Studio.c_Part(page, "charts").m_grus.m_pick("0")
                assert title.cget("text").startswith("GRU of generation")
                assert Text("whole") == stats.WAITS and Text("links") != stats.NONE
                assert Wait(), Text("whole")
                small = folder / SoundTrainer.SMALL
                assert page.m_turn(page.WINNERS) and page.m_pick(str(small))
                assert page.m_whose(page.GENERATION) and Wait(), Text("whole")
                assert stats.m_measured.m_close()

            runs = tmp_path / "runs"  # the window of a test looks for the scenes there too
            shutil.copytree(tmp_path / "features", runs / "features")
            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_stays_beside_the_batches(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The size is there at once; without scenes the points say so and nothing breaks."""
        try:
            runs = Studio.c_Runs(tmp_path)
            folder = runs / "specialists/round1/speech/stage1-1"
            genome = Joined.c_Parts(tmp_path)[VoiceKind.SPEECH]
            assert BatchLog(folder, 0).m_add([genome], np.array([0.4]))

            def Visit(app: Any, page: Any) -> None:
                """Pick the network of a batch, then one that was not kept, then the best."""
                stats, lists = Studio.c_Part(page, "drawing").m_stats, Studio.c_Part(page, "lists")
                assert page.m_open("speech", str(folder)) and lists.m_turn(lists.BATCHES)
                right = stats.m_cells["right"][1]
                assert right.cget("text").startswith("76.0"), "of the best one"
                assert page.m_batch(0, 0) and stats.m_frame.winfo_manager()
                links = stats.m_cells["links"][1].cget("text")
                assert links == f"{Population_Size(genome)['links']:,}"
                whole, ends = stats.m_cells["whole"][1], time.monotonic() + self.PATIENCE
                while whole.cget("text") == stats.WAITS and time.monotonic() < ends:
                    app.m_window.update()
                    time.sleep(0.02)
                assert whole.cget("text") == stats.NOT and right.cget("text") == stats.NONE
                assert page.m_batch(3, 0) and whole.cget("text") == stats.NOT, "not kept"
                assert page.m_whose(page.RUNNER) and "/" in whole.cget("text")
                price, value = (float(stats.m_cells[name][1].cget("text").replace(",", ""))
                                for name in ("price", "qac"))
                assert price > 0.0 < value and "ms" in stats.m_cells["chip"][1].cget("text")
                assert page.m_open("joined")
                assert stats.m_cells["whole"][1].cget("text") == stats.NONE
                assert "kinds" in stats.m_cells and stats.m_measured.m_close()

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass

    def test_a_dead_process_is_replaced(self, tmp_path: Path) -> None:
        """An answer is kept, a problem is told, and closing twice is allowed."""
        try:
            measured, ends = MeasuredNetworks(tmp_path), time.monotonic() + self.PATIENCE
            for _ in range(2):
                found = None
                while found is None and time.monotonic() < ends:
                    found = measured.m_get(tmp_path / "none", "speech", {"no": "network"})
                    time.sleep(0.02)
                assert found is not None and MeasuredNetworks.PROBLEM in found
                measured.m_close()
            assert not measured.m_close()
        except Exception:
            raise
        finally:
            pass
