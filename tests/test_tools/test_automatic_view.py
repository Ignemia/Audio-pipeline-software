"""The button "Automatic view" in the real window: it follows, and a choice by hand ends it."""

import json
from pathlib import Path
from typing import Any

import pytest

from tools.vad_training.automatic_view import AutomaticView
from tools.vad_training.evolution_monitor_app import EvolutionMonitorApp
from tools.vad_training.evolution_run_folder import EvolutionRunFolder
from tools.vad_training.window_memory import WindowMemory

ui = pytest.importorskip("customtkinter")


class TestAutomaticView:
    """Made-up run folders; nothing trains."""

    @staticmethod
    def c_Report(folder: Path, error: float) -> bool:
        """Write a running run with one result; a smaller error means a higher rating."""
        try:
            heard = 1.0 - error
            facts = {
                "opening_error": error, "noise": 0.1, "open_noise": 0.1, "open_speech": heard,
                "open_whisper": heard, "open_singing": heard,
            }
            assert EvolutionRunFolder(folder).m_write_status(state="running", facts=facts)
            record = {"generation": 0, "best_dev_loss": error, "dev_loss": error}
            (folder / "history.jsonl").write_text(json.dumps(record) + "\n", encoding="utf-8")
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Open(
        runs: Path, monkeypatch: pytest.MonkeyPatch, visit: Any, app: EvolutionMonitorApp,
        close_after_ms: int = 2000,
    ) -> bool:
        """Run the window once and call visit inside its event loop."""
        try:
            original = ui.CTk.mainloop

            def Loop(window: Any) -> bool:
                """Run the visit inside the real event loop."""
                window.after(300, Begin, window)
                original(window)
                return True

            def Begin(window: Any) -> bool:
                """Wait for the window: showing it already handles events once."""
                if window._window_exists:
                    return bool(visit())
                window.after(50, Begin, window)
                return False

            with monkeypatch.context() as patch:
                patch.setattr(ui.CTk, "mainloop", Loop)
                return app.m_run(str(runs), str(runs), close_after_ms=close_after_ms) == 0
        except Exception:
            raise
        finally:
            pass

    def test_follows_until_the_user_chooses(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """GRU first, then the better NEAT or HYBRID; a tab or a run ends it; it is kept."""
        try:
            runs = tmp_path / "runs"
            self.c_Report(runs / "gru_seed1", 0.1)
            app, seen = EvolutionMonitorApp(), []
            part = "_EvolutionMonitorApp__m_"

            def Shown() -> tuple[str, str]:
                """Return the tab in front and the folder of the run picked on it."""
                name = getattr(app, part + "shown")
                page = getattr(app, part + "methods").get(name)
                row = getattr(page, "_EvolutionOverviewTab__m_row", None)
                return name, Path(row["folder"]).name if row else ""

            def Visit() -> bool:
                """Switch on, let better networks appear, then choose by hand."""
                auto = getattr(app, part + "auto")
                tabs = getattr(app, part + "tabs")
                refresh = getattr(app, part + "refresh")
                methods = getattr(app, part + "methods")
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL)
                auto.m_press()
                seen.append(Shown() == ("GRU", "gru_seed1"))
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL_ON)
                self.c_Report(runs / "neat_seed2", 0.3)
                refresh()
                seen.append(Shown() == ("NEAT", "neat_seed2"))
                self.c_Report(runs / "hybrid_seed3", 0.2)
                refresh()
                seen.append(Shown() == ("HYBRID", "hybrid_seed3"))
                tabs._buttons_dict["Overview"].invoke()  # as a click does
                refresh()
                seen.append(Shown()[0] == "Overview")
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL)
                seen.append(WindowMemory(runs).m_get(AutomaticView.MEMORY) is False)
                auto.m_press()
                seen.append(Shown() == ("HYBRID", "hybrid_seed3"))
                methods["HYBRID"].m_pick_run(0)
                refresh()
                seen.append(Shown() == ("HYBRID", "hybrid_seed0"))
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL)
                auto.m_press()
                methods["HYBRID"].m_pick_record(0)
                app.m_window.update()  # the table's event, handled before the next click
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL)
                auto.m_press()
                app.m_window.update()
                refresh()
                seen.append(Shown() == ("HYBRID", "hybrid_seed3"))
                seen.append(auto.m_button.cget("text") == AutomaticView.LABEL_ON)
                return True

            if not self.c_Open(runs, monkeypatch, Visit, app) and not seen:
                pytest.skip("no display")
            assert seen == [True] * 14

            again, kept = EvolutionMonitorApp(), []
            WindowMemory(runs).m_set("tab", "Rating")

            def Look() -> bool:
                """The next opening goes on following."""
                auto = getattr(again, part + "auto")
                kept.append(auto.m_button.cget("text") == AutomaticView.LABEL_ON)
                kept.append(getattr(again, part + "shown") == "HYBRID")
                return True

            assert self.c_Open(runs, monkeypatch, Look, again)
            assert kept == [True, True]
        except Exception:
            raise
        finally:
            pass
