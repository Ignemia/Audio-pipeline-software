"""Main execution entry class parsing CLI arguments and running ApplicationLauncher."""

from src.app.application_launcher import ApplicationLauncher
from src.app.cli_argument_parser_service import CliArgumentParserService
from src.app.denoise_supervisor import DenoiseSupervisor
from src.app.enums import AppExitCode
from src.app.launcher_constants import LauncherConstants
from src.app.start_failure_reporter import StartFailureReporter


class MainEntryPoint:
    """Reads the command line, runs the app and returns the exit code."""

    @staticmethod
    def s_Execute(raw_argv: list[str]) -> int:
        """Parse arguments and launch application lifecycle."""
        supervisor: DenoiseSupervisor | None = None
        try:
            parse_res = CliArgumentParserService.s_ParseArguments(raw_argv[1:])
            if parse_res.m_is_err():
                return AppExitCode.USAGE

            options = parse_res.m_get_data()
            if options is None:
                return AppExitCode.FAILED
            if options.m_is_help_shown():
                return AppExitCode.OK

            launcher = ApplicationLauncher(options=options)
            supervisor = DenoiseSupervisor(launcher, not options.m_is_no_persist())
            StartFailureReporter.s_Check(
                supervisor.m_start(), LauncherConstants.PART_DENOISE_SUPERVISOR
            )
            return launcher.m_run_blocking()
        except Exception:
            return AppExitCode.FAILED
        finally:
            if supervisor is not None:
                supervisor.m_stop()
