"""The training window opens, shows runs, opens a network for editing and scores it."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from tests.test_tools.test_formant_gradient_trainer import TestFormantGradientTrainer as Problem
from tools.vad_training.design_store import DesignStore
from tools.vad_training.enums import FormantModelKind
from tools.vad_training.evolution_monitor_app import EvolutionMonitorApp
from tools.vad_training.evolution_overview_tab.utils import Overview_Step
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_gradient_trainer import FormantGradientTrainer
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.network_canvas.utils import (
    Network_From_Genome,
    Network_From_Model,
    Network_Places,
    Network_Trim,
)
from tools.vad_training.network_trial import NetworkTrial
from tools.vad_training.pretrain_job import PretrainJob
from tools.vad_training.training_settings import TrainingSettings

ui = pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestEvolutionMonitorApp:
    """One short real run is enough for every page."""

    @staticmethod
    def c_Run(folder: Path) -> Path:
        """Train a few generations; returns the runs folder."""
        try:
            (folder / "features").mkdir()
            store = Problem.c_Cache(folder / "features")
            runs = folder / "runs"
            trainer = FormantNeatTrainer(store, runs / "neat_seed0", population=60, generations=4)
            assert trainer.m_evolve(0).m_is_ok()
            return runs
        except Exception:
            raise
        finally:
            pass

    def test_every_page_with_a_real_run(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Overview, method tab, a generation's winner, and editing up to Send."""
        try:
            runs = self.c_Run(tmp_path)
            app, seen = EvolutionMonitorApp(), []
            jobs: list[int] = []

            def Start(_: Any, design: dict[str, Any], orders: list[Any], count: int) -> bool:
                """Remember a pretraining instead of starting its process."""
                assert design["genome"] is not None and len(orders) == 5
                jobs.append(count)
                return True

            monkeypatch.setattr(PretrainJob, "m_start", Start)
            original = ui.CTk.mainloop

            def Visit() -> bool:
                """Walk through the window."""
                page = "_EvolutionMonitorApp__m_"
                seen.append(app.m_show_tab("NEAT"))
                tab = getattr(app, page + "methods")["NEAT"]
                seen.append(tab.m_pick_record(2))
                seen.append(tab._EvolutionOverviewTab__m_press_edit())
                app.m_show_tab("NEAT")
                part = "_EvolutionOverviewTab__m_"
                getattr(tab, part + "view").set(tab.POPULATION)
                getattr(tab, part + "switch")(tab.POPULATION)
                crowd = getattr(tab, part + "population")
                seen.append("from generation 3 of NEAT 1" in crowd.m_get_origin())
                bar = getattr(tab, part + "likes")
                seen.append(bar.m_press() and bar.m_press())  # liked, and taken back
                seen.append(tab._EvolutionOverviewTab__m_press_edit())
                design = getattr(app, page + "design")
                seen.append(design.m_get_folder().endswith("neat_seed0"))
                design._NetworkDesignTab__m_board.m_add_neuron()
                seen.append(design.m_save())
                seen.append(design.m_send())  # nothing trains: it waits for every NEAT runner
                panel = design._NetworkDesignTab__m_pretrain
                panel.m_switch.select()
                panel.m_generations.delete(0, "end")
                panel.m_generations.insert(0, "99")  # too few: refused
                seen.append(not design.m_send())
                panel.m_generations.delete(0, "end")
                panel.m_generations.insert(0, "120")
                seen.append(design.m_send() and jobs == [120])
                panel.m_switch.deselect()
                seen.append(design.m_open(DesignStore(runs).m_list()[-1][1]))
                seen.append(design.m_new())
                seen.append(app.m_show_tab("Overview"))
                return True

            def Loop(window: Any) -> bool:
                """Run the visit inside the real event loop."""
                window.after(300, Visit)
                original(window)
                return True

            monkeypatch.setattr(ui.CTk, "mainloop", Loop)
            code = app.m_run(str(runs), str(tmp_path), close_after_ms=2500)
            if code and not seen:
                pytest.skip("no display")
            assert seen == [True] * 14
            assert not EvolutionRunFolder(runs / "neat_seed0").m_take_commands()
            store = DesignStore(runs)
            assert store.m_count_waiting() == {f"NEAT {n}": 1 for n in range(1, 6)}
            draft = store.m_read_draft()
            assert draft is not None and len(store.m_list()) >= 1
        except Exception:
            raise
        finally:
            pass

    def test_every_step_of_a_gru_shows_its_network(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A GRU keeps one version: a click on any step draws that one and says so."""
        try:
            (tmp_path / "features").mkdir()
            runs, data = tmp_path / "runs", Problem.c_Cache(tmp_path / "features")
            plan = TrainingSettings("gru")
            plan.m_change({"generations": 1, "steps": 60, "check_every": 20, "units": 8,
                           "learning_rate": 0.05})
            plan.m_save(runs / "gru_seed0")
            trainer = FormantGradientTrainer(data, runs / "gru_seed0")
            assert trainer.m_train(FormantModelKind.GRU, 0).m_is_ok()
            app, drawn, words = EvolutionMonitorApp(), [], []
            original = ui.CTk.mainloop

            def Visit() -> bool:
                """Click on every step."""
                part = "_EvolutionOverviewTab__m_"
                app.m_show_tab("GRU")
                page = "_EvolutionMonitorApp__m_methods"
                tab = getattr(app, page)["GRU"]
                for index in range(len(getattr(tab, part + "records"))):
                    drawn.append(tab.m_pick_record(index))
                    words.append(getattr(tab, part + "facts").cget("text"))
                return True

            def Loop(window: Any) -> bool:
                """Run the visit inside the real event loop."""
                window.after(300, Visit)
                original(window)
                return True

            monkeypatch.setattr(ui.CTk, "mainloop", Loop)
            code = app.m_run(str(runs), str(tmp_path), close_after_ms=1500)
            if code and not drawn:
                pytest.skip("no display")
            assert len(drawn) >= 3 and all(drawn), "a network each time"
            assert sum("the best version so far" in text for text in words) == 1
            assert all("Score as a teacher" in text for text in words)
        except Exception:
            raise
        finally:
            pass

    def test_picked_steps_in_words(self) -> None:
        """The version that was kept is the one that set the last best error."""
        try:
            records = [{"step": 1, "dev_loss": 0.5, "best_dev_loss": 0.5},
                       {"step": 96, "dev_loss": 0.3, "best_dev_loss": 0.3},
                       {"step": 1056, "dev_loss": 0.4, "best_dev_loss": 0.3}]
            assert Overview_Step(records, 1) == "Step 96: error 0.300, the best version so far"
            for index, start in ((0, "Step 1: error 0.500"), (2, "Step 1,056: error 0.400")):
                text = Overview_Step(records, index)
                assert text.startswith(start) and text.endswith("the drawing shows step 96")
            assert Overview_Step([], 0) == ""
            joined = [{**records[0], "generation": 2, "origin": "GRU 2 and GRU 3 joined"},
                      {**records[1], "generation": 2}]
            assert Overview_Step(joined, 1).endswith(
                "best version so far\nGeneration 2: GRU 2 and GRU 3 joined"
            )
        except Exception:
            raise
        finally:
            pass

    def test_drawing_and_trial_agree_with_the_run(self, tmp_path: Path) -> None:
        """Model file and genome give the same picture; the trial repeats the saved score."""
        try:
            from tools.vad_training.evolution_run_store import EvolutionRunStore

            folder = self.c_Run(tmp_path) / "neat_seed0"
            genome = EvolutionRunFolder(folder).m_read_genome()
            model = EvolutionRunStore(tmp_path).m_read_model(folder)
            assert model is not None
            views = [Network_Trim(v) for v in (Network_From_Model(model),
                                               Network_From_Genome(genome))]
            weights = [sorted(link["weight"] for link in view["links"]) for view in views]
            np.testing.assert_allclose(weights[0], weights[1])
            back = pickle.loads(pickle.dumps(genome))
            ends, gene = next(iter(back.connections.items()))
            back.connections[(-17, ends[1])] = gene
            view = Network_From_Genome(back, (200.0,))
            assert -17 in {node["id"] for node in view["nodes"]}, "hears earlier sound"
            assert -17 in Network_Places(view, 900.0, 600.0)
            places = Network_Places(views[1], 900.0, 600.0)
            assert set(places) == {node["id"] for node in views[1]["nodes"]}
            assert all(0 < x < 900 and 0 < y < 600 for x, y in places.values())
            scores = NetworkTrial(tmp_path).m_score([genome, pickle.loads(pickle.dumps(genome))],
                                                    folder)
            assert scores[0] == scores[1]
            assert scores[0]["score"] == pytest.approx(model["dev_auc"], abs=1e-3)
        except Exception:
            raise
        finally:
            pass
