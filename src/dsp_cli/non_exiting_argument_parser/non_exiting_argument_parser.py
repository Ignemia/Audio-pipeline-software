"""ArgumentParser subclass converting exit/error calls into ArgparseExitError."""

import argparse
from typing import Never

from src.dsp_cli.argparse_exit_error import ArgparseExitError
from src.dsp_cli.enums import CliExitCode


class NonExitingArgumentParser(argparse.ArgumentParser):
    """ArgumentParser whose exit() raises ArgparseExitError."""

    def exit(self, status: int = CliExitCode.OK, message: str | None = None) -> Never:
        """Raise ArgparseExitError instead of terminating the interpreter."""
        try:
            raise ArgparseExitError(status, message or "")
        except ArgparseExitError:
            raise
        finally:
            pass

    def error(self, message: str) -> Never:
        """Raise ArgparseExitError with the usage exit code."""
        try:
            raise ArgparseExitError(CliExitCode.USAGE, message)
        except ArgparseExitError:
            raise
        finally:
            pass
