"""Main execution entry class parsing CLI arguments and running ApplicationLauncher."""

from src.app.app_restart_service import AppRestartService
from src.app.application_launcher import ApplicationLauncher
from src.app.cli_argument_parser_service import CliArgumentParserService
from src.app.console_notice import ConsoleNotice
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.denoise_supervisor import DenoiseSupervisor
from src.app.enums import AppExitCode
from src.app.game_warning_actions import GameWarningActions
from src.app.game_warning_policy import GameWarningPolicy
from src.app.game_warning_service import GameWarningService
from src.app.game_warning_window import GameWarningWindow
from src.app.launcher_constants import LauncherConstants
from src.app.model_change_restarter import ModelChangeRestarter
from src.app.real_time_preparer import RealTimePreparer
from src.app.running_game_detector import RunningGameDetector
from src.app.start_failure_reporter import StartFailureReporter


class MainEntryPoint:
    """Reads the command line, runs the app and returns the exit code."""

    @staticmethod
    def s_Execute(raw_argv: list[str]) -> int:
        """Parse arguments and launch application lifecycle."""
        launcher: ApplicationLauncher | None = None
        supervisor: DenoiseSupervisor | None = None
        try:
            parse_res = CliArgumentParserService.s_ParseArguments(raw_argv[1:])
            if parse_res.m_is_err():
                return AppExitCode.USAGE

            options = parse_res.m_get_data()
            if options is None:
                return AppExitCode.FAILED
            if options.m_is_help_shown:
                return AppExitCode.OK

            launcher = ApplicationLauncher(options=options)
            RealTimePreparer().m_prepare()  # after the log is set up, before the sound
            supervisor = MainEntryPoint.c_BuildSupervisor(launcher, not options.m_is_no_persist)
            StartFailureReporter.s_Check(
                supervisor.m_start(), LauncherConstants.PART_DENOISE_SUPERVISOR
            )
            return launcher.m_run_blocking()
        except Exception as exc:
            reason = LauncherConstants.MSG_INNER_ERROR
            ConsoleNotice.s_Fatal(f"{LauncherConstants.MSG_STARTUP_ERR}: {reason}", exc)
            return AppExitCode.FAILED
        finally:
            if supervisor is not None:
                supervisor.m_stop()
                supervisor.m_wait_until_ended()
            if launcher is not None:
                launcher.m_close_log()  # last: a restart that fails is still written

    @staticmethod
    def c_BuildSupervisor(launcher: ApplicationLauncher, can_restart: bool) -> DenoiseSupervisor:
        """Put together the game warning, the restart after a model change and their thread."""
        try:
            graph, store = launcher.m_get_graph(), launcher.m_get_state_store()
            buttons = GameWarningActions(graph, store)
            warning = GameWarningService(
                detector=RunningGameDetector(),
                policy=GameWarningPolicy(),
                window=GameWarningWindow(),
                is_demanding=buttons.m_is_demanding_beside_games,
                is_warning_enabled=buttons.m_is_warning_enabled,
                disable_warning=buttons.m_disable_warning,
                use_smaller_model=buttons.m_use_smaller_model,
                can_restart=can_restart,
            )

            def leave() -> bool:
                """End the supervisor's thread; it exists by the time a restart runs."""
                try:
                    return supervisor.m_stop()
                except Exception:
                    return False
                finally:
                    pass

            restart = AppRestartService(
                save=lambda: store.m_flush_now().m_is_ok(),  # or the old model comes back
                stop=lambda: launcher.m_stop_parts().m_is_ok(),
                launch=AppRestartService.s_Launch,
                leave=leave,
                is_closing=launcher.m_is_stop_requested,
            )
            restarter = ModelChangeRestarter(
                graph, store, restart, can_restart, launcher.m_get_busy_reason
            )
            supervisor = DenoiseSupervisor(
                DenoiseNodeLookup(graph), restarter, warning, launcher.m_is_running
            )
            return supervisor
        except Exception as exc:
            raise RuntimeError(f"No denoise supervisor: {exc}") from exc
        finally:
            pass
