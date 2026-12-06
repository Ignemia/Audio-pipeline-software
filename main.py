"""ResonantAudio thin CLI entrypoint delegating to src.app."""

import sys

from src.app import (
    AppLaunchOptions,
    ApplicationLauncher,
    CliArgumentParserService,
    DefaultPipelineCatalog,
    LauncherConstants,
    MainEntryPoint,
)


def App_Main(raw_argv: list[str] | None = None) -> int:
    """Execute ResonantAudio CLI entrypoint cleanly."""
    try:
        argv = sys.argv if raw_argv is None else raw_argv
        return MainEntryPoint.s_Execute(argv)
    except Exception:
        return 1
    finally:
        pass


__all__ = [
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
