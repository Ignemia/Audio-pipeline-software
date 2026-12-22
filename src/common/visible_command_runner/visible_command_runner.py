"""Run another program for the user."""

import subprocess
import sys


class VisibleCommandRunner:
    """Used by the installers; the output goes straight to the user's terminal."""

    @staticmethod
    def s_Run(command: list[str], environment: dict[str, str] | None = None) -> int:
        """Return the exit code; 1 when the program cannot be started."""
        try:
            return subprocess.call(command, env=environment)
        except Exception as exc:
            print(f"{command[0]}: {exc}", file=sys.stderr)
            return 1
        finally:
            pass
