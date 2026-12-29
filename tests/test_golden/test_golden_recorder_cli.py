"""The golden-vector recorder runs as a module and says why it failed."""

import subprocess
import sys
from pathlib import Path

import pytest

from tests.golden import GoldenConstants, GoldenRecorderCli, GoldenVectorStore

REPO = Path(__file__).resolve().parents[2]


class TestGoldenRecorderCli:
    """Usage call and error report; nothing here writes the archive."""

    def test_module_call_without_arguments_prints_the_usage(self) -> None:
        """The documented command starts and, without an argument, prints how to use it."""
        try:
            done = subprocess.run(
                [sys.executable, "-m", "tests.golden.golden_recorder_cli"],
                cwd=REPO,
                capture_output=True,
                text=True,
                check=False,
            )
            assert done.returncode == 1, done.stderr
            assert done.stdout == GoldenConstants.USAGE
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_run_writes_the_error_to_stderr(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """An error while the archive is updated is reported, not swallowed."""
        try:

            def refuse() -> tuple[int, int]:
                """Fail as an unreadable archive does."""
                raise OSError("archive is locked")

            monkeypatch.setattr(GoldenVectorStore, "s_AppendMissing", refuse)
            assert GoldenRecorderCli.s_Run([GoldenConstants.ARG_APPEND]) == 1
            assert "archive is locked" in capsys.readouterr().err
        except Exception:
            raise
        finally:
            pass
