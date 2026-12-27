"""The line at the bottom says what the picked network does, and for how long."""

import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_tools.test_specialist_studio import TestSpecialistStudio as Studio
from tools.vad_training.activity_bar import ActivityBar
from tools.vad_training.monitor_theme import MonitorTheme as T
from tools.vad_training.program_step import ProgramStep
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.specialist_studio import SpecialistStudio
from tools.vad_training.step_folder import StepFolder


class TestActivityBar:
    """Words for every state, then the window."""

    def test_a_training_says_what_it_does(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Since when, and how long the same took the last time; only while it is at work."""
        try:
            clock = [1000.0]
            monkeypatch.setattr(time, "time", lambda: clock[0])
            assert not RunActivity.s_Say("nobody trains") and not RunActivity.s_Read(tmp_path)
            assert RunActivity.s_Begin(tmp_path) and RunActivity.s_Say("testing batch 1 of 12")
            assert not RunActivity.s_Say("testing batch 1 of 12"), "it goes on"
            clock[0] += 43.0
            assert RunActivity.s_Say("testing batch 2 of 12")
            assert RunActivity.s_Read(tmp_path) == {
                "words": "testing batch 2 of 12", "since": 1043.0, "usual": 43.0}
            clock[0] += 40.0
            RunActivity.s_Say("breeding the next generation")
            assert RunActivity.s_Read(tmp_path)["usual"] is None
            (tmp_path / RunActivity.FILE).write_text("[", encoding="utf-8")
            assert RunActivity.s_Read(tmp_path) == {}
        except Exception:
            raise
        finally:
            RunActivity.s_Begin(None)

    def test_words(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """What it does, why it waits, and when a step takes suspiciously long."""
        try:
            home = StepFolder.s_Of(tmp_path, "speech", 1)
            row: dict[str, Any] = {"step": ProgramStep(), "homes": [home], "home": home,
                                   "over": "", "state": "running", "values": {},
                                   "status": {"updated": 995.0, "tested": 3, "batches": 12}}

            def Words(busy: bool = True, **changes: Any) -> tuple[str, str]:
                """Return the line for a changed row."""
                return ActivityBar.s_Words("speech", [{"speech": {**row, **changes}}], busy, 1000.0)

            assert Words() == (
                "Speech: training, 3 of 12 batches tested \u00b7 last news 5 s ago", T.ACCENT_LIGHT)
            assert Words(status={"updated": 500.0})[1] == T.WARNING
            monkeypatch.setattr(RunActivity, "s_Read", lambda _: {
                "words": "testing batch 4 of 12", "since": 965.0, "usual": 43.0})
            assert Words() == ("Speech: testing batch 4 of 12 \u00b7 35 s, last time 43 s",
                               T.ACCENT_LIGHT)
            monkeypatch.setattr(RunActivity, "s_Read", lambda _: {
                "words": "testing batch 4 of 12", "since": 800.0, "usual": 43.0})
            words, tone = Words()
            assert "3 min 20 s" in words and "slower than usual" in words and tone == T.WARNING
            assert Words(state="paused")[0] == "Speech: paused"
            assert "nothing trains" in Words(False, state="waiting")[0]
            assert "runner is free" in Words(state="again")[0]
            assert "all goals are reached" in Words(state="finished", over="met")[0]
            assert "not in the program" in ActivityBar.s_Words("noise", [], True, 1.0)[0]
        except Exception:
            raise
        finally:
            pass

    def test_in_the_window(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """It follows the picked network, beside what the window says."""
        try:
            pytest.importorskip("customtkinter")

            def Visit(app: Any, page: Any) -> None:
                """Pick two networks."""
                for name, title in (("whisper", "Whisper"), ("noise", "Noise")):
                    assert page.m_open(name) and app.m_refresh()
                    assert app.m_activity.m_words.cget("text").startswith(f"{title}: ")
                app.m_say("Something")
                assert "Something" in app.m_status.cget("text")

            assert Studio().m_visit(Studio.c_Runs(tmp_path), monkeypatch, Visit,
                                    SpecialistStudio.MODELS)
        except Exception:
            raise
        finally:
            pass
