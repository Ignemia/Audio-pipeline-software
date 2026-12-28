"""Command-line runner for recording or appending golden-vector baselines."""

import sys

from tests.golden.golden_constants import GoldenConstants
from tests.golden.golden_vector_store import GoldenVectorStore


class GoldenRecorderCli:
    """Command-line entry: python -m tests.golden.golden_recorder_cli [--record | --append]."""

    @staticmethod
    def s_Run(argv: list[str]) -> int:
        """Append or record when asked; return process exit code."""
        try:
            if GoldenConstants.ARG_APPEND in argv:
                added, total = GoldenVectorStore.s_AppendMissing()
                sys.stdout.write(
                    f"appended {added} new golden cases ({total} stored) "
                    f"to {GoldenVectorStore.s_Path()}\n"
                )
                return 0
            if GoldenConstants.ARG_RECORD in argv:
                count = GoldenVectorStore.s_Record()
                sys.stdout.write(
                    f"recorded {count} golden cases to {GoldenVectorStore.s_Path()}\n"
                )
                return 0
            sys.stdout.write(GoldenConstants.USAGE)
            return 1
        except Exception as exc:
            sys.stderr.write(f"golden vectors not written: {type(exc).__name__}: {exc}\n")
            return 1
        finally:
            pass
