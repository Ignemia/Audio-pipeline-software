"""Simply Voice thin CLI entrypoint delegating to src.app."""

import sys

from src.app import (
    AppExitCode,
    AppLaunchOptions,
    ApplicationLauncher,
    CliArgumentParserService,
    DefaultPipelineCatalog,
    LauncherConstants,
    MainEntryPoint,
)


def App_Main(raw_argv: list[str] | None = None) -> int:
    """Execute Simply Voice CLI entrypoint cleanly."""
    try:
        argv = sys.argv if raw_argv is None else raw_argv
        return MainEntryPoint.s_Execute(argv)
    except Exception:
        return AppExitCode.FAILED
    finally:
        pass


__all__ = [
    "AppExitCode",
    "AppLaunchOptions",
    "App_Main",
    "ApplicationLauncher",
    "CliArgumentParserService",
    "DefaultPipelineCatalog",
    "LauncherConstants",
    "MainEntryPoint",
]


if __name__ == "__main__":
    sys.exit(App_Main(sys.argv))
