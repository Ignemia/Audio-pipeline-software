"""The CI jobs fail when they should: first failing command, pages that cannot be built."""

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

    def test_the_pytorch_job_runs_only_for_merges_into_main(self) -> None:
        """A large download on every push would slow all other branches down."""
        try:
            workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            start, end = workflow.index("\n  torch-and-models:\n"), workflow.index("\n  test:\n")
            job = workflow[start:end]
            assert "    if: github.base_ref == 'main' || github.ref == 'refs/heads/main'\n" in job
            fetch = job.index("python tools/model_fetcher/__init__.py --all\n")
            assert job.index("-r requirements-torch.lock") < fetch < job.index("-m pytest")
        except Exception:
            raise
        finally:
            pass

    def test_both_pages_are_built_and_stay_out_of_git(self) -> None:
        """Nobody commits a build, so CI makes one as setup does, then looks for changed files."""
        try:
            github = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            build = github.index("python tools/frontend_builder/__init__.py\n")
            assert github.index('test -z "$(git status --porcelain)"') > build
            for command in ("run check:standards", "run typecheck", "test"):
                assert f"npm --prefix frontend {command}\n" in github[build:], command
            assert "git diff --cached" not in github, "there is no committed build to compare"
        except Exception:
            raise
        finally:
            pass
