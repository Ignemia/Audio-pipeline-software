"""InworldRuntimeInstaller as a whole, with a scripted runner and downloader."""

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from src.common import FileDigest
from src.dsp_core import ServiceResult
from src.dsp_inference import InferenceConstants, InworldRuntimeLocator
from src.dsp_inference.inworld_child_main import InworldChildMain
from tools.inworld_runtime import InworldRuntimeInstaller
from tools.runtime_install.runtime_install_steps import RuntimeInstallSteps


class TestInworldInstall:
    """Nothing is run or downloaded; the runtime folder is a temporary one."""

    @staticmethod
    def c_Prepare(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> InworldRuntimeLocator:
        """A machine that may install, and the folder of an earlier install with its stamp."""
        try:
            monkeypatch.setattr(sys, "platform", "win32")
            monkeypatch.setattr(shutil, "which", lambda _: "nvidia-smi")
            free = SimpleNamespace(free=InferenceConstants.INWORLD_REQUIRED_FREE_BYTES)
            monkeypatch.setattr(shutil, "disk_usage", lambda _: free)
            runtime = tmp_path / InferenceConstants.INWORLD_RUNTIME_DIR
            locator = InworldRuntimeLocator(str(runtime))
            locator.m_weights_path().parent.mkdir(parents=True)
            locator.m_weights_path().write_bytes(b"weights")
            (runtime / InferenceConstants.INWORLD_STAMP_FILE).write_text("{}", encoding="utf-8")
            return locator
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def c_PinWeights(monkeypatch: pytest.MonkeyPatch) -> bool:
        """Let the small weights file count as the pinned one."""
        try:
            pinned = ServiceResult.s_Ok(InferenceConstants.INWORLD_WEIGHTS_SHA256, "")
            monkeypatch.setattr(FileDigest, "s_OfFile", lambda _: pinned)
            return True
        except Exception:
            raise
        finally:
            pass

    def test_a_runtime_in_use_is_left_as_it_is(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The stamp stays and no step runs: the working install is not broken."""
        try:
            locator = self.c_Prepare(monkeypatch, tmp_path)
            python = locator.m_python_path()
            python.parent.mkdir(parents=True)
            python.write_bytes(b"")
            opened = Path.open

            def Locked_Open(path: Path, *args: Any, **kwargs: Any) -> Any:
                """Refuse the interpreter as Windows does while it runs."""
                try:
                    if path == python:
                        raise PermissionError("in use")
                    return opened(path, *args, **kwargs)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(Path, "open", Locked_Open)
            ran: list[list[str]] = []

            def Noted_Run(command: list[str], _: dict[str, str]) -> int:
                """Note a step that must not run."""
                try:
                    ran.append(command)
                    return 0
                except Exception:
                    raise
                finally:
                    pass

            installer = InworldRuntimeInstaller(locator, Noted_Run)
            assert installer.m_install().m_get_message() == installer.MSG_INSTALL_IN_USE
            assert ran == []
            assert (locator.m_get_dir() / InferenceConstants.INWORLD_STAMP_FILE).is_file()
        except Exception:
            raise
        finally:
            pass

    def test_a_complete_install_writes_the_stamp_after_every_step(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """All steps run in order, online; only the speed check sees the new stamp."""
        try:
            locator = self.c_Prepare(monkeypatch, tmp_path)
            self.c_PinWeights(monkeypatch)
            stamp = locator.m_get_dir() / InferenceConstants.INWORLD_STAMP_FILE
            ran: list[tuple[list[str], bool, bool]] = []

            def c_Run(command: list[str], environment: dict[str, str]) -> int:
                """Keep the command and whether the stamp was there; it succeeds."""
                offline = InferenceConstants.HF_OFFLINE_VARIABLE in environment
                ran.append((command, stamp.exists(), offline))
                return 0

            installer = InworldRuntimeInstaller(locator, c_Run, lambda _: b"text")
            result = installer.m_install()
            assert result.m_is_ok(), result.m_get_message()
            assert result.m_get_message() == RuntimeInstallSteps.MSG_INWORLD_INSTALLED
            assert [entry[0] for entry in ran[:-1]] == installer.m_get_steps()
            assert all(not stamped and not offline for _, stamped, offline in ran[:-1])
            assert InworldChildMain.VERIFY_FLAG in ran[-1][0]
            assert ran[-1][1:] == (True, True)
            written = json.loads(stamp.read_text(encoding="utf-8"))
            assert written == InworldRuntimeLocator.s_ExpectedStamp()
            for name in InferenceConstants.INWORLD_LICENSE_FILES:
                assert (locator.m_get_dir() / name).read_bytes() == b"text"
        except Exception:
            raise
        finally:
            pass

    def test_old_weights_do_not_stand_for_the_new_ones(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """The snapshot of an earlier revision stays in the folder and is not the one checked."""
        try:
            locator = self.c_Prepare(monkeypatch, tmp_path)
            weights = locator.m_weights_path()
            old = weights.parents[1] / "0000" / weights.name
            old.parent.mkdir()
            old.write_bytes(b"old weights")
            digest = FileDigest.s_OfBytes(b"weights")
            monkeypatch.setattr(InferenceConstants, "INWORLD_WEIGHTS_SHA256", digest)
            installer = InworldRuntimeInstaller(locator, lambda *_: 0, lambda _: b"text")
            assert installer.m_install().m_is_ok()
            digest = FileDigest.s_OfBytes(b"old weights")
            monkeypatch.setattr(InferenceConstants, "INWORLD_WEIGHTS_SHA256", digest)
            assert installer.m_install().m_get_message() == installer.MSG_WEIGHTS
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_step_stops_the_install(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Nothing runs after the step that failed, and no stamp is left behind."""
        try:
            locator = self.c_Prepare(monkeypatch, tmp_path)
            ran: list[list[str]] = []

            def c_Run(command: list[str], _: dict[str, str]) -> int:
                """Keep the command; the third one fails."""
                ran.append(command)
                return int(len(ran) == 3)

            installer = InworldRuntimeInstaller(locator, c_Run, lambda _: b"text")
            result = installer.m_install()
            assert result.m_is_err()
            assert result.m_get_message().startswith(RuntimeInstallSteps.MSG_STEP_FAILED)
            assert ran == installer.m_get_steps()[:3]
            assert not (locator.m_get_dir() / InferenceConstants.INWORLD_STAMP_FILE).exists()
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize("damage", ["other_weights", "no_weights", "no_licence"])
    def test_an_unusable_download_leaves_no_stamp(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, damage: str
    ) -> None:
        """Weights that are missing or not the pinned ones, or no licence text, end it."""
        try:
            locator = self.c_Prepare(monkeypatch, tmp_path)
            runtime = locator.m_get_dir()
            if damage == "no_weights":
                locator.m_weights_path().unlink()
            if damage == "no_licence":
                self.c_PinWeights(monkeypatch)

            def c_Open(url: str) -> bytes:
                """No file can be downloaded."""
                raise OSError(f"offline: {url}")

            installer = InworldRuntimeInstaller(locator, lambda *_: 0, c_Open)
            result = installer.m_install()
            assert result.m_is_err()
            expected = installer.MSG_WEIGHTS
            if damage == "no_licence":
                expected = RuntimeInstallSteps.MSG_STEP_FAILED
            assert result.m_get_message().startswith(expected)
            assert not (runtime / InferenceConstants.INWORLD_STAMP_FILE).exists()
        except Exception:
            raise
        finally:
            pass
