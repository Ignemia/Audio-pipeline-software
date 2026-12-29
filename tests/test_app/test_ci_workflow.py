"""The CI jobs fail when they should: first failing command, pages that cannot be built."""

import re
import shutil
from pathlib import Path

import pytest

from tests.support.webapp_module_runner import WebappModuleRunner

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
            assert '          RA_REAL_HARDWARE: "1"' in job, "nothing else asks the real Windows"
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
            for command in ("run check:standards", "run typecheck", "test", "run check:layout"):
                assert f"npm --prefix frontend {command}\n" in github[build:], command
            assert "git diff --cached" not in github, "there is no committed build to compare"
        except Exception:
            raise
        finally:
            pass

    def test_every_job_installs_the_app_packages_before_it_runs_python(self) -> None:
        """The tools and the tests import src, so a job without NumPy stops at its first command.

        An older pip than the pinned one cannot read the lock files on every system.
        """
        try:
            github = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            jobs = dict(re.findall(r"(?ms)^  (\w+):\n(    name: .*?)(?=^  \w+:\n|\Z)", github))
            assert "frontend" in jobs
            for name, job in jobs.items():
                pip = job.find("python -m pip install --require-hashes -r requirements-pip.lock\n")
                install = job.find("python -m pip install --require-hashes -r requirements.lock")
                first = re.search(r"python (?:tools/|-m pytest\b)", job)
                assert first and 0 <= pip < install < first.start(), name
        except Exception:
            raise
        finally:
            pass

    def test_one_windows_job_must_run_the_webapp_tests(self) -> None:
        """The Python jobs get the Node of the frontend job; one has the packages and no skips."""
        try:
            github = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
            jobs = dict(re.findall(r"(?ms)^  (\w+):\n(    name: .*?)(?=^  \w+:\n|\Z)", github))
            job = jobs["test"]
            node = re.compile(r'uses: actions/setup-node@v4\n +with:\n +node-version: "(\d+)"')
            assert node.findall(job) == node.findall(jobs["frontend"]) != []
            one_job = "runner.os == 'Windows' && matrix.python == '3.12'"
            install = f"        if: {one_job}\n        run: npm --prefix frontend ci "
            assert install in job
            assert f"RA_REQUIRE_WEBAPP_TESTS: ${{{{ {one_job} && '1' || '' }}}}\n" in job
            assert job.index(install) < job.index("python -m pytest -q -rs --cov")
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("required", "outcome"), [("", pytest.skip.Exception), ("1", pytest.fail.Exception)]
    )
    def test_a_missing_node_fails_where_the_webapp_tests_must_run(
        self, monkeypatch: pytest.MonkeyPatch, required: str, outcome: type[BaseException]
    ) -> None:
        """A run full of skips stays green, so that job turns them into failures."""
        try:
            monkeypatch.setenv("RA_REQUIRE_WEBAPP_TESTS", required)
            monkeypatch.setattr(shutil, "which", lambda _name: None)
            # Both are caught here: a skip that leaves this test would hide a missing failure.
            with pytest.raises((pytest.skip.Exception, pytest.fail.Exception)) as caught:
                WebappModuleRunner.s_Evaluate("")
            assert caught.type is outcome
        except Exception:
            raise
        finally:
            pass

