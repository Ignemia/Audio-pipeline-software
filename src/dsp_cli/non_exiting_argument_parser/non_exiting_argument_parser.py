"""ArgumentParser subclass converting exit/error calls into ArgparseExitError."""

import argparse
from typing import Never

from src.dsp_cli.argparse_exit_error import ArgparseExitError


class NonExitingArgumentParser(argparse.ArgumentParser):
    """ArgumentParser whose exit() raises ArgparseExitError."""

    def exit(self, status: int = 0, message: str | None = None) -> Never:
        """Raise ArgparseExitError instead of terminating the interpreter."""
        try:
            raise ArgparseExitError(status, message or "")
        except ArgparseExitError:
            raise
        finally:
            pass

    def error(self, message: str) -> Never:
        """Raise ArgparseExitError with usage status code 2."""
        try:
            raise ArgparseExitError(2, message)
        except ArgparseExitError:
            raise
        finally:
            pass
