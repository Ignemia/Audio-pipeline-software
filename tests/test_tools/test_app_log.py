"""The log of the desktop apps: what is kept, where, and with which call stacks."""

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from src.diagnostics.runtime_log import RuntimeLog
from tools.app_log import AppLog
from tools.page_ui.page_clock import PageClock
from tools.vad_training.formant_training_cli import FormantTrainingCli
from tools.vad_training.run_activity import RunActivity
from tools.vad_training.step_folder import StepFolder
from tools.vad_training.torch_module_host import TorchModuleHost
from tools.vad_training.training_settings import TrainingSettings


class TestAppLog:
    """Every process has a folder of its own; without s_Begin nothing is written."""

    @pytest.fixture(autouse=True)
    def m_quiet(self) -> Iterator[None]:
        """No log is left open for other tests."""
        try:
            yield
        except Exception:
            raise
        finally:
            AppLog.s_End()

    @staticmethod
    def c_Text(folder: Path) -> str:
        """Return everything that was logged below a folder so far."""
        try:
            RuntimeLog.s_Flush()
            files = sorted((folder / AppLog.FOLDER).rglob(AppLog.PATTERN))
            return "".join(path.read_text(encoding="utf-8") for path in files)
        except Exception:
            raise
        finally:
            pass

    def test_nothing_is_kept_before_it_begins(self, tmp_path: Path) -> None:
        """The usual value comes back, and no file is made."""
        try:
            assert AppLog.s_Handled(ValueError("no"), 7) == 7
            assert AppLog.s_Expected(OSError("no"), ()) == ()
            assert not AppLog.s_Failed(ValueError("no"))
            assert not AppLog.s_Debug("a") and not AppLog.s_Error("b")
            assert not list(tmp_path.iterdir())
        except Exception:
            raise
        finally:
            pass

    def test_every_kind_of_line_names_its_place(self, tmp_path: Path) -> None:
        """Severity, function, fields, and the call stack of an error."""
        try:
            assert AppLog.s_Begin(tmp_path, "window") is not None
            AppLog.s_Debug("a click", page="Models")
            AppLog.s_Info("a generation", number=3)
            AppLog.s_Warning("no card")
            try:
                TrainingSettings("neat").m_change({"population": 1})
            except ValueError as exc:
                AppLog.s_Error("it failed", exc)
            text = self.c_Text(tmp_path)
            for level, words in (("DEBUG", "a click | page='Models'"), ("WARNING", "no card"),
                                 ("INFO", "a generation | number=3"), ("ERROR", "it failed")):
                line = next(line for line in text.splitlines() if words in line)
                assert f" {level} " in line
                assert "test_every_kind_of_line_names_its_place" in line
            assert "in m_change" in text, "the call stack of the error"
        except Exception:
            raise
        finally:
            pass

    def test_a_swallowed_error_is_told_once(self, tmp_path: Path, monkeypatch) -> None:
        """The same one is counted until some time has passed; callers are named."""
        try:
            AppLog.s_Begin(tmp_path, "window")

            def Answer(exc: Exception) -> int:
                """Do what a method does that has a usual value."""
                try:
                    raise exc
                except Exception as caught:
                    return AppLog.s_Handled(caught, 5)

            for _ in range(20):
                assert Answer(KeyError("lost")) == 5
            Answer(ValueError("other"))
            text = self.c_Text(tmp_path)
            assert text.count(" WARNING ") == 2
            assert "KeyError: 'lost'" in text and "ValueError: other" in text
            assert "test_a_swallowed_error_is_told_once" in text.split("callers=")[1]
            monkeypatch.setattr(AppLog, "REPEAT_SECONDS", 0.0)
            Answer(KeyError("lost"))
            assert "again=19" in self.c_Text(tmp_path)
        except Exception:
            raise
        finally:
            pass

    def test_words_are_printed_too(self, tmp_path: Path, capsys) -> None:
        """What a training prints stays in its text file."""
        try:
            AppLog.s_Begin(tmp_path, "speech")
            assert AppLog.s_Failed(ValueError("why"), "the step failed")
            assert capsys.readouterr().out == "the step failed: why\n"
            assert " ERROR " in self.c_Text(tmp_path)
        except Exception:
            raise
        finally:
            pass

    def test_old_files_go(self, tmp_path: Path) -> None:
        """No more than KEEP files stay in a folder."""
        try:
            folder = tmp_path / AppLog.FOLDER / "round"
            folder.mkdir(parents=True)
            for number in range(AppLog.KEEP + 9):
                (folder / f"run-20200101-{number:06d}.log").write_text("old", encoding="utf-8")
            AppLog.s_Begin(tmp_path, "round")
            RuntimeLog.s_Flush()
            assert len(list(folder.glob(AppLog.PATTERN))) == AppLog.KEEP
        except Exception:
            raise
        finally:
            pass

    def test_a_folder_that_cannot_be_made(self, tmp_path: Path) -> None:
        """The program goes on without a log."""
        try:
            (tmp_path / AppLog.FOLDER).write_text("a file", encoding="utf-8")
            assert AppLog.s_Begin(tmp_path, "window") is None
        except Exception:
            raise
        finally:
            pass

    def test_a_page_that_fails_is_logged(self, tmp_path: Path) -> None:
        """The window has no console: before, such an error was seen by nobody."""
        try:
            AppLog.s_Begin(tmp_path, "window")
            assert PageClock.s_Do(lambda: {}["a"]) is None
            text = self.c_Text(tmp_path)
            assert "KeyError" in text and " ERROR " in text
        except Exception:
            raise
        finally:
            pass

    def test_a_training_tells_what_it_does(self, tmp_path: Path) -> None:
        """Every activity with the time of the one before."""
        try:
            AppLog.s_Begin(tmp_path, "speech")
            RunActivity.s_Begin(tmp_path)
            RunActivity.s_Say("reading the scenes")
            RunActivity.s_Say("breeding")
            text = self.c_Text(tmp_path)
            assert "breeding | before='reading the scenes' seconds=" in text
        except Exception:
            raise
        finally:
            RunActivity.s_Begin(None)

    def test_a_hidden_card_is_a_warning(self, tmp_path: Path, monkeypatch) -> None:
        """A training once ran 13 hours on the processor and nobody was told."""
        try:
            class Card:
                """A torch without a graphics card."""

                @staticmethod
                def is_available() -> bool:
                    """There is none."""
                    return False

            class Torch:
                """Only what is asked."""

                cuda = Card

            monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "-1")
            AppLog.s_Begin(tmp_path, "speech")
            assert TorchModuleHost.s_Device(Torch, "cuda") == "cuda"
            assert TorchModuleHost.s_Device(Torch) == "cpu"
            text = self.c_Text(tmp_path)
            assert " WARNING " in text and "hidden='-1'" in text
        except Exception:
            raise
        finally:
            pass

    def test_where_a_command_logs(self, tmp_path: Path) -> None:
        """The round and each sound have their folders beside the rounds of the specialists."""
        try:
            parser, special = FormantTrainingCli.c_Parser(), tmp_path / "specialists"
            home = special / "round3" / "speech" / "stage1-1"
            home.mkdir(parents=True)
            root, part = FormantTrainingCli.c_Log(parser.parse_args(["step", "--run", str(home)]))
            assert (root, part) == (special.resolve(), "speech")
            args = parser.parse_args(["specialists", "--run", str(tmp_path)])
            assert FormantTrainingCli.c_Log(args) == (special, "round")
        except Exception:
            raise
        finally:
            pass

    def test_a_failing_process_leaves_its_call_stack(self, tmp_path: Path) -> None:
        """The whole way: a step without an order ends with code 1, and the log says why."""
        try:
            home = tmp_path / "specialists" / "round1" / "speech" / "stage1-1"
            home.mkdir(parents=True)
            StepFolder.s_Store(home.parents[1] / StepFolder.PROGRAM, {})
            repo = Path(__file__).resolve().parents[2]
            done = subprocess.run(
                [sys.executable, str(repo / "tools/vad_training/formant_training_cli/__init__.py"),
                 "step", "--run", str(home), "--data", str(tmp_path)],
                capture_output=True, text=True, check=False, cwd=repo)
            assert done.returncode == 1, done.stdout
            files = list((tmp_path / "specialists" / "logs" / "speech").glob(AppLog.PATTERN))
            text = files[0].read_text(encoding="utf-8")
            assert " ERROR " in text and "Traceback (most recent call last)" in text
            status = json.loads((home / "status.json").read_text(encoding="utf-8"))
            assert status["state"] == "failed"
        except Exception:
            raise
        finally:
            pass
