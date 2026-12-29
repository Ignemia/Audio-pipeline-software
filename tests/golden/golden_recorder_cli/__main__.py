"""Module entry: python -m tests.golden.golden_recorder_cli [--record | --append]."""

import sys

from tests.golden.golden_recorder_cli.golden_recorder_cli import GoldenRecorderCli

if __name__ == "__main__":
    sys.exit(GoldenRecorderCli.s_Run(sys.argv[1:]))
