"""The GitHub workflow stops at the first failure of a step with several commands."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestCiWorkflow:
    """Reads the workflow; nothing is run."""

    @staticmethod
    def c_Steps() -> list[str]:
        """The text of every step, from its dash to the next one."""
        try:
            workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            steps = re.split(r"(?m)^      - ", workflow)[1:]
            assert steps, "the workflow has another form than this test reads"
            return steps
        except Exception:
            raise
        finally:
            pass

    def test_steps_with_several_commands_use_bash(self) -> None:
        """PowerShell, the default on Windows, reports only the last command of a step."""
        try:
            several = [step for step in self.c_Steps() if re.search(r"(?m)^        run: \|", step)]
            assert several
            for step in several:
                assert "        shell: bash\n" in step, step
        except Exception:
            raise
        finally:
            pass
