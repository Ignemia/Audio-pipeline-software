"""Command-line entry for updating golden vectors."""

import sys

from tests.golden.golden_recorder_cli.golden_recorder_cli import GoldenRecorderCli

__all__ = ["GoldenRecorderCli"]

if __name__ == "__main__":
    sys.exit(GoldenRecorderCli.s_Run(sys.argv[1:]))
