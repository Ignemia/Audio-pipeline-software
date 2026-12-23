"""Settings survive closing the window; a new rule reaches runs that already started."""

from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_evolution_monitor_app import TestEvolutionMonitorApp as Window
from tools.vad_training.evolution_monitor_app import EvolutionMonitorApp
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.formant_feature_store import FormantFeatureStore
from tools.vad_training.formant_neat_trainer import FormantNeatTrainer
from tools.vad_training.training_rating import TrainingRating
from tools.vad_training.training_settings import TrainingSettings
from tools.vad_training.window_memory import WindowMemory

ui = pytest.importorskip("customtkinter")
pytest.importorskip("neat")
pytest.importorskip("torch")


class TestWindowMemory:
    """Everything is on disk the moment it changes."""

    def test_values_and_damage(self, tmp_path: Path) -> None:
        """A second reader sees each change; a damaged file starts empty."""
        try:
            memory = WindowMemory(tmp_path)
            assert memory.m_set("runners_neat", 3) and memory.m_set("x", 1)
            assert memory.m_set("x", None)
            again = WindowMemory(tmp_path)
            assert again.m_get("runners_neat") == 3 and again.m_get("x", 7) == 7
            (tmp_path / WindowMemory.FILE).write_text("{broken")
            assert WindowMemory(tmp_path).m_get("runners_neat") is None
        except Exception:
            raise
        finally:
            pass

    def test_reopened_window_shows_everything(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Runners, finish time, tab, rating and training settings, saved and unsaved."""
        try:
            runs, seen, original = Window.c_Run(tmp_path), [], ui.CTk.mainloop
            page = "_EvolutionMonitorApp__m_"

            def Open(visit: Any) -> int:
                """Open the window, do something, close it without saying goodbye."""
                app = EvolutionMonitorApp()

                def Loop(window: Any) -> bool:
                    """Visit inside the real event loop."""
                    window.after(300, lambda: seen.append(visit(app)))
                    original(window)
                    return True

                monkeypatch.setattr(ui.CTk, "mainloop", Loop)
                return app.m_run(str(runs), str(tmp_path), close_after_ms=1500)

            def Change(app: Any) -> bool:
                """Set one value of every kind."""
                getattr(app, page + "slots")["gru"].set("5")
                getattr(app, page + "until").insert(0, "-1:30")
                getattr(app, page + "remember")()
                rating = getattr(app, page + "rating")
                rating._RatingTab__m_sliders["speech_power"].m_set(6.0)
                rating._RatingTab__m_changed()
                limit = rating._RatingTab__m_sliders["accept_error"]
                field = limit._ValueSlider__m_field
                for text, value in (("7,5 %", 0.075), ("700", 0.075), ("12", 0.12)):
                    field.delete(0, "end")
                    field.insert(0, text)
                    limit._ValueSlider__m_typing()
                    assert rating._RatingTab__m_rule.m_accept_error == pytest.approx(value)
                assert field.get() == "12", "typing is not rewritten"
                assert rating._RatingTab__m_save.cget("state") == "normal"
                app.m_show_tab("NEAT")
                panel = getattr(app, page + "methods")["NEAT"]._EvolutionOverviewTab__m_settings
                panel._SettingsPanel__m_fields["population"].delete(0, "end")
                panel._SettingsPanel__m_fields["population"].insert(0, "777")
                panel._SettingsPanel__m_typed()
                minutes = panel._SettingsPanel__m_fields["minutes"]
                stored = minutes.get()
                minutes.delete(0, "end")
                minutes.insert(0, "-1")
                assert not panel._SettingsPanel__m_press_new()
                assert "Not saved. Longest training" in panel._SettingsPanel__m_title.cget("text")
                minutes.delete(0, "end")
                minutes.insert(0, stored)
                panel._SettingsPanel__m_typed()
                return True

            def Look(app: Any) -> tuple:
                """Read the same values back."""
                rating = getattr(app, page + "rating")
                method = getattr(app, page + "methods")["NEAT"]
                fields = method._EvolutionOverviewTab__m_settings._SettingsPanel__m_fields
                return (
                    getattr(app, page + "slots")["gru"].get(), getattr(app, page + "until").get(),
                    getattr(app, page + "shown"), fields["population"].get(),
                    round(rating._RatingTab__m_sliders["speech_power"].m_get(), 2),
                )

            for visit in (Change, Look):  # opening many windows in one process can fail once
                assert any(Open(visit) == 0 for _ in range(4)), "the window did not open"
            assert seen == [True, ("5", "-1:30", "NEAT", "777", 6.0)]
            assert not (runs / TrainingRating.FILE).is_file(), "a draft is not the saved rule"
        except Exception:
            raise
        finally:
            pass

    def test_new_rule_reaches_a_started_run(self, tmp_path: Path) -> None:
        """The front runner stays and is judged by the new rule."""
        try:
            folder = Window.c_Run(tmp_path) / "neat_seed0"
            link, rule = EvolutionRunFolder(folder), TrainingRating()
            before = link.m_read_status()["facts"]
            rule.m_from_dict({"speech_power": 1.0})
            settings = TrainingSettings("neat")
            settings.m_change({"generations": 5, "population": 60})
            settings.m_save(folder)
            link.m_send_command(link.RATING, rule.m_to_dict())
            store = FormantFeatureStore(tmp_path / "features", workers=1)
            trainer = FormantNeatTrainer(store, folder, checkpoint=link.m_find_checkpoint())
            assert trainer.m_evolve(0).m_is_ok()
            assert TrainingRating.s_Load(folder).m_speech_power == 1.0
            after = link.m_read_status()["facts"]
            assert rule.m_rate(after) >= rule.m_rate(before) - 1e-3
        except Exception:
            raise
        finally:
            pass
