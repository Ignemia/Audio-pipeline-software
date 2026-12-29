"""How the app starts from the command line and how it ends: exit codes and the last stop."""

import signal
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.app import MainEntryPoint
from src.app.application_launcher import application_launcher
from src.app.enums import AppExitCode
from src.app.main_entry_point import main_entry_point
from tests.support.launcher_rig import LauncherRig


class TestMainEntryPoint:
    """The first tests replace launcher and supervisor, the last ones run the real launcher."""

    @pytest.fixture(autouse=True)
    def m_replace(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Record the calls to launcher and supervisor; a test sets what the launcher does."""
        try:
            self.m_calls: list[str] = []
            self.m_can_restart: bool | None = None
            self.m_run: Callable[[], int] = lambda: AppExitCode.OK
            monkeypatch.setattr(main_entry_point, "ApplicationLauncher", self.m_build_launcher)
            monkeypatch.setattr(MainEntryPoint, "c_BuildSupervisor", self.m_build_supervisor)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_note(self, call: str) -> bool:
        """Record one call and report success."""
        try:
            self.m_calls.append(call)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_build_launcher(self, options: object) -> SimpleNamespace:
        """Stand in for the launcher."""
        try:
            assert options is not None
            self.m_note("launcher built")
            return SimpleNamespace(m_run_blocking=lambda: self.m_note("run") and self.m_run())
        except Exception:
            raise
        finally:
            pass

    def m_build_supervisor(self, _launcher: object, can_restart: bool) -> SimpleNamespace:
        """Stand in for the supervisor."""
        try:
            self.m_can_restart = can_restart
            return SimpleNamespace(
                m_start=lambda: self.m_note("supervisor started"),
                m_stop=lambda: self.m_note("supervisor stopped"),
            )
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_Fail(*_args: object, **_options: object) -> int:
        """Break off like a part that cannot be built."""
        try:
            raise RuntimeError("no such device")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("option", "code"),
        [("--help", 0), ("--no-such-option", 2)],
    )
    def test_help_and_a_wrong_option_start_nothing(self, option: str, code: int) -> None:
        """The codes are what scripts and the shell expect."""
        try:
            assert MainEntryPoint.s_Execute(["main.py", option]) == code
            assert self.m_calls == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("options", "can_restart"), [([], True), (["--no-persist"], False)]
    )
    def test_supervisor_runs_as_long_as_the_app(
        self, options: list[str], can_restart: bool
    ) -> None:
        """Its thread is no daemon: without the stop the process would never end."""
        try:
            assert MainEntryPoint.s_Execute(["main.py", *options]) == 0
            assert self.m_calls == [
                "launcher built",
                "supervisor started",
                "run",
                "supervisor stopped",
            ]
            assert self.m_can_restart is can_restart
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("does_raise", [False, True])
    def test_supervisor_stops_when_the_app_fails(self, does_raise: bool) -> None:
        """A start that failed and an unexpected error both end with code 1."""
        try:
            self.m_run = self.c_Fail if does_raise else lambda: AppExitCode.FAILED
            assert MainEntryPoint.s_Execute(["main.py"]) == 1
            assert self.m_calls[-2:] == ["run", "supervisor stopped"]
        except Exception:
            raise
        finally:
            pass

    def test_error_while_building_ends_with_1(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Nothing was started, so nothing has to be stopped."""
        try:
            monkeypatch.setattr(main_entry_point, "ApplicationLauncher", self.c_Fail)
            assert MainEntryPoint.s_Execute(["main.py"]) == 1
            assert self.m_calls == []
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("signum", [signal.SIGINT, signal.SIGTERM])
    def test_signal_ends_the_running_app_with_0(
        self, signum: signal.Signals, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Ctrl+C arrives while the main thread waits; microphone and server are closed then."""
        rig = LauncherRig(tmp_path, monkeypatch)
        handlers: dict[int, Callable[[int, object], object]] = {}
        was_running: list[bool] = []

        def press(_seconds: float) -> None:
            """Send the signal in the first wait; a second wait means that it was ignored."""
            try:
                assert not was_running, "the app went on after the signal"
                was_running.append(rig.m_launcher.m_get_audio_engine().m_is_running())
                handlers[signum](signum, None)
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(
                application_launcher,
                "signal",
                SimpleNamespace(
                    SIGINT=signal.SIGINT, SIGTERM=signal.SIGTERM, signal=handlers.__setitem__
                ),
            )
            monkeypatch.setattr(application_launcher, "time", SimpleNamespace(sleep=press))
            assert rig.m_launcher.m_run_blocking() == 0
            assert was_running == [True]
            assert rig.m_launcher.m_is_running() is False
            assert rig.m_launcher.m_get_audio_engine().m_is_running() is False
            assert rig.m_server is not None and not rig.m_server.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()

    def test_failed_start_ends_with_1_and_keeps_the_signal_handlers(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """The reason is printed, and Ctrl+C keeps its normal meaning."""
        rig = LauncherRig(tmp_path, monkeypatch)
        try:
            before = signal.getsignal(signal.SIGINT)
            monkeypatch.setattr(application_launcher, "HttpControlServerService", self.c_Fail)
            assert rig.m_launcher.m_run_blocking() == 1
            printed = capsys.readouterr()
            assert "no such device" in printed.out + printed.err
            assert signal.getsignal(signal.SIGINT) is before
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()
