"""The protection of the test session: programs that tests start open no console window."""

import subprocess
import sys

import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows opens console windows")
class TestNoConsoleWindows:
    """A window that opens during a test run takes the focus from the program in use."""

    CREATE_NO_WINDOW: int = 0x08000000
    FLAGS_POSITION: int = 5  # of the creation flags in the call of CreateProcess

    def test_a_program_started_without_the_flag_gets_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Windows is asked for a process without a window; nothing is started here."""
        try:
            asked: list[int] = []

            def refuse(*arguments: object) -> tuple[int, int, int, int]:
                """Note the creation flags and start nothing."""
                asked.append(int(str(arguments[self.FLAGS_POSITION])))
                raise OSError("not started")

            monkeypatch.setattr("_winapi.CreateProcess", refuse)
            with pytest.raises(OSError, match="not started"):
                subprocess.run([sys.executable, "-c", "pass"], check=False)
            assert len(asked) == 1 and asked[0] & self.CREATE_NO_WINDOW
        except Exception:
            raise
        finally:
            pass
