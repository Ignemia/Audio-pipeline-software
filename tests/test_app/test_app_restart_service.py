"""AppRestartService: save, stop, start again, in that order, and only once."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from src.app import AppRestartConstants, AppRestartService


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

    def m_make_service(self) -> AppRestartService:
        """Build the service around the recorded steps."""
        try:
            return AppRestartService(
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

    def test_a_process_that_cannot_start_itself_says_so_and_saves_nothing(self) -> None:
        """Blaming the settings would send the user looking in the wrong place."""
        try:
            service = AppRestartService(
                save=lambda: self.m_step("save"),
                stop=lambda: self.m_step("stop"),
                launch=lambda: self.m_step("launch"),
                leave=lambda: self.m_step("leave"),
                can_launch=lambda: False,
            )
            result = service.m_request_restart("model changed")
            assert result.m_get_message() == AppRestartConstants.MSG_CANNOT_LAUNCH
            assert self.m_calls == []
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
            calls: list[tuple[str, list[str]]] = []
            monkeypatch.setattr(sys, "platform", platform)
            monkeypatch.setattr(os, "execv", lambda _, argv: calls.append(("replace", argv)))
            monkeypatch.setattr(
                subprocess, "Popen", lambda argv, **_: calls.append(("child", argv))
            )
            assert AppRestartService.s_Launch()
            expected = "child" if platform == "win32" else "replace"
            assert calls[0] == (expected, [sys.executable, *sys.orig_argv[1:]])
        except Exception:
            raise
        finally:
            pass

    def test_a_request_during_a_restart_is_refused(self) -> None:
        """A second click while the first still launches starts nothing."""
        try:
            inner: list[bool] = []

            def launch() -> bool:
                """Ask again from inside the launch."""
                inner.append(service.m_request_restart("again").m_is_err())
                return self.m_step("launch")

            service = AppRestartService(
                save=lambda: self.m_step("save"),
                stop=lambda: self.m_step("stop"),
                launch=launch,
                leave=lambda: self.m_step("leave"),
            )
            assert service.m_request_restart("model changed").m_is_ok()
            assert inner == [True]
            assert self.m_calls == ["save", "stop", "launch", "leave"]
        except Exception:
            raise
        finally:
            pass

    def test_ctrl_c_during_the_stop_starts_no_new_app(self) -> None:
        """Whoever closes the app while it restarts wants it closed; this process leaves."""
        try:
            service = AppRestartService(
                save=lambda: self.m_step("save"),
                stop=lambda: self.m_step("stop"),
                launch=lambda: self.m_step("launch"),
                leave=lambda: self.m_step("leave"),
                is_closing=lambda: "stop" in self.m_calls,
            )
            result = service.m_request_restart("model changed")
            assert result.m_is_ok() and result.m_get_data() is False
            assert self.m_calls == ["save", "stop", "leave"]
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_stop_does_not_keep_the_old_app(self) -> None:
        """The new process still starts and this one leaves."""
        try:
            self.m_failing = "stop"
            assert self.m_make_service().m_request_restart("model changed").m_is_ok()
            assert self.m_calls == ["save", "stop", "launch", "leave"]
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("platform", ["linux", "win32"])
    @pytest.mark.parametrize(("failures", "launched"), [(1, True), (3, False)])
    def test_a_launch_is_tried_three_times(
        self, platform: str, failures: int, launched: bool, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """An OSError is tried again; after the third the launch reports failure."""
        try:
            attempts: list[int] = []

            def start(*_args: object, **_kwargs: object) -> bool:
                """Refuse the first attempts."""
                attempts.append(1)
                if len(attempts) <= failures:
                    raise OSError("refused")
                return True

            monkeypatch.setattr(sys, "platform", platform)
            monkeypatch.setattr(os, "execv", start)
            # Off Windows the replaced execv returns, so Popen follows and must not be real.
            child = start if platform == "win32" else lambda *_args, **_kwargs: True
            monkeypatch.setattr(subprocess, "Popen", child)
            assert AppRestartService.s_Launch() is launched
            assert len(attempts) == min(failures + 1, 3)
        except Exception:
            raise
        finally:
            pass

    def test_can_launch_needs_a_command_line_and_an_interpreter(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Without either there is nothing to start a copy with."""
        try:
            monkeypatch.setattr(sys, "orig_argv", ["python", "main.py"])
            assert AppRestartService.s_CanLaunch()
            monkeypatch.setattr(sys, "executable", str(tmp_path / "missing"))
            assert not AppRestartService.s_CanLaunch()
            monkeypatch.undo()
            monkeypatch.setattr(sys, "orig_argv", ["python"])
            assert not AppRestartService.s_CanLaunch()
        except Exception:
            raise
        finally:
            pass
