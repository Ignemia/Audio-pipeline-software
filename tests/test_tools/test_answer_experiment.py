"""The experiment on the graphics chip inside the processor, and its page."""

import json
import pickle
import random
from pathlib import Path
from typing import Any

import pytest

from src.dsp_nodes.formant_vad import FormantVadConstants as N
from tests.test_tools.test_answer_neurons import TestAnswerNeurons as Networks
from tests.test_tools.test_specialist_round import TestSpecialistRound as Rounds
from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.answer_experiment import AnswerExperiment
from tools.vad_training.chip_population import ChipPopulation
from tools.vad_training.experiment_plan import ExperimentPlan
from tools.vad_training.network_shape import NetworkShape
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.studio_settings import StudioSettings


class TestAnswerExperiment:
    """One test really trains, for seconds, on that chip and nowhere else."""

    def test_plan(self, tmp_path: Path) -> None:
        """Values are checked, runs are counted, and a silent run is not at work."""
        try:
            plan = ExperimentPlan().m_typed("sound", "Whisper").m_typed("networks", "64")
            assert (plan.m_sound, plan.m_networks) == ("whisper", 64)
            assert ExperimentPlan.s_FromDict(plan.m_to_dict()) == plan
            for name, value in (("networks", "3"), ("jobs", "200"), ("minutes", "soon"),
                                ("sound", "Noise")):
                with pytest.raises(ValueError):
                    plan.m_typed(name, value)
            assert ExperimentPlan.s_FromDict({"networks": "x"}) == ExperimentPlan()
            assert not ExperimentPlan.s_IsActive(tmp_path)
            folder = plan.m_begin(tmp_path)
            assert folder.name == "run1" and ExperimentPlan.s_IsActive(tmp_path)
            assert plan.m_begin(tmp_path).name == "run2" == (
                ExperimentPlan.s_Newest(tmp_path) or Path()).name
            StepFolder.s_Store(tmp_path / "experiment/run2/state.json", {
                "state": "running", "updated": 5.0})
            assert not ExperimentPlan.s_IsActive(tmp_path)
        except Exception:
            raise
        finally:
            pass

    def test_really_trains(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Both groups on the same scenes; the kept network with trait neurons keeps the rules."""
        try:
            pytest.importorskip("neat")
            cl = pytest.importorskip("pyopencl")
            try:
                ChipPopulation.s_Device(cl)
            except ValueError as exc:
                pytest.skip(str(exc))
            special, _ = Rounds.c_Round(tmp_path)
            Rounds.c_Scenes(tmp_path)
            monkeypatch.setitem(ExperimentPlan.LIMITS, "networks", (8, 2000))
            plan = ExperimentPlan("speech", 60, 8, 0.1, 50.0)
            folder = plan.m_begin(special.m_root)
            assert AnswerExperiment(folder, tmp_path).m_run() == 0
            state, history = ExperimentPlan.s_State(folder), AnswerExperiment.s_History(folder)
            assert state["state"] == "finished" and state["generation"] == len(history) >= 2
            assert history[-1].keys() >= {"generation", "seconds", "answers", "plain"}
            best = [line["answers"] for line in history]
            sides = state["sides"]
            assert max(best) <= 1.0 and sides["answers"]["points"] == best[-1]
            assert {"job_own", "job_others", "job_noise"} <= sides["answers"].keys()
            assert "job_own" not in sides["plain"] and "Radeon" in state["chip"]
            genome = pickle.loads((folder / "answers.pkl").read_bytes())
            assert len(genome.answers) == 3 and all(
                source in genome.answers for source, target in genome.connections
                if target == N.OPEN)
            assert not hasattr(pickle.loads((folder / "plain.pkl").read_bytes()), "answers")
            second = plan.m_begin(special.m_root)
            ExperimentPlan.s_Stop(second)
            assert AnswerExperiment(second, tmp_path).m_run() == 0
            assert ExperimentPlan.s_State(second)["state"] == "stopped"
            broken = plan.m_begin(special.m_root)
            assert AnswerExperiment(broken, tmp_path / "nowhere").m_run() == 1
            assert ExperimentPlan.s_State(broken)["state"] == "failed"
        except Exception:
            raise
        finally:
            NetworkShape.s_Use()

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Set it, start it, look at both groups, stop it. Opening the page starts nothing."""
        try:
            runs = Studio.c_Runs(tmp_path)
            root, begun = runs / "specialists", []
            monkeypatch.setattr(AnswerExperiment, "s_Start", staticmethod(
                lambda folder, data: begun.append((folder, data)) or 1))

            def Visit(app: Any, page: Any) -> None:
                """Use the tab from the first start to a result."""
                assert not begun and page.m_go.cget("text") == page.START
                assert page.m_sheet.m_set("sound", "Singing") and page.m_sheet.m_set(
                    "networks", "128")
                assert not page.m_sheet.m_set("scenes", "9000")
                assert StudioSettings(root).m_get("experiment")["sound"] == "singing"
                assert page.m_press() and len(begun) == 1
                folder = begun[0][0]
                assert page.m_go.cget("text") == page.STOP
                plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
                assert (plan["sound"], plan["networks"]) == ("singing", 128)
                facts = {"own": 0.8, "others": 0.6, "noise": 0.7, "points": 0.4, "worth": 0.3,
                         "neurons": 5, "links": 60, "price": 12.5, "generation": 3}
                jobs = {"job_own": 0.9, "job_others": 0.55, "job_noise": 0.75}
                for place, side in enumerate(("answers", "plain")):
                    (folder / f"{side}.pkl").write_bytes(pickle.dumps(Networks.c_Plain(
                        Networks.c_Genome(random.Random(place), place, side == "answers"))))
                (folder / "history.jsonl").write_text("".join(json.dumps({
                    "generation": step, "answers": 0.1 * step, "plain": 0.08 * step}) + "\n"
                    for step in range(1, 5)) + "{half", encoding="utf-8")
                state = ExperimentPlan.s_State(folder)
                StepFolder.s_Store(folder / "state.json", {
                    **state, "state": "running", "generation": 4, "pace": 3.5, "seconds": 90.0,
                    "chip": "Chip", "sound": "singing", "times": [],
                    "sides": {"answers": {**facts, **jobs}, "plain": facts}})
                assert page.m_refresh() and "Generation 4" in page.m_state.cget("text")
                assert page.m_cells["own", "plain"].cget("text") == "80.0%"
                assert page.m_jobs["own"][0].cget("text") == "90.0%"
                shown = Studio.c_Part(page.m_canvas, "view")
                assert {"own sound", "refuses voices", "refuses noise"} <= {
                    node.get("name") for node in shown["nodes"]}
                assert page.m_turn("Normal") and "own sound" not in {
                    node.get("name") for node in Studio.c_Part(page.m_canvas, "view")["nodes"]}
                app.m_window.update()
                assert page.m_press() and (folder / "stop").is_file() and len(begun) == 1

            assert Studio().m_visit(runs, monkeypatch, Visit, SpecialistStudio.TRIAL)
        except Exception:
            raise
        finally:
            pass
