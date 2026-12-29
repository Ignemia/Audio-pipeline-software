"""The GitHub workflow fails when it should: first failing command, stale built pages."""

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

    def test_a_forgotten_build_fails(self) -> None:
        """After its build, the frontend job compares webapp and deck with the committed ones."""
        try:
            steps = self.c_Steps()
            build = next(i for i, step in enumerate(steps) if "frontend run build" in step)
            for built in ("frontend/webapp/dist", "docs/plans/index.html docs/plans/assets"):
                compare = rf"git diff --cached .*--exit-code -- {built}"
                assert any(re.search(compare, step) for step in steps[build + 1 :]), built
            checkout = next(i for i, step in enumerate(steps) if "core.autocrlf false" in step)
            assert "actions/checkout" in steps[checkout + 1]
            assert checkout < build
        except Exception:
            raise
        finally:
            pass
