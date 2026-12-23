"""AppRestartService: save, stop, start again, in that order, and only once."""

import os
import subprocess
import sys
from typing import Any

import pytest

from tests.support.milestone_plan_loader import MilestonePlanLoader


class TestAppRestartService:
    """Every step is recorded; no process is started or ended."""

    def setup_method(self) -> bool:
        """All steps succeed at first."""
        try:
            self.m_calls: list[str] = []
            self.m_failing: str = ""
            return True
        except Exception:
            raise
        finally:
            pass

    def m_step(self, name: str) -> bool:
        """Record a step."""
        try:
            self.m_calls.append(name)
            return name != self.m_failing
        except Exception:
            raise
        finally:
            pass

    def m_make_service(self) -> Any:
        """Build the service around the recorded steps."""
        try:
            return MilestonePlanLoader.s_Require("M16", "src.app", "AppRestartService")(
                save=lambda: self.m_step("save"),
                stop=lambda: self.m_step("stop"),
                launch=lambda: self.m_step("launch"),
                leave=lambda: self.m_step("leave"),
            )
        except Exception:
            raise
        finally:
            pass

    def test_restart_order(self) -> None:
        """The sound device is free before the new process starts; a second click is ignored."""
        try:
            service = self.m_make_service()
            assert service.m_request_restart("model changed").m_is_ok()
            assert self.m_calls == ["save", "stop", "launch", "leave"]
            assert service.m_request_restart("model changed").m_is_err()
            assert self.m_calls == ["save", "stop", "launch", "leave"]
        except Exception:
            raise
        finally:
            pass

    def test_unsaved_settings_cancel_the_restart(self) -> None:
        """Otherwise the app would come back with the old model."""
        try:
            self.m_failing = "save"
            assert self.m_make_service().m_request_restart("model changed").m_is_err()
            assert self.m_calls == ["save"]
        except Exception:
            raise
        finally:
            pass

    def test_failed_launch_says_the_app_is_closed(self) -> None:
        """The app has stopped by then, so the message must not claim it is still there."""
        try:
            self.m_failing = "launch"
            result = self.m_make_service().m_request_restart("model changed")
            assert result.m_is_err() and "closed" in result.m_get_message()
            assert "leave" not in self.m_calls
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("platform", ["linux", "darwin", "win32"])
    def test_launch_replaces_the_process_off_windows(
        self, platform: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A container ends with its first process, so a child would not survive it."""
        try:
            service = MilestonePlanLoader.s_Require("M16", "src.app", "AppRestartService")
            calls: list[tuple[str, list[str]]] = []
            monkeypatch.setattr(sys, "platform", platform)
            monkeypatch.setattr(os, "execv", lambda _, argv: calls.append(("replace", argv)))
            monkeypatch.setattr(
                subprocess, "Popen", lambda argv, **_: calls.append(("child", argv))
            )
            service.s_Launch()
            expected = "child" if platform == "win32" else "replace"
            assert calls[0] == (expected, [sys.executable, *sys.orig_argv[1:]])
        except Exception:
            raise
        finally:
            pass
