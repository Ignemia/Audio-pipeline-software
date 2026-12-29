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

    def test_the_detector_is_validated_after_a_merge_into_testing_only(self) -> None:
        """One job runs tests/validation with the models; the full suite leaves one file out."""
        try:
            workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            jobs = dict(re.findall(r"(?ms)^  (\w+):\n(    name: .*?)(?=^  \w+:\n|\Z)", workflow))
            job = jobs["validation"]
            only_testing = "github.event_name == 'push' && github.ref == 'refs/heads/testing'"
            assert f"    if: {only_testing}\n" in job
            fetch = job.index("python tools/model_fetcher/__init__.py --all\n")
            assert fetch < job.index("python -m pytest tests/validation ")
            slow_file = "tests/validation/test_gate_labeled_corpus.py"
            assert (ROOT / slow_file).is_file()
            assert f"--ignore={slow_file}\n" in jobs["test"]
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
