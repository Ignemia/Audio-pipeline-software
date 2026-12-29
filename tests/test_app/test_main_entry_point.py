"""How the app starts from the command line and how it ends: exit codes and the last stop."""

import signal
import sys
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.api import HttpControlServerService
from src.app import AppRestartService, MainEntryPoint, StopSignalListener
from src.app.application_launcher import application_launcher
from src.app.enums import AppExitCode
from src.app.launcher_constants import LauncherConstants
from src.app.main_entry_point import main_entry_point
from src.audio import DeviceDiscoveryService
from src.diagnostics import RuntimeLog
from tests.support.launcher_rig import LauncherRig

BUILD_SUPERVISOR = MainEntryPoint.c_BuildSupervisor  # of the app: the tests replace it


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
            monkeypatch.setattr(
                main_entry_point,
                "RealTimePreparer",
                lambda: SimpleNamespace(m_prepare=lambda: self.m_note("prepared")),
            )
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
            return SimpleNamespace(
                m_run_blocking=lambda: self.m_note("run") and self.m_run(),
                m_close_log=lambda: self.m_note("log closed"),
            )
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
                m_wait_until_ended=lambda: self.m_note("supervisor ended"),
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
        """Its thread is no daemon: without the stop the process would never end.

        The system is asked for exact timers before anything runs, and with the log set up.
        """
        try:
            assert MainEntryPoint.s_Execute(["main.py", *options]) == 0
            assert self.m_calls == [
                "launcher built",
                "prepared",
                "supervisor started",
                "run",
                "supervisor stopped",
                "supervisor ended",
                "log closed",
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
            ends = ["supervisor stopped", "supervisor ended", "log closed"]
            assert self.m_calls[-4:] == ["run", *ends]
        except Exception:
            raise
        finally:
            pass

    def test_error_while_building_ends_with_1_and_its_reason(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Nothing was started, so nothing has to be stopped; console and log name the reason."""
        try:
            RuntimeLog.s_Configure(False, tmp_path / "logs", run_stamp="s")
            monkeypatch.setattr(main_entry_point, "ApplicationLauncher", self.c_Fail)
            assert MainEntryPoint.s_Execute(["main.py"]) == 1
            assert self.m_calls == []
            told = capsys.readouterr().err
            assert LauncherConstants.MSG_STARTUP_ERR in told and "no such device" not in told
            text = (tmp_path / "logs" / "run-s.log").read_text(encoding="utf-8")
            assert "CRITICAL" in text and "RuntimeError: no such device" in text
        except Exception:
            raise
        finally:
            RuntimeLog.s_Shutdown()

    @staticmethod
    def c_CatchHandlers(monkeypatch: pytest.MonkeyPatch) -> dict[int, Callable[..., object]]:
        """Collect the signal handlers instead of giving them to the system."""
        try:
            handlers: dict[int, Callable[..., object]] = {}
            monkeypatch.setattr(
                sys.modules[StopSignalListener.__module__],
                "signal",
                SimpleNamespace(
                    SIGINT=signal.SIGINT,
                    SIGTERM=signal.SIGTERM,
                    SIGBREAK=21,  # Windows only; the number it has there
                    signal=handlers.__setitem__,
                ),
            )
            return handlers
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("name", ["SIGINT", "SIGTERM", "SIGBREAK"])
    def test_signal_ends_the_running_app_with_0(
        self, name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Ctrl+C arrives while the main thread waits; microphone and server are closed then.

        The handler itself stops nothing: a second Ctrl+C would run the stop inside of the stop.
        """
        rig = LauncherRig(tmp_path, monkeypatch)
        handlers = self.c_CatchHandlers(monkeypatch)
        signum = {"SIGINT": signal.SIGINT, "SIGTERM": signal.SIGTERM, "SIGBREAK": 21}[name]
        was_running: list[bool] = []

        def press(_seconds: float) -> None:
            """Send the signal in the first wait; a second wait means that it was ignored."""
            try:
                assert not was_running, "the app went on after the signal"
                was_running.append(rig.m_launcher.m_get_audio_engine().m_is_running())
                handlers[signum](signum, None)
                handlers[signum](signum, None)
                assert rig.m_launcher.m_get_audio_engine().m_is_running()
            except Exception:
                raise
            finally:
                pass

        try:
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

    def test_signal_during_the_start_ends_the_app_before_the_next_step(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Ctrl+C while the devices are scanned: no microphone, no page, a normal end."""
        rig = LauncherRig(tmp_path, monkeypatch)
        handlers = self.c_CatchHandlers(monkeypatch)
        scan = DeviceDiscoveryService.m_scan_devices

        def press_and_scan(discovery: DeviceDiscoveryService) -> object:
            """Send the signal from inside of the scan."""
            try:
                handlers[signal.SIGINT](signal.SIGINT, None)
                return scan(discovery)
            except Exception:
                raise
            finally:
                pass

        try:
            monkeypatch.setattr(DeviceDiscoveryService, "m_scan_devices", press_and_scan)
            assert rig.m_launcher.m_run_blocking() == AppExitCode.OK
            assert rig.m_streams.m_open_count == 0
            assert rig.m_server is not None and not rig.m_server.m_is_running()
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()

    def test_a_restart_that_fails_after_the_stop_is_still_logged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The app is gone then; the log is where the user can find out why."""
        rig = LauncherRig(tmp_path, monkeypatch)
        try:
            services: list[AppRestartService] = []
            monkeypatch.setattr(
                main_entry_point,
                "ModelChangeRestarter",
                lambda _graph, _store, restart, *_options: services.append(restart),
            )
            monkeypatch.setattr(AppRestartService, "s_Launch", lambda: False)
            BUILD_SUPERVISOR(rig.m_launcher, True)
            assert rig.m_launcher.m_start().m_is_ok()
            assert services[0].m_request_restart("another model").m_is_err()
            assert not rig.m_launcher.m_get_audio_engine().m_is_running()
            assert RuntimeLog.s_Error("The app could not start again")
            assert rig.m_launcher.m_close_log() and not RuntimeLog.s_Error("too late")
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()

    def test_failed_start_ends_with_1_and_keeps_the_signal_handlers(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        logged_failures: list[str],
    ) -> None:
        """The reason is logged, everything is closed, and Ctrl+C keeps its normal meaning."""
        rig = LauncherRig(tmp_path, monkeypatch)
        try:
            before = signal.getsignal(signal.SIGINT)
            monkeypatch.setattr(HttpControlServerService, "m_start", self.c_Fail)
            assert rig.m_launcher.m_run_blocking() == 1
            assert rig.m_streams.m_open_count > 0  # the engine starts before it answers
            assert rig.m_launcher.m_get_audio_engine().m_is_running() is False
            printed = capsys.readouterr()
            assert LauncherConstants.MSG_STARTUP_ERR in printed.err
            assert "no such device" not in printed.out + printed.err
            assert any("no such device" in line for line in logged_failures)
            assert signal.getsignal(signal.SIGINT) is before
        except Exception:
            raise
        finally:
            rig.m_launcher.m_stop()
